# Engineering and presentation contract

1. **Immutable input.** Verified ZIP → verified original CSV. Schema, timestamp convention, event keys and source count are pinned to the published snapshot. Changed revisions should be reviewed, never silently substituted.
2. **Typed mart.** SQLite STRICT with local interval start as the single-site primary key. Quantity is integer hundredths of kWh. Each batch is transactional. Exact repeats are no-ops, conflicting corrections require explicit resolution, and an unseen late event can be inserted out of order. There is no simulated live stream; this is a replayable local batch design. The compact mart tracks only fields required by the forecast. Original fields remain in the source snapshot.
3. **Reconciliation.** Require 35,040 unique grid points, 365 complete operating days and exactly 8,760 contiguous four-interval hourly bins. Sum of hourly kWh agrees to the cent with the raw meter. Source zeros never become missing. Incomplete delivery fails validation, rather than inventing readings.
4. **Release.** Run the pipeline and tests; publish only computed static JSON and attribution to the website. Train/test never touch synthetic test fixtures. The sanitized public repository may include the original credited source ZIP and code; the derived SQLite and caches are unnecessary.

### Output schema
- outputs/evaluation.json: source attribution, grain and forecast horizon, QA counts/checksums, split definitions, features, fold scores, test metrics and caveats.
- outputs/studio.json: same metadata plus days, one record per held-out local date. Arrays actual, forecast, baseline, lower and upper contain 24 kWh values ordered by hour start 00–23. Arrays round to four decimals for lightweight rendering. Daily totals/metrics are computed on full precision, so small rounding differences are expected. Metric improvement is relative reduction in hourly MAE, not cost.
- Peak hour is the first maximum in its series; display as local time. The simulation can multiply hourly kWh by a *user-chosen* unit tariff to illustrate sensitivity; never relabel it as a measured plant bill or forecast saving.
- The gallery on the business site is a consumer of this artifact, not the source of truth for model scores. Rebuild the project and redeploy the matching static JSON together.

### Verification
Run `python -m unittest discover -s tests -v` after rebuilding. Tests exercise idempotent reruns, conflicting-batch rollback, delayed records, calendar edges, missing/invalid inputs, pinned source completeness, lag timing, noninterference of future measurements, held-out replay coverage, score recomputation and interval consistency. The pipeline independently checks raw/aggregated reconciliation. Offline preview requires a local HTTP server if the UI fetches JSON; file:// cross-origin restrictions differ across browsers.
