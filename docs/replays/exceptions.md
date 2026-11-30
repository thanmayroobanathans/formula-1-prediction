# Replays of comeback wins (winner started 6th or further back)

12 races, 2019-2025. Every model was trained only on races before each one and saw none of its results. These races are hand-picked to be the HARDEST for a grid-based forecast: a model that wins here can still lose on the normal races (pole wins most of the time), so read this next to the full 48-race backtest (reports/opt_report.md, reports/validation.md), never instead of it.

## Averages over these races

| Moment | Model | Mean P(win) of the winner | Median rank of the winner | Winner in top 3 | Mean race win log loss |
|---|---|---|---|---|---|
| Before the weekend | B0 grid slot | 25.1% | 1 | 67% | 0.1365 |
| Before the weekend | M1 stagewise | 40.8% | 1 | 83% | 0.1215 |
| Before the weekend | U1 unified | 37.7% | 1 | 83% | 0.1289 |
| After practice | B0 grid slot | 17.4% | 3 | 58% | 0.1679 |
| After practice | M1 stagewise | 39.8% | 1 | 83% | 0.1230 |
| After practice | U1 unified | 37.6% | 1 | 75% | 0.1286 |
| After qualifying (starting grid known) | B0 grid slot | 1.9% | 8 | 0% | 0.2627 |
| After qualifying (starting grid known) | M1 stagewise | 21.4% | 3 | 58% | 0.1788 |
| After qualifying (starting grid known) | U1 unified | 10.8% | 4 | 25% | 0.2054 |

## Race by race, after qualifying

| Race | Winner | Grid | B0 grid slot: P(win) (rank) | M1 stagewise: P(win) (rank) | U1 unified: P(win) (rank) |
|---|---|---|---|---|---|
| 2020 Italy | GAS | 10.0 | 1.4% (11) | 0.1% (12) | 0.3% (13) |
| 2020 Turkey | HAM | 6.0 | 2.7% (5) | 14.4% (3) | 6.8% (4) |
| 2021 Azerbaijan | PER | 6.0 | 3.6% (5) | 5.7% (4) | 4.5% (4) |
| 2021 Hungary | OCO | 8.0 | 1.1% (15) | 0.3% (11) | 0.5% (11) |
| 2021 São Paulo | HAM | 10.0 | 2.1% (7) | 5.2% (4) | 2.7% (5) |
| 2022 Hungary | VER | 10.0 | 2.7% (6) | 21.7% (1) | 10.9% (4) |
| 2022 Belgium | VER | 14.0 | 0.9% (10) | 17.4% (3) | 7.6% (5) |
| 2022 Italy | VER | 7.0 | 0.9% (11) | 46.1% (1) | 21.0% (2) |
| 2023 Miami | VER | 9.0 | 0.8% (15) | 13.0% (3) | 5.5% (4) |
| 2023 Belgium | VER | 6.0 | 3.0% (5) | 61.7% (1) | 25.6% (1) |
| 2023 United States | VER | 6.0 | 3.6% (4) | 69.2% (1) | 41.5% (1) |
| 2024 São Paulo | VER | 17.0 | 0.6% (16) | 2.1% (5) | 2.2% (4) |
