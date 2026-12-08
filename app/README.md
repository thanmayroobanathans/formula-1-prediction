# Pitwall web app (free and open source)

A static site: no accounts, no payments, no database, no API functions, no secrets.

```
predictions/*.json (licence-clean forecast records, made by the predict workflow)
        └─ update-site-data workflow ─▶ app/web/data/*.json ─▶ Cloudflare (static assets) ─▶ browser
```

- **Forecasts** are public JSON in `web/data/` (`index.json`, `<gp>/<session>.free.json`,
  `.paid.json` = the full 20-driver grid, `scorecards.json`). The name `paid` is historical:
  everything is free.
- **Only licence-clean records** are exported (`licence_mode: "clean"`, data from f1db only,
  CC BY 4.0). Race results for the receipts also come from f1db. See `docs/licensing.md`.
- **Support**: set `supportUrl` in `web/config.js` to a Buy Me a Coffee / Ko-fi / UPI page.
  Empty = no button. Support is a gift and unlocks nothing.
- **Strategy lab**: rain / safety-car / grid-penalty what-if, computed in the browser
  (`web/src/whatif.js`); the coefficients are assumed, and labelled so.

## Hosting (free)

Cloudflare Workers/Pages static assets from `app/web` (`wrangler.jsonc` in `app/` and in the
repo root). Connect the GitHub repo to the `pitwall-passes` project: root directory `app`,
build command empty, deploy command `npx wrangler deploy`. Every push to `main` redeploys.

## Tests

```bash
cd app && npm test        # Node + Playwright (needs chromium for the UI tests)
```

Tests cover rendering on desktop and phone, the dark/parchment themes, the what-if maths,
the support link, no sign-in/payment UI, no betting copy, and that the shipped data is
licence-clean.
