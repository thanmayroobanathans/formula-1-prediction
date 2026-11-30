# How it works

pitwall-f1 is a forecaster, not a fortune teller. It never names a winner. It says how likely
each driver is to win, reach the podium, score points or retire — and it is judged on whether
those odds turn out to be honest.

## Three forecasts every race weekend

| When | What the model knows |
|---|---|
| **Before the weekend** (Thursday) | Recent form, each car's and driver's estimated pace, the circuit, the weather forecast |
| **After practice** (Friday night) | …plus long-run pace from practice |
| **After qualifying** (Saturday night) | …plus the starting grid, with known grid penalties applied |

Each forecast is saved in the public code repository **before the race starts**, with a
timestamp that cannot be changed afterwards. After the race it is graded on the
[track record](track-record.md).

## What happens inside, in four steps

1. **Strength.** Every car and every driver carries an estimated pace that is updated after
   each race, together with how sure the model is about it. A new driver, or a car after a big
   rule change, starts with wide uncertainty.
2. **Position.** Once the grid is known it matters enormously — pole position is worth far more
   than second place — and the model learns how much, and how much easier overtaking is at some
   circuits than at others.
3. **Simulation.** The race is run 20,000 times on a computer. Each simulated race includes the
   chance of retirements and a dose of luck. The share of simulated races a driver wins becomes
   their chance of winning.
4. **Discipline.** A new idea only replaces the current forecast if it beats it on races it has
   never seen, by a margin too large to be luck. Most ideas fail this test — and that is the
   point.

## What it does not know

No one can know on Saturday night whether there will be a first-lap collision, an engine
failure, a perfectly timed safety car or a sudden shower. That is why the forecasts are odds,
and why even a perfect forecaster would be wrong about the winner quite often.

## Where the data comes from

All free: race history from [f1db](https://github.com/f1db/f1db), recent results from
[Jolpica](https://github.com/jolpica/jolpica-f1), practice and race-control data from
[OpenF1](https://openf1.org) and weather from [Open-Meteo](https://open-meteo.com).
Nothing paid, and no betting-company data.

For every technical detail, see the [handbook](handbook.md) and the [methods](methods.md).
