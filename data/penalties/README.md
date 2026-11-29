# Grid penalties (hand-typed)

`grid_penalties.csv` lists FIA grid penalties that the free OpenF1 race control feed does not
carry. The live `quali` prediction (and only that moment) applies them to the qualifying order,
so the model sees the real starting grid, as it did in training.

```
Year,Round,DriverId,Places,Kind,Note
2026,22,lando-norris,10,places,power unit element
2026,22,max-verstappen,0,pit_lane,car modified in parc ferme
```

- `Kind` is `places` (needs `Places >= 1`), `pit_lane` or `back`.
- Lines starting with `#` are comments. A bad row stops the prediction with a clear message.
- Source your numbers from the official documents. Never commit anything else in `data/`.
