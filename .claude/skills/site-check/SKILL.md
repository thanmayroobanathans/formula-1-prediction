---
name: site-check
description: Build and test the PITWALL website, then screenshot it at 1440x900 and 390x844 and report console errors.
disable-model-invocation: true
---

# Site check

Run from the repo root and report each step as pass/fail with the error text. Do not fix anything unless asked.

1. `cd site && npm test` (vitest).
2. `cd site && npm run build` (prebuild regenerates the credits page; `tsc --noEmit` + Vite).
3. `cd site && npx vite preview --port 4173 --strictPort &`, wait for the port, then
   `node .claude/skills/site-check/screens.mjs http://localhost:4173/ <outdir>`
   (outdir in the scratchpad, never in the repo). Stop the preview server afterwards.
4. Look at both screenshots and report: console errors, failed requests, horizontal overflow,
   anything overlapping or unreadable.

Playwright: if `require('playwright')` fails, run the script with `NODE_PATH=$(npm root -g)`.
