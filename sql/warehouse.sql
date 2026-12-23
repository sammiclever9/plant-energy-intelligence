-- One row per interval start for this single site. Integer hundredths of kWh
-- make reconciliation exact. Row order in a source file is never an event key.
CREATE TABLE IF NOT EXISTS meter(
 start_local TEXT PRIMARY KEY,
 usage_centi_kwh INTEGER NOT NULL CHECK(usage_centi_kwh >= 0),
 source_label TEXT NOT NULL
) STRICT;
CREATE VIEW IF NOT EXISTS hourly AS
SELECT substr(start_local,1,13)||':00' AS hour_local,
       sum(usage_centi_kwh)/100.0 AS kwh, count(*) AS intervals
FROM meter GROUP BY substr(start_local,1,13);
