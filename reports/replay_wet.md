# Replays of wet races

12 races, 2019-2025. Every model was trained only on races before each one and saw none of its results. These races are a hand-picked group, so a model that does well here can still lose on the others: read this next to the full 48-race backtest (reports/opt_report.md, reports/validation.md), never instead of it.

## Averages over these races

| Moment | Model | Mean P(win) of the winner | Median rank of the winner | Winner in top 3 | Mean race win log loss |
|---|---|---|---|---|---|
| Before the weekend | B0 grid slot | 26.5% | 1 | 67% | 0.1198 |
| Before the weekend | M1 stagewise | 42.0% | 1 | 100% | 0.0832 |
| Before the weekend | U1 unified | 41.8% | 1 | 92% | 0.0834 |
| After practice | B0 grid slot | 14.9% | 4 | 50% | 0.1762 |
| After practice | M1 stagewise | 41.5% | 1 | 92% | 0.0843 |
| After practice | U1 unified | 42.5% | 1 | 92% | 0.0816 |
| After qualifying (starting grid known) | B0 grid slot | 29.7% | 1 | 92% | 0.1169 |
| After qualifying (starting grid known) | M1 stagewise | 46.0% | 1 | 92% | 0.0860 |
| After qualifying (starting grid known) | U1 unified | 46.2% | 1 | 92% | 0.0890 |

## Race by race, after qualifying

| Race | Winner | Grid | B0 grid slot: P(win) (rank) | M1 stagewise: P(win) (rank) | U1 unified: P(win) (rank) |
|---|---|---|---|---|---|
| 2020 Hungary | HAM | 1.0 | 32.8% (1) | 55.2% (1) | 59.6% (1) |
| 2022 Emilia Romagna | VER | 1.0 | 41.3% (1) | 40.7% (1) | 50.7% (1) |
| 2022 Netherlands | VER | 1.0 | 40.0% (1) | 68.6% (1) | 72.9% (1) |
| 2022 Japan | VER | 1.0 | 39.8% (1) | 66.4% (1) | 69.6% (1) |
| 2023 Monaco | VER | 1.0 | 42.2% (1) | 60.0% (1) | 62.8% (1) |
| 2023 Netherlands | VER | 1.0 | 43.7% (1) | 92.3% (1) | 89.2% (1) |
| 2024 Canada | VER | 2.0 | 19.6% (2) | 70.1% (1) | 52.1% (1) |
| 2024 Great Britain | HAM | 2.0 | 20.5% (2) | 13.1% (3) | 15.5% (3) |
| 2024 São Paulo | VER | 17.0 | 0.6% (16) | 2.1% (5) | 2.2% (4) |
| 2025 Australia | NOR | 1.0 | 45.0% (1) | 30.3% (1) | 49.5% (1) |
| 2025 Great Britain | NOR | 3.0 | 10.0% (3) | 29.8% (1) | 14.7% (3) |
| 2025 Belgium | PIA | 2.0 | 21.0% (2) | 23.7% (2) | 15.1% (2) |
