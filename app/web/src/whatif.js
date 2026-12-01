// What-if engine. Runs in the browser; no server round-trip, no paid data leaves the page.
//
// Model: Plackett-Luce finishing order sampled with Gumbel noise. Scores are ln(win chance),
// so with no scenario change the sampled win chances equal the published ones. A scenario
// (rain, safety-car likelihood, grid penalties) changes the scores/DNF odds; the answer is the
// PUBLISHED number plus (scenario sim - neutral sim), both on the same random draws, so sampling
// noise cancels. The coefficients below are ASSUMED, not fitted. The UI says so.

export function rng(seed) {                       // mulberry32: small, fast, reproducible
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return (((t ^ (t >>> 14)) >>> 0) / 4294967296);
  };
}

const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));

/** Apply grid penalties (places back, per driver code) to the qualifying grid. Returns code -> slot. */
export function penalisedGrid(drivers, penalties) {
  const order = drivers.filter(d => d.grid).slice().sort((a, b) => a.grid - b.grid).map(d => d.code);
  for (const [code, back] of Object.entries(penalties || {})) {
    const from = order.indexOf(code);
    if (from < 0 || !back) continue;
    order.splice(from, 1);
    order.splice(Math.min(order.length, from + back), 0, code);
  }
  const slots = {};
  order.forEach((c, i) => { slots[c] = i + 1; });
  return slots;
}

function scoresFor(w, scenario) {
  const base = w.drivers.map(d => d.score);
  if (!scenario.penalties || !w.slot_prior) return base;
  const slots = penalisedGrid(w.drivers, scenario.penalties);
  const prior = s => Math.log(Math.max(w.slot_prior[String(s)] ?? 1e-4, 1e-4));
  return w.drivers.map((d, i) => (d.grid && slots[d.code])
    ? base[i] + prior(slots[d.code]) - prior(d.grid) : base[i]);
}

function simulate(w, scores, dnf, chaos, draws, n) {
  const k = w.drivers.length;
  const win = new Float64Array(k), pod = new Float64Array(k), pts = new Float64Array(k), out = new Float64Array(k);
  const key = new Float64Array(k), idx = new Array(k);
  for (let s = 0; s < n; s++) {
    for (let i = 0; i < k; i++) {
      const g = -Math.log(-Math.log(draws.g[s * k + i]));
      const retired = draws.u[s * k + i] < dnf[i];
      key[i] = retired ? -1e9 + g : scores[i] * chaos + g;
      if (retired) out[i]++;
      idx[i] = i;
    }
    idx.sort((a, b) => key[b] - key[a]);
    win[idx[0]]++;
    for (let r = 0; r < 3; r++) pod[idx[r]]++;
    for (let r = 0; r < 10; r++) pts[idx[r]]++;
  }
  return { win, pod, pts, dnf: out };
}

/**
 * published: [{code, win, podium, points, dnf}] from the paid snapshot.
 * w: snapshot.whatif. scenario: {rain_pct, sc_pct, penalties:{CODE: placesBack}}.
 * Returns the same rows with scenario numbers, and `changed` flags.
 */
export function scenario(published, w, sc = {}) {
  const n = w.n_sims || 12000, k = w.drivers.length, A = w.assumptions;
  const rnd = rng(w.seed || 1);
  const draws = { g: new Float64Array(n * k), u: new Float64Array(n * k) };
  for (let i = 0; i < draws.g.length; i++) { draws.g[i] = clamp(rnd(), 1e-12, 1 - 1e-12); draws.u[i] = rnd(); }
  const dr = ((sc.rain_pct ?? w.neutral.rain_pct) - w.neutral.rain_pct) / 100;
  const ds = ((sc.sc_pct ?? w.neutral.sc_pct) - w.neutral.sc_pct) / 100;
  const chaos = clamp((1 - A.wet_sharpness * dr) * (1 - A.sc_sharpness * ds), 0.2, 1.6);
  const dnfNew = w.drivers.map(d => clamp(d.dnf + A.wet_dnf_add * dr + A.sc_dnf_add * ds, 0.005, 0.6));
  const dnfOld = w.drivers.map(d => d.dnf);
  const base = simulate(w, w.drivers.map(d => d.score), dnfOld, 1, draws, n);
  const alt = simulate(w, scoresFor(w, sc), dnfNew, chaos, draws, n);
  const by = Object.fromEntries(published.map(p => [p.code, p]));
  const rows = w.drivers.map((d, i) => {
    const p = by[d.code];
    const mix = (pub, a, b) => clamp(pub + (a[i] - b[i]) / n, 0, 1);
    return { code: d.code,
      win: mix(p.win, alt.win, base.win), podium: mix(p.podium, alt.pod, base.pod),
      points: mix(p.points, alt.pts, base.pts), dnf: mix(p.dnf, alt.dnf, base.dnf) };
  });
  // Win chances and DNF-free totals must still add up: renormalise the three that have a fixed sum.
  for (const key of ["win", "podium", "points"]) {
    const total = published.reduce((a, r) => a + r[key], 0);   // the published total (1, 3, 10 up to rounding)
    const s = rows.reduce((a, r) => a + r[key], 0) || 1;
    for (const r of rows) r[key] = Math.min(1, r[key] * total / s);
  }
  return rows;
}
