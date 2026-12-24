# Plant Energy Intelligence
**CleverStreams LLC · Manufacturing and operations · Case study, not a customer deployment**

Can a plant manager get a more reliable hourly energy plan for tomorrow than simply copying last week? This reproducible project turns real industrial meter readings into a day-ahead forecast and a browser-ready replay. It asks an equally important question: **is the forecast precise enough to act on?**

## Explore online (no installation needed)

**[Visit the live Intelligence Hub](https://cleverstreams.knitcinch256.chatgpt.site/plant-energy.html) · [Open the interactive Launch Studio](https://cleverstreams.knitcinch256.chatgpt.site/plant-energy-studio.html)**

These public demos open directly in a web browser. No Power BI Desktop, Python, or local server is required.

## Power BI interactive report

![Plant Energy forecast review with KPI cards and hourly error comparison](powerbi/dashboard.png)

*Native Power BI Desktop report export, rendered to PNG from Power BI's PDF output. All slicers cleared. The image is static; open the PBIP for interaction.*

**[Open the Power BI project and instructions](powerbi/)** — download or clone the entire repository, open `powerbi/PlantEnergy.pbip` in Power BI Desktop for Windows, then refresh the embedded snapshot. Use the month and day slicers to compare forecast, observed energy, and benchmark error. Offline source checks passed. On Windows, the opened report was refreshed, matched all four headline values, and the November slicer recalculated the comparison (36.48 vs. 56.74 kWh MAE; 35.70% less error). The pre-opened copy and exported canvas matched the repository design and figures; exact-commit native loading was not separately attested.

## The answer on this benchmark

| November–December 2018, 61 days | Same hour last week | Gradient-boosted trees |
|---|---:|---:|
| Mean absolute hourly error (kWh) | 48.19 | **33.83** |
| Root mean square hourly error (kWh) | 91.50 | **66.47** |
| Mean signed hourly error (forecast minus actual, kWh) | +7.61 | −2.02 |

The model lowered hourly MAE by **29.79%** across 1,464 out-of-sample hours. That is a reduction **in forecast error**, not energy use or cost. The hour of maximum consumption was correctly identified on only **13 of 61 days (21.3%)**, and daily-total absolute error averaged **614.34 kWh**. Use the curve to plan a discussion about expected energy needs, not to dispatch equipment or promise savings. A global empirical 90% pointwise band covered 91.8% of the held-out hours but had a wide half-width of 140.28 kWh.

## Rebuild locally

Requires Python 3.12 and SQLite 3.37+ (normally supplied with Python). From the repository root:

```bash
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell instead: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py
python -m unittest discover -s tests -v
```

The pinned UCI ZIP is bundled for offline data access after installation. If absent, the pipeline downloads the pinned source from UCI and verifies its SHA-256; a changed source fails closed instead of silently changing results. The input ZIP is never overwritten by a normal run. Models train in memory on CPU; no API key, managed database, or cloud account is needed. Storage: a small SQLite database plus two JSON outputs. CI repeats the command and tests; local tests are run before delivery. Recipes here are not assertions that hosted CI has already run.

## Optional: Run the Hub and Launch Studio locally (developers)

The client-facing pages are included under `web/`. They are static and read the very same `outputs/studio.json` the tested model emits, so rebuilding the pipeline updates the replay without copying files. From this project root:

```bash
python -m http.server 8000 --bind 127.0.0.1
```

After starting the local server, open `http://127.0.0.1:8000/web/plant-energy.html` for the project Hub. This address works only on the computer running that server; for the public demo, use the live links above. Select **Launch Studio** to replay a historical day in a separate tab. Change the date, reveal the measured curve, compare last week, and try a clearly marked tariff scenario. Or open `http://127.0.0.1:8000/web/plant-energy-studio.html` directly. No external scripts or data API are needed. Brand/home/contact links lead to the public CleverStreams company site. Do not double-click the HTML files: browsers typically prevent local files from fetching JSON.

## From meter to decision

```text
Licensed UCI ZIP → verify bytes & schema → normalize quarter-hour endpoints
       → SQLite meter (event key + integer hundredths of kWh)
       → hourly SQL view (exactly four intervals; energy reconciles)
       → lag/calendar features known at forecast origin
       → expanding validation → frozen model → October calibration
       → untouched test days → evaluation.json + studio.json → Hub / Studio
```

- **Engineering:** verifies source checksums, date/weekday/clock agreement, uniqueness and completeness. Idempotent upserts accept late and exact duplicate rows; conflicting energy readings stop the batch and roll it back. The synthetic intake fixture validates those edge cases, not model accuracy.
- **Analytics:** 35,040 source readings in 2018 aggregate to 8,760 complete hours and **959,636.71 kWh**; one real zero is preserved, not imputed. No holes or duplicate interval keys in this source. We make no live-data or multi-site claims.
- **ML:** three candidates, time-ordered selection, explicit same-hour-last-week benchmark, untouched test period, simple uncertainty calibration, temporal-leakage tests, and error analysis. See [model card](docs/model-card.md).
- **Delivery:** [summary metrics](outputs/evaluation.json), [hourly interactive replay payload](outputs/studio.json), [data and licensing](docs/data-card.md), [warehouse and interface](docs/engineering.md).

## Source and rights

V E, S., Shin, C., & Cho, Y. (2021). *Steel Industry Energy Consumption* [Dataset]. UCI Machine Learning Repository. [DOI 10.24432/C52G8C](https://doi.org/10.24432/C52G8C), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Study data were gathered at DAEWOO Steel in Gwangyang, South Korea. Source and transformations are credited in the data card. This independent demonstration does not imply an affiliation with the plant, dataset authors, or UCI. The source-data license is not a blanket license for CleverStreams software or branding.
