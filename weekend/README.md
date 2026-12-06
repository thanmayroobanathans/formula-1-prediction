# weekend/ — this weekend's grid for the licence-clean (business) edition

f1db (CC BY 4.0) publishes a race weekend after the race, so on Saturday evening the
licence-clean engine has no qualifying for the coming race. Put it here and the
`quali` prediction runs from it; f1db always takes over once it has the data.

```
weekend/
  license.json                  required: who the data is from and on what terms
  2026-r23-qualifying.csv       position,driver,q1,q2,q3   (driver: f1db id or 3-letter code)
```

`license.json` uses the pitwall-ingest `LicenseTag` fields, for example a paid feed:

```json
{"source_name": "Acme Timing", "license_type": "proprietary-commercial",
 "commercial_allowed": true, "agreement_ref": "ACME-2026-7",
 "attribution_text": "Timing data © Acme, used under licence."}
```

Rules (enforced, see `pitwall/sources/licensed_weekend.py`):
- No `license.json` -> refused. A non-commercial licence -> refused in licence-clean mode.
  A tag that claims commercial use its licence doesn't grant -> refused.
- `proprietary-commercial` needs an `agreement_ref`.
- Positions must be 1..N with no gaps; drivers must have raced this season.

No `license.json` is committed here on purpose. Typing the grid in by hand from an
official classification is a legal question (database rights, the publisher's terms):
decide it with advice before you choose the tag. pitwall does not make that call for you.
