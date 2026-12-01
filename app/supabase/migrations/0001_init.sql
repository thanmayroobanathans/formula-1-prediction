-- pitwall passes: catalogue, snapshots, orders, entitlements.
-- Rule of the house: the browser can never write money tables, and paid snapshots are
-- unreadable without an entitlement (or after the post-race reveal). Enforced by RLS here,
-- not by the front-end.

create table gps (
  id          text primary key,                 -- "2026-22"
  season      int  not null,
  round       int  not null,
  name        text not null,
  race_start  timestamptz,                      -- null = unknown: never revealed
  unique (season, round)
);

create table products (
  id           text primary key,                -- "weekend", "season-2026"
  kind         text not null check (kind in ('weekend', 'season')),
  season       int,
  title        text not null,
  price_paise  int  not null check (price_paise > 0),   -- PLACEHOLDER: set real prices before launch
  active       boolean not null default true
);

create table snapshot_free (
  gp_id        text not null references gps(id) on delete cascade,
  session      text not null check (session in ('pre', 'practice', 'quali', 'race')),
  payload      jsonb not null,
  published_at timestamptz not null default now(),
  primary key (gp_id, session)
);

create table snapshot_paid (
  gp_id        text not null references gps(id) on delete cascade,
  session      text not null check (session in ('pre', 'practice', 'quali')),
  payload      jsonb not null,
  published_at timestamptz not null default now(),
  primary key (gp_id, session)
);

create table orders (
  id                   uuid primary key default gen_random_uuid(),
  user_id              uuid not null,
  product_id           text not null references products(id),
  gp_id                text references gps(id),
  amount_paise         int  not null,
  status               text not null default 'created' check (status in ('created', 'paid', 'failed', 'refunded')),
  razorpay_order_id    text unique,
  razorpay_payment_id  text unique,
  created_at           timestamptz not null default now()
);

create table entitlements (
  id         uuid primary key default gen_random_uuid(),
  user_id    uuid not null,
  kind       text not null check (kind in ('weekend', 'season')),
  gp_id      text references gps(id),
  season     int,
  order_id   uuid not null unique references orders(id),
  revoked_at timestamptz,
  created_at timestamptz not null default now(),
  check ((kind = 'weekend' and gp_id is not null) or (kind = 'season' and season is not null))
);
create index on entitlements (user_id) where revoked_at is null;

create table webhook_events (
  event_id    text primary key,                 -- x-razorpay-event-id: replays are no-ops
  type        text not null,
  received_at timestamptz not null default now()
);

-- Access rule. Paid data opens for: a live Weekend Pass on that GP, a live Season Pass for its
-- season, or anyone 26 hours after lights-out (~2h race + 24h after the flag: the public record, commit-reveal).
create or replace function has_access(p_gp text) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (
           select 1 from entitlements e join gps g on g.id = p_gp
            where e.user_id = auth.uid() and e.revoked_at is null
              and ((e.kind = 'weekend' and e.gp_id = p_gp) or (e.kind = 'season' and e.season = g.season)))
      or exists (select 1 from gps g where g.id = p_gp and g.race_start is not null
                  and now() >= g.race_start + interval '26 hours');
$$;

alter table gps            enable row level security;
alter table products       enable row level security;
alter table snapshot_free  enable row level security;
alter table snapshot_paid  enable row level security;
alter table orders         enable row level security;
alter table entitlements   enable row level security;
alter table webhook_events enable row level security;

create policy gps_read      on gps           for select using (true);
create policy products_read on products      for select using (active);
create policy free_read     on snapshot_free for select using (true);
create policy paid_read     on snapshot_paid for select using (has_access(gp_id));
create policy orders_own    on orders        for select using (user_id = auth.uid());
create policy ent_own       on entitlements  for select using (user_id = auth.uid());
-- no insert/update/delete policies anywhere: only the service role (webhooks, publisher) writes.

-- Called by the webhook handler (service role) after the signature check passes.
-- Idempotent twice over: the event id and the order's own state.
create or replace function fulfil_order(p_event text, p_rzp_order text, p_payment text) returns text
language plpgsql security definer set search_path = public as $$
declare o orders; p products;
begin
  insert into webhook_events (event_id, type) values (p_event, 'paid') on conflict do nothing;
  if not found then return 'duplicate'; end if;
  select * into o from orders where razorpay_order_id = p_rzp_order for update;
  if not found then return 'unknown_order'; end if;
  if o.status = 'paid' then return 'already_paid'; end if;
  select * into p from products where id = o.product_id;
  update orders set status = 'paid', razorpay_payment_id = p_payment where id = o.id;
  insert into entitlements (user_id, kind, gp_id, season, order_id)
  values (o.user_id, p.kind, case when p.kind = 'weekend' then o.gp_id end,
          case when p.kind = 'season' then p.season end, o.id)
  on conflict (order_id) do nothing;
  return 'fulfilled';
end $$;

create or replace function revoke_by_payment(p_event text, p_payment text) returns text
language plpgsql security definer set search_path = public as $$
declare o orders;
begin
  insert into webhook_events (event_id, type) values (p_event, 'refund') on conflict do nothing;
  if not found then return 'duplicate'; end if;
  select * into o from orders where razorpay_payment_id = p_payment;
  if not found then return 'unknown_payment'; end if;
  update orders set status = 'refunded' where id = o.id;
  update entitlements set revoked_at = now() where order_id = o.id and revoked_at is null;
  return 'revoked';
end $$;

revoke all on function fulfil_order(text, text, text) from public;
revoke all on function revoke_by_payment(text, text) from public;
-- Supabase: grant execute to service_role only.
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function fulfil_order(text, text, text) to service_role;
    grant execute on function revoke_by_payment(text, text) to service_role;
  end if;
end $$;

-- PLACEHOLDER PRICES (paise). Decide before launch.
insert into products (id, kind, season, title, price_paise) values
  ('weekend',     'weekend', null, 'Weekend Pass',      9900),
  ('season-2026', 'season',  2026, 'Season Pass 2026', 79900);
