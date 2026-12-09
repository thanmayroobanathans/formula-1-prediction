# pitwall-f1

*Formula 1, forecast with care.*

[![tests](https://github.com/thanmayroobanathans/formula-1-prediction/actions/workflows/tests.yml/badge.svg)](https://github.com/thanmayroobanathans/formula-1-prediction/actions/workflows/tests.yml)

Before every Grand Prix, pitwall-f1 states — in writing, with a timestamp — how likely each
driver is to win, reach the podium, score points or retire. After the race, it grades itself
in public. Nothing is edited after the fact.

It is a small, readable Python library, built step by step as a learning project by a
first-year Mechanical Engineering student, using free data only.

**[Latest predictions](https://thanmayroobanathans.github.io/formula-1-prediction/)** ·
[Track record](reports/track_record.md) ·
[Handbook](docs/handbook.md) ·
[Methods](docs/methods.md) ·
[Changelog](CHANGELOG.md)

> An educational project. **Not betting advice.** Not affiliated with Formula 1.
> F1, FORMULA ONE and related marks are trademarks of Formula One Licensing B.V.

---

## The idea, in one minute

A race cannot be known in advance. A safety car, a shower of rain, a first-lap collision —
these are chance, not information. So pitwall-f1 does not name a winner. It gives **odds**,
and it judges itself on whether those odds were honest: when it says *30%*, that should
happen about three times in ten.

It speaks three times each weekend:

| When | What it knows |
|---|---|
| **Before the weekend** | Form, car and driver strength, the circuit, the weather forecast |
| **After practice** | …plus long-run pace from practice |
| **After qualifying** | …plus the starting grid, with known grid penalties applied |

Each forecast is saved to this repository *before* the lights go out, and scored once the
chequered flag has fallen.

## How it thinks

1. **Strength.** Every car and every driver carries an estimated pace, updated race by race,
   with an honest measure of uncertainty.
2. **Position.** On Saturday evening, the grid matters a great deal — pole is worth far more
   than second — and the model learns exactly how much, circuit by circuit.
3. **Simulation.** The race is run twenty thousand times in the computer; the share of races
   each driver wins becomes their probability.
4. **Discipline.** A new idea joins the forecasts only if it beats the current one on races
   it has never seen, by a margin too large to be luck. Most ideas do not.

## How good is it?

Plainly put:

- **Before qualifying**, the models clearly beat the simple rule of following recent form
  and practice pace.
- **After qualifying**, the starting grid is very hard to improve upon. The single model
  U1 is about **6% better than the grid on average** — but over 48 test races that cannot yet
  be told apart from luck, so the official after-qualifying forecast still follows the grid.
- **Against the betting market** (Polymarket, 2025), the market is a little sharper at every
  stage, though no gap is statistically clear over 17 races.

The full figures, intervals and caveats are in the [track record](reports/track_record.md),
[validation](reports/validation.md), [optimiser](reports/opt_report.md) and
[market](reports/market_backtest.md) reports.

## Begin

Python 3.11 or newer.

```bash
pip install "pitwall-f1[ml] @ git+https://github.com/thanmayroobanathans/formula-1-prediction.git"
```

Look at a race:

```python
import pitwall

session = pitwall.get_session(2024, "Monza").load()
print(session.results[["Position", "Driver", "Team", "Points"]].head())
```

Ask about the next one:

```bash
pitwall-f1 next                               # the next race and its latest forecast
pitwall-f1 predict next --moment quali        # a fresh forecast after qualifying
pitwall-f1 report 2026 Abu --moment quali     # the race preview as a PDF
```

Installation options, every command, the data sources, the automation and the full
methodology are in the **[handbook](docs/handbook.md)**.

## What else it does

- **Analysis:** tyre degradation, fuel effect, pace comparisons with honest intervals,
  championship odds.
- **Replays:** any past race predicted as if it were live — useful for seeing where a model
  breaks (Verstappen from 17th at São Paulo in 2024, for one).
- **Race previews:** a PDF per race, with a *comeback watch* for fast cars starting out of
  position.
- **Plots:** lap times, strategy, telemetry and title fights, in a dark FastF1-style theme.

## Sources and thanks

Built on free data: [f1db](https://github.com/f1db/f1db) (CC BY 4.0),
[Jolpica-F1](https://github.com/jolpica/jolpica-f1), [OpenF1](https://openf1.org)
(CC BY-NC-SA 4.0) and [Open-Meteo](https://open-meteo.com) (CC BY 4.0). Inspired by
[FastF1](https://github.com/theOehrly/Fast-F1). Live Timing and telemetry are optional and
use only your own F1 TV token; the forecasts never do.

Code under the MIT licence. Data keeps its own licence; because of OpenF1's terms, the
forecasts are for non-commercial use.

### Licensing mode (`DATA_MODE`)

Every source, library, model and asset is listed in
[`licences/registry.json`](licences/registry.json) with its URL, licence, attribution text
and whether commercial use is allowed. The site's
[Non-affiliation and credits](site/public/legal/disclaimer.html) page is generated from it.

- `DATA_MODE=open` (default; the free site, GitHub Pages and Cloudflare builds): any openly
  licensed source or asset, including non-commercial (NC) ones such as Jolpica and OpenF1.
- `DATA_MODE=commercial` (the paid edition): only entries with `"commercial": true`. The
  engine runs licence-clean (f1db only, plus the pitwall-ingest commercial-only filter),
  `fan_export` exports clean records only, and the site build fails if it uses an NC asset.

Set it as the repository variable `DATA_MODE` for the workflows, or in the environment
locally.
