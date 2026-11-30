# Replays of wet races

21 races, 2019-2025. Every model was trained only on races before each one and saw none of its results. These races are a hand-picked group, so a model that does well here can still lose on the others: read this next to the full 48-race backtest (reports/opt_report.md, reports/validation.md), never instead of it.

## Averages over these races

| Moment | Model | Mean P(win) of the winner | Median rank of the winner | Winner in top 3 | Mean race win log loss |
|---|---|---|---|---|---|
| Before the weekend | B0 grid slot | 22.2% | 3 | 57% | 0.1395 |
| Before the weekend | M1 stagewise | 33.1% | 1 | 90% | 0.1158 |
| Before the weekend | U1 unified | 32.7% | 1 | 81% | 0.1199 |
| After practice | B0 grid slot | 15.2% | 4 | 43% | 0.1730 |
| After practice | M1 stagewise | 32.9% | 1 | 86% | 0.1165 |
| After practice | U1 unified | 33.2% | 1 | 81% | 0.1188 |
| After qualifying (starting grid known) | B0 grid slot | 24.2% | 2 | 81% | 0.1364 |
| After qualifying (starting grid known) | M1 stagewise | 35.8% | 1 | 90% | 0.1131 |
| After qualifying (starting grid known) | U1 unified | 35.4% | 2 | 86% | 0.1149 |

## Race by race, after qualifying

| Race | Winner | Grid | B0 grid slot: P(win) (rank) | M1 stagewise: P(win) (rank) | U1 unified: P(win) (rank) |
|---|---|---|---|---|---|
| 2019 Germany | VER | 2.0 | 25.5% (2) | 10.0% (3) | 13.9% (3) |
| 2020 Hungary | HAM | 1.0 | 32.8% (1) | 55.2% (1) | 59.6% (1) |
| 2020 Turkey | HAM | 6.0 | 2.7% (5) | 14.4% (3) | 6.8% (4) |
| 2021 Emilia Romagna | VER | 3.0 | 11.3% (3) | 35.9% (1) | 29.2% (2) |
| 2021 Hungary | OCO | 8.0 | 1.1% (15) | 0.3% (11) | 0.5% (11) |
| 2021 Belgium | VER | 1.0 | 37.8% (1) | 49.2% (1) | 56.4% (1) |
| 2021 Russia | HAM | 4.0 | 3.2% (5) | 37.6% (1) | 18.3% (3) |
| 2021 Turkey | BOT | 1.0 | 38.3% (1) | 11.8% (2) | 26.9% (2) |
| 2022 Emilia Romagna | VER | 1.0 | 41.3% (1) | 40.7% (1) | 50.7% (1) |
| 2022 Monaco | PER | 3.0 | 11.2% (3) | 18.5% (2) | 17.2% (3) |
| 2022 Netherlands | VER | 1.0 | 40.0% (1) | 68.6% (1) | 72.9% (1) |
| 2022 Singapore | PER | 2.0 | 20.5% (2) | 21.5% (3) | 19.4% (2) |
| 2022 Japan | VER | 1.0 | 39.8% (1) | 66.4% (1) | 69.6% (1) |
| 2023 Monaco | VER | 1.0 | 42.2% (1) | 60.0% (1) | 62.8% (1) |
| 2023 Netherlands | VER | 1.0 | 43.7% (1) | 92.3% (1) | 89.2% (1) |
| 2024 Canada | VER | 2.0 | 19.6% (2) | 70.1% (1) | 52.1% (1) |
| 2024 Great Britain | HAM | 2.0 | 20.5% (2) | 13.1% (3) | 15.5% (3) |
| 2024 São Paulo | VER | 17.0 | 0.6% (16) | 2.1% (5) | 2.2% (4) |
| 2025 Australia | NOR | 1.0 | 45.0% (1) | 30.3% (1) | 49.5% (1) |
| 2025 Great Britain | NOR | 3.0 | 10.0% (3) | 29.8% (1) | 14.7% (3) |
| 2025 Belgium | PIA | 2.0 | 21.0% (2) | 23.7% (2) | 15.0% (2) |
