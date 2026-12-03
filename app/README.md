# Pitwall: consumer app (Weekend Pass / Season Pass)

Dark Carbon Pitwall front-end, Supabase (Google sign-in, Postgres + row-level security), Razorpay via
Cloudflare Pages Functions. **Commercial build approved by the owner; data-licence clearance is NOT
granted.** The publisher refuses to publish until `PITWALL_LICENCE_CLEARED` lists every source in use
(see `docs/licensing.md`). Until then run it in demo mode (bundled example data, local preview pass).

```
pitwall predict ─records─▶ fan_export ─▶ free + paid snapshots ─▶ fan_publish (licence gate) ─▶ Supabase
                                                                                                  │ RLS
 Browser (web/) ── Google sign-in ──▶ Supabase ◀── webhook ── Cloudflare Functions ◀── Razorpay ─┘
```

| Piece | Where |
|---|---|
| UI routes: Pitwall (home), Strategy lab, The receipts, Race replay, checkout modal, legal pages | `web/` |
| Snapshot contract `pitwall.fan-snapshot/1` (+ `--commercial-safe` display mode) | `schema/`, `pitwall/predict/fan_export.py` |
| Licence-gated publisher | `pitwall/predict/fan_publish.py`, `.github/workflows/publish-snapshots.yml` |
| DB, RLS, idempotent fulfilment, 26h reveal | `supabase/migrations/0001_init.sql` |
| Payments (price from DB, signed webhook) | `functions/` |
| Public Pages site (same dark theme, top-3 teaser, receipts) | `docs/` via `pitwall/predict/records.py` |

## Funnel
Home shows the next race, countdown, status pills, **top-3** and one briefing line. P4–P20 are blurred
placeholders with no data behind them and a ₹99 / ₹799 gate. The free client never requests the full
payload; `tests/ui.test.mjs` proves it (including live mode, signed out). Paid snapshots live only in
Supabase `snapshot_paid`; RLS opens them for a matching pass, or to everyone 26 hours after race day
(~2h race + 24h) as the public record.

## Run
```bash
cd app && npm ci && npm test                    # RLS (PGlite), webhook, what-if, contrast, UI (needs playwright), site
python3 -m http.server 8765 -d web              # demo: http://localhost:8765/  or  /?pass=1
pytest tests/test_fan_export.py tests/test_site.py
```

## Go live (needs your accounts and cleared licences)
1. Supabase: run `supabase/migrations/0001_init.sql`; enable Google provider; set real prices in `products`.
2. Cloudflare Pages (root `app`, output `web`) with secrets `RAZORPAY_WEBHOOK_SECRET`, `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`.
3. Razorpay webhook to `/api/razorpay-webhook`: `order.paid`, `payment.failed`, `refund.processed`.
4. `web/config.js`: `mode: "live"`, Supabase URL + anon key, Razorpay key id.
5. Repo: secrets `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`; variables `PITWALL_LICENCE_CLEARED`, `PUBLISH_SNAPSHOTS=true` only once licences are cleared.
6. Pages: set `app_url` in `docs/_config.yml` (or `PITWALL_APP_URL`) to the deployed app.
7. Fill operator name, address and contact in `web/legal/*.html`; get them reviewed.

## Not yet true (read before launch)
- `predictions/*.json` and `docs/data/briefing.json` in this repo are public and hold the full grid for upcoming races. Until the current weekend's records stop being committed (publish them to Supabase instead), a technical visitor can read what a pass sells. The Pages pages themselves are reveal-gated.
- OpenF1 / Open-Meteo licences. `--commercial-safe` only strips the display; the probabilities still derive from those feeds.
- Live Supabase, Razorpay and Cloudflare were not exercised (no accounts here).


## Hosting decision: Cloudflare Pages (free, commercial use allowed)

Vercel's free Hobby plan forbids commercial use, so a paid product must not run on it
(the Vercel preview is for demos only). Cloudflare Pages' free tier allows commercial use
and already runs `functions/`. Steps: create a free Cloudflare account, make a Pages project
named `pitwall-passes` (or connect this repo: root `app`, output `web`), add the five
secrets above in Pages > Settings > Variables, and either let Cloudflare build from Git or
add repo secrets `CLOUDFLARE_API_TOKEN` / `CLOUDFLARE_ACCOUNT_ID` so `deploy-app.yml` ships
it. Supabase free tier and Razorpay (no monthly fee, per-payment fee) complete a ₹0 fixed-cost stack.
