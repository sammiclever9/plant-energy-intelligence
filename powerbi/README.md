# Plant Energy | Power BI Desktop report

**Can tomorrow’s hourly energy plan improve on copying last week?** Compare the day-ahead forecast against a same-hour-prior-week benchmark for one steel plant in South Korea. This report uses the 1,464 test hours from November and December 2018 already published in [the project replay](../outputs/studio.json). No synthetic observations are used for forecast performance.

## Open and explore

1. Download the repository as a ZIP and extract it, or clone it. Keep the project entry point and both sibling folders together in the powerbi directory.
2. In current **Power BI Desktop for Windows**, open [PlantEnergy.pbip](PlantEnergy.pbip) and select **Home → Refresh** once. The import partition contains compressed public replay data; refresh needs no network, credentials, gateway or paths on the author's computer. A GitHub file preview is not an interactive Power BI viewer.
3. Leave both filters clear for the full test. Select a **Month** or **Day** to recalculate the comparison. For one day, the curve shows its 24 measured and predicted values. For multiple days, each point shows the average for that local hour. Clear selections with the slicer’s eraser. The adjacent bars compare absolute errors at each hour; they are not the absolute difference between the plotted means.
4. The peak-hour card compares full-day maxima across the represented dates, giving one vote per day. It does not measure a billing-demand peak.

**All-data checks after refresh:** 33.83 kWh model MAE versus 48.19 kWh baseline MAE; 29.79% less hourly error. The model selected the exact highest-use hour on 13 of 61 days (21.3%). It did not reduce energy use by 29.79%.

## What is included

- **PlantEnergy.Report:** an editable PBIR page, two native drop-down slicers, four measure cards, two charts and explanatory text.
- **PlantEnergy.SemanticModel:** a TMDL import table at one plant-local hour per row and ten explicit DAX measures. The input is a historical snapshot, not a live feed.
- [Acceptance queries](verify.dax) for Power BI Desktop DAX Query View.
- [PNG preview](preview.png): charted visual preview of the default selection, generated from the same rows and page layout. **It is not a screenshot exported by Power BI Desktop.**
- [Report builder](tools/build_report.py) (Python standard library). From repository root, run **python powerbi/tools/build_report.py** after rebuilding the original pipeline. Run **python powerbi/tools/render_preview.py** to update the static image (requires Pillow and DejaVu Sans or Windows fonts).

## Evidence and limits

PBIR and entry-point JSON files were checked against Microsoft’s public schemas. Hourly rows, chart inputs and rounded metrics were reconciled with the repository evaluation; the replay rounds forecasts to four decimals. Native model loading, Power Query refresh, DAX runtime and exact Desktop rendering must still be checked in Windows. No PBIX binary, hosted Power BI service link or Publish-to-web exposure is implied.

Forecasts were issued at plant-local midnight assuming prior readings had arrived. The interval measure describes pointwise coverage, not a guarantee for a whole future day. This is one historical site, not a customer deployment or live equipment control. Lower forecasting error is not measured savings.

**Credit.** *Steel Industry Energy Consumption*, Sathishkumar V E, Changsun Shin and Yongyun Cho (2021), [UCI dataset](https://doi.org/10.24432/C52G8C), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). CleverStreams aggregated quarter-hour readings to hours and added model predictions, benchmark predictions, empirical uncertainty bands and derived flags. See the [data card](../docs/data-card.md), [model card](../docs/model-card.md), [full evaluation](../outputs/evaluation.json) and [Microsoft’s Power BI Projects documentation](https://learn.microsoft.com/power-bi/developer/projects/projects-overview).
