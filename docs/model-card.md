# Model card: historical day-ahead energy forecast

**Intended use.** Compare tomorrow's expected 24-hour plant energy profile with a familiar planning benchmark, and replay what actually happened. Not a billing estimator, control signal, reliability alarm, or live connection.

**Forecast issuance.** Each day at 00:00 local time, emit 24 predictions (hour starts 00:00–23:00) of that day's kWh per hour. Assumes preceding-day meter readings are finalized by then. A late source feed requires a new latency policy and another evaluation. Each successive historical forecast may use preceding actual observations, including those obtained earlier in the test period, but never test labels from that day or model refits during test.

**Features:** hour, weekday, weekend, cyclical hour; same hour 1/2/3/7/14/21/28 days ago; median of 4 corresponding prior-week weekdays; mean/min/max of yesterday's 24 hours. Direct calendar/lag features make the entire 24-hour path available at issuance; the model never recursively consumes its own predictions. Contemporaneous physical variables, load class, carbon output and future realized operations are excluded.

| Stage | Dates and decision |
|---|---|
| Feature warm-up | Jan 1–28 (28-day lag) |
| Selection, fold 1 | Fit Jan 29–Jul 31; assess Aug 1–31 |
| Selection, fold 2 | Fit Jan 29–Aug 31; assess Sep 1–30 |
| Refit winner | Through Sep 30 (5,880 eligible hourly examples) |
| Band calibration only | Oct 1–31 (744 hours) |
| Frozen-model, rolling-day replay | Nov 1–Dec 31 (1,464 hours, 61 complete days) |

Candidate with smallest pooled validation-hour MAE wins. Prespecified candidates: last week's matching hour (49.89 kWh); median of four matching past weeks (42.32); histogram gradient-boosted trees with absolute-error loss (35.96). Hyperparameters are fixed in source: 125 boosting iterations, 15 maximum leaves, 30 minimum samples/leaf, learning rate 0.07, L2=2, fixed seed, no random validation split. Predictions are clipped to zero.

**Held-out results:** MAE 33.83 vs 48.19 kWh; RMSE 66.47 vs 91.50 kWh. Bias −2.02 vs +7.61 kWh (forecast minus observed). Relative improvement = 100×(1−33.83456/48.18934). Daily total MAE 614.34 kWh, exact peak-hour agreement 13/61. Peak uses the first hour attaining the maximum on ties. December 25 had the largest daily sum of absolute hourly forecast errors; date alone does not establish why. There are no production plans, closures or plant shift logs in the input.

**Uncertainty:** sort absolute October hourly residuals; take rank ceil(0.90×(n+1)) and construct forecast ±140.28 kWh (lower bound floored at zero). Nominal 90% *pointwise* band achieved 91.80% coverage in this test; it is wide. Serial dependence, regime shifts, and a single calibration month mean no distribution-free guarantee or joint daily coverage claim. Do not add hourly bands to create a daily-total interval.

**Limits:** single site, year, and chronological test window. Exact peak timing is weak even though MAE improved; good average accuracy does not ensure operational peak precision or monetary gains. Utility demand charges often use subhourly readings, not the highest hourly energy value. This project uses no tariff contract, process schedule or causal intervention data. For a client pilot, benchmark on a recent season, assess cost-weighted peak misses, review late-data availability and agree on a decision threshold with the site team before deployment.
