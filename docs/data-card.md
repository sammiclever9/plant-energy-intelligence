# Data card and dictionary

**Population:** one steel plant (DAEWOO Steel, Gwangyang, South Korea), calendar year 2018. Not a random sample of factories or a current/live facility. The original UCI CSV contains 35,040 recorded 15-minute intervals and 11 columns. See the [UCI record](https://doi.org/10.24432/C52G8C) and its [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/). Credit: Sathishkumar V E, Changsun Shin, Yongyun Cho (2021). Original ZIP and unmodified CSV inside it:

| File | SHA-256 |
|---|---|
| uci-851.zip | d82d28b33780ff1582507fcf08ae764ff648af459d58234370c551e62aadeaef |
| Steel_industry_data.csv | 9b1cee6f9cb9cd9df2b95814ca90a9a2ff15b7f5f1fba0fae3c643e82072eacc |

### Timestamp decision
Every source-date block contains the sequence 00:15, 00:30 … 23:45, **00:00 of the same written date** (all 365 days). We interpret that final entry as the interval ending at 24:00 of its named day; this is an explicit modeling convention inferred from ordering, not confirmed by a facility operator. We subtract 15 minutes to label the interval start. Thus Jan 1 00:15 → Jan 1 00:00–00:15; Jan 1 00:00 → Jan 1 23:45–Jan 2 00:00. Validate against the meter configuration before operational use. All labels represent local civil time; no cross-zone conversion.

| Original field | Meaning / handling |
|---|---|
| date | Day-first source label (DD/MM/YYYY HH:MM); retained alongside normalized event time. |
| Usage_kWh | Energy in a single interval; nonnegative, represented exactly as integer hundredths for storage. Four quarter hours sum to hourly kWh. |
| NSM | Original seconds since midnight; cross-checks clock text. |
| Day_of_week, WeekStatus | Original weekday and weekday/weekend labels, checked against written source day. Forecast calendar features are derived independently. |
| Lagging_Current_Reactive.Power_kVarh, Leading_Current_Reactive_Power_kVarh | Recorded interval reactive energy, excluded; not known for tomorrow. |
| Lagging_Current_Power_Factor, Leading_Current_Power_Factor | Realized power-factor measurements; excluded. |
| CO2(tCO2) | Source emissions field; excluded. No emissions/savings attribution. |
| Load_Type | Source load-category label; excluded because availability at forecast issue time is not established. |

**Public outputs:** hourly rollups, day-ahead replay predictions, summaries and performance bands derived by CleverStreams. Raw readings and observed totals are not synthetic. **Synthetic** CSV in tests/fixtures exists solely to exercise duplicate, late, and midnight ingestion; it never enters the training or test data. An optional tariff slider is a scenario and is not part of this source. No employer or customer records are used.

**Quality on pinned source:** zero missing cells across all 11 columns, zero duplicate event keys, one zero-energy interval, no missing quarter hours, exactly four readings per hour, and identical raw/aggregated total of 959,636.71 kWh.
