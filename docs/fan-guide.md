# Fan guide: reading the forecasts

## "30% to win" — what does that mean?

Picture the race being run ten times in identical conditions. A driver with 30% wins about
three of them. So a 30% favourite **losing** is not a mistake; it is what happens seven times
out of ten. A forecaster is good when its 30%s come true about 30% of the time.

## The numbers on a forecast page

| Column | Meaning |
|---|---|
| **Win** | Chance of winning the race |
| **Podium** | Chance of finishing in the top three |
| **Points** | Chance of finishing in the top ten |
| **DNF** | Chance of not finishing (crash, failure, …) |
| **Exp. pos** | The average finishing position over all simulated races |
| **B0 win** | What a very simple rule — "follow the grid" — would say, for comparison |

## How we keep score

We use **log loss**: a score that punishes being confident and wrong much more than being
unsure. Giving the winner 50% costs little; giving the winner 1% costs a lot. Lower is better.
It rewards honest odds rather than bold guesses.

## Why "follow the grid" is so hard to beat after qualifying

Pole position wins around half of all races, and in some seasons two thirds. Once the grid is
known, most of the useful information is already in it. The model's job is to add what the grid
misses — a fast car starting out of position, a circuit where passing is easy — without being
fooled by noise.

## Famous upsets the model studies

| Race | What happened |
|---|---|
| São Paulo 2024 | Verstappen won from 17th on the grid, in the rain |
| Belgium 2022 | Verstappen won from 14th after engine penalties |
| Germany 2018 | Hamilton won from 14th after the leader crashed in the rain |
| Hungary 2021 | Ocon won after a first-lap pile-up on a wet track |

See how each model handled them in the [replays](replays.md).

## Glossary

- **Grid / pole position** — the starting order, set by qualifying (and penalties); pole is first.
- **Grid penalty** — places a driver is moved back, e.g. for using extra engine parts.
- **Safety car (SC) / virtual safety car (VSC)** — the race is neutralised after an incident;
  gaps shrink and strategies change.
- **Long run** — a stint of many laps in practice, the best clue to race pace.
- **Calibration** — when 30% forecasts happen 30% of the time.
- **Backtest** — predicting past races using only what was known before each one.

*This is an educational project. It is not betting advice.*
