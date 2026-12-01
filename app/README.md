# Pitwall Passes: the consumer app

Weekend and Season Passes on top of the open-source engine. **Read `docs/licensing.md` first**:
OpenF1 and Open-Meteo's free tier are non-commercial, so the publisher refuses to run until cleared.

```
engine (public, MIT)          GitHub Actions                      app (private data, free tiers)
pitwall predict  ──records──▶ fan_export ──free.json──▶ Pages (docs/, post-race + methodology)
                              (schema-checked,         └─paid+free rows─▶ Supabase (RLS)
                               fails closed)                                  ▲
                                                       Cloudflare Pages ◀─ browser (web/)
                                                       Functions: create-order, razorpay-webhook ─▶ Razorpay
```

| Piece | Where |
|---|---|
| Snapshot contract (`pitwall.fan-snapshot/1`) | `schema/fan-snapshot.schema.json`, `pitwall/predict/fan_export.py` |
| Publisher (licence-gated) | `pitwall/predict/fan_publish.py`, `.github/workflows/publish-snapshots.yml` |
| DB, RLS, fulfilment | `supabase/migrations/0001_init.sql` |
| Payments | `functions/` (webhook is the source of truth; price comes from the DB) |
| Front-end (no build step) | `web/` · what-if engine `web/src/whatif.js` |
| Design system | `docs/design-system.md` |

## Try it (demo mode, no backend)
```bash
cd app && npm ci && npm test
python3 -m http.server 8765 -d web     # open http://localhost:8765/?pass=1 for the pass view
```
Regenerate the example data from the public records: `python -m pitwall.predict.fan_export build --records predictions --out app/web/data/example`.

## Go live
1. Supabase project → run `supabase/migrations/0001_init.sql`. Set real prices in `products`.
2. Cloudflare Pages: root `app`, output `web`. Secrets: `RAZORPAY_WEBHOOK_SECRET`, `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`.
3. Razorpay webhook → `https://<site>/api/razorpay-webhook`, events `order.paid`, `payment.failed`, `refund.processed`.
4. Edit `web/config.js`: `mode: "live"`, Supabase URL + anon key, Razorpay key id.
5. Repo: secrets `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`; variables `PITWALL_LICENCE_CLEARED`, `PUBLISH_SNAPSHOTS=true` (only after licences are cleared).

## Free-tier budget and caveats
₹0 fixed cost: Cloudflare Pages/Functions and Supabase free tiers, GitHub Actions, per-transaction Razorpay fees.
Caveats: a free Supabase project pauses after a week of inactivity; default Supabase email is rate-limited (add SMTP before launch); Razorpay requires KYC.

## What is verified vs. not
Tested: schema validation of real snapshots, free payload cannot carry the matrix, scorecard matches the repo's track record, RLS rules on real Postgres (PGlite), webhook signatures and idempotency, server-side pricing, what-if invariants, colour contrast, free mode never fetches paid JSON.
Not tested: live Supabase/Razorpay/Cloudflare (needs your accounts), real payments.
