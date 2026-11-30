# Replays of wins from 2nd on the grid

34 races, 2019-2025. Every model was trained only on races before each one and saw none of its results. These races are a hand-picked group, so a model that does well here can still lose on the others: read this next to the full 48-race backtest (reports/opt_report.md, reports/validation.md), never instead of it.

## Averages over these races

| Moment | Model | Mean P(win) of the winner | Median rank of the winner | Winner in top 3 | Mean race win log loss |
|---|---|---|---|---|---|
| Before the weekend | B0 grid slot | 26.1% | 1 | 79% | 0.1229 |
| Before the weekend | M1 stagewise | 32.8% | 1 | 79% | 0.1161 |
| Before the weekend | U1 unified | 32.6% | 1 | 71% | 0.1159 |
| After practice | B0 grid slot | 15.2% | 4 | 47% | 0.1737 |
| After practice | M1 stagewise | 32.7% | 1 | 74% | 0.1169 |
| After practice | U1 unified | 33.2% | 1 | 71% | 0.1156 |
| After qualifying (starting grid known) | B0 grid slot | 21.4% | 2 | 100% | 0.1230 |
| After qualifying (starting grid known) | M1 stagewise | 37.1% | 2 | 97% | 0.1013 |
| After qualifying (starting grid known) | U1 unified | 29.1% | 2 | 97% | 0.1162 |

## Race by race, after qualifying

| Race | Winner | Grid | B0 grid slot: P(win) (rank) | M1 stagewise: P(win) (rank) | U1 unified: P(win) (rank) |
|---|---|---|---|---|---|
| 2019 Australia | BOT | 2.0 | 17.1% (2) | 16.8% (2) | 17.3% (2) |
| 2019 China | HAM | 2.0 | 18.6% (2) | 25.1% (1) | 21.1% (2) |
| 2019 Spain | HAM | 2.0 | 20.0% (2) | 43.8% (1) | 37.1% (1) |
| 2019 Canada | HAM | 2.0 | 21.3% (2) | 45.5% (1) | 36.5% (2) |
| 2019 Austria | VER | 2.0 | 22.4% (2) | 6.1% (4) | 9.9% (4) |
| 2019 Great Britain | HAM | 2.0 | 24.0% (2) | 48.3% (1) | 38.9% (2) |
| 2019 Germany | VER | 2.0 | 25.5% (2) | 10.0% (3) | 13.9% (3) |
| 2019 Russia | HAM | 2.0 | 25.0% (2) | 21.3% (3) | 21.3% (3) |
| 2020 Eifel | HAM | 2.0 | 20.8% (2) | 45.8% (1) | 33.5% (1) |
| 2020 Emilia Romagna | HAM | 2.0 | 21.6% (2) | 49.2% (1) | 34.6% (2) |
| 2021 Bahrain | HAM | 2.0 | 21.5% (2) | 27.4% (2) | 19.6% (2) |
| 2021 Portugal | HAM | 2.0 | 22.2% (2) | 28.7% (2) | 23.8% (2) |
| 2021 Monaco | VER | 2.0 | 36.1% (1) | 61.4% (1) | 69.8% (1) |
| 2021 Great Britain | HAM | 2.0 | 21.6% (2) | 18.6% (2) | 16.8% (2) |
| 2021 Italy | RIC | 2.0 | 21.7% (2) | 5.6% (3) | 9.3% (3) |
| 2022 Spain | VER | 2.0 | 19.8% (2) | 45.6% (1) | 32.7% (2) |
| 2022 Austria | LEC | 2.0 | 19.8% (2) | 15.0% (2) | 12.7% (2) |
| 2022 France | VER | 2.0 | 20.5% (2) | 57.9% (1) | 40.8% (2) |
| 2022 Singapore | PER | 2.0 | 20.5% (2) | 21.5% (3) | 19.4% (2) |
| 2022 United States | VER | 2.0 | 21.0% (2) | 73.1% (1) | 51.6% (1) |
| 2023 Hungary | VER | 2.0 | 19.5% (2) | 77.7% (1) | 43.8% (1) |
| 2023 Italy | VER | 2.0 | 19.9% (2) | 85.4% (1) | 66.6% (1) |
| 2023 Las Vegas | VER | 2.0 | 19.6% (2) | 84.3% (1) | 69.8% (1) |
| 2024 Australia | SAI | 2.0 | 19.8% (2) | 7.9% (2) | 8.5% (2) |
| 2024 Canada | VER | 2.0 | 19.6% (2) | 70.1% (1) | 52.1% (1) |
| 2024 Spain | VER | 2.0 | 20.1% (2) | 66.2% (1) | 44.9% (1) |
| 2024 Great Britain | HAM | 2.0 | 20.5% (2) | 13.1% (3) | 15.5% (3) |
| 2024 Hungary | PIA | 2.0 | 21.0% (2) | 7.9% (3) | 7.6% (3) |
| 2024 Azerbaijan | PIA | 2.0 | 21.1% (2) | 12.2% (3) | 8.7% (3) |
| 2024 Qatar | VER | 2.0 | 21.0% (2) | 51.4% (1) | 39.7% (1) |
| 2025 Saudi Arabia | PIA | 2.0 | 20.8% (2) | 18.8% (3) | 11.2% (2) |
| 2025 Emilia Romagna | VER | 2.0 | 21.1% (2) | 21.5% (3) | 16.3% (3) |
| 2025 Belgium | PIA | 2.0 | 21.0% (2) | 23.7% (2) | 15.1% (2) |
| 2025 Las Vegas | VER | 2.0 | 20.5% (2) | 54.1% (1) | 29.9% (2) |
