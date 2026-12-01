# The receipts

<p><span class="verified">✓ Verified</span> Every forecast is saved and timestamped in the public git history before lights-out, then graded against the real result. Graded so far: <b>1</b> race; winner inside the model's top 3 in <b>1/1</b>. Hits and misses are both shown.</p>

<div class="receipts">
<article class="receipt"><header><h4>Qatar Grand Prix</h4><span class="pill">2026-11-29</span></header><div class="cols"><div><h5>Model call · POST-QUALI</h5><div class="pos hit"><span>P1 RUS</span><span>49%</span></div><div class="pos hit"><span>P2 ANT</span><span></span></div><div class="pos miss"><span>P3 NOR</span><span></span></div></div><div><h5>Podium result</h5><div class="pos"><span>P1 ANT</span><span class="miss">grid 2</span></div><div class="pos"><span>P2 RUS</span><span class="miss">grid 1</span></div><div class="pos"><span>P3 PIA</span><span class="miss">grid 4</span></div></div></div><footer>2/3 podium picks right · winner ANT was ranked 2 at 20%</footer></article>
</div>

<p><a class="button" href="https://github.com/thanmayroobanathans/formula-1-prediction/tree/main/app">Get the full grid for the next race</a></p>

<details class="hood" markdown="1"><summary>ENGINE TELEMETRY / UNDER THE HOOD</summary>


Every live prediction pitwall-f1 made BEFORE the race (records in `predictions/`, timestamped by their git commit), graded after it.

Log losses are averaged over driver rows (lower is better). Targets: the best open-source model found reaches 0.075 (win) and 0.191 (podium). B0 = the grid-slot baseline made at the same moment, from the same data.

## Running averages

| Moment | Races | Win LL | B0 win LL | Podium LL | B0 podium LL | Winner hit rate | Podium overlap |
|---|---|---|---|---|---|---|---|
| pre | 2 | 0.1125 | 0.1305 | 0.2710 | 0.3293 | 0% | 33% |
| practice | 1 | 0.1097 | 0.1488 | 0.2681 | 0.3138 | 0% | 33% |
| quali | 1 | 0.1186 | 0.1186 | 0.1556 | 0.1556 | 0% | 67% |

Targets: win 0.075, podium 0.191. With few races these averages are very noisy: read them as a diary, not a verdict.

## Every prediction

| Race | Moment | Made (UTC) | Win LL | B0 | Podium LL | B0 | Favourite | Winner | P(win) of winner |
|---|---|---|---|---|---|---|---|---|---|
| 2026 R22 Qatar Grand Prix | pre | 2026-11-26T00:37 | 0.1116 | 0.1305 | 0.2709 | 0.3293 | VER | ANT | 21.6% |
| 2026 R22 Qatar Grand Prix | pre | 2026-11-25T01:40 | 0.1133 | 0.1305 | 0.2711 | 0.3293 | VER | ANT | 19.7% |
| 2026 R22 Qatar Grand Prix | practice | 2026-11-28T04:17 | 0.1097 | 0.1488 | 0.2681 | 0.3138 | VER | ANT | 22.4% |
| 2026 R22 Qatar Grand Prix | quali | 2026-11-29T02:45 | 0.1186 | 0.1186 | 0.1556 | 0.1556 | RUS | ANT | 19.8% |

## Calibration (win, all moments)

When we said about p, the favourite won about this often:

| Mean predicted | Observed | Rows |
|---|---|---|
| 0.024 | 0.024 | 82 |
| 0.236 | 0.667 | 3 |
| 0.439 | 0.000 | 3 |

## Surprises and data checks

A surprise is a result the engine gave under 1% (e.g. a rookie on the podium in a slow car). By chance alone about 0.8 are expected so far; observed: 0.

_No surprises or data problems._

_Educational project, not betting advice. Not affiliated with Formula 1._


</details>
