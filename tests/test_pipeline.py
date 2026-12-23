"""Tests combine explicit synthetic fixtures and original licensed data; never blend them."""
import csv, io, json, sqlite3, unittest
from pathlib import Path
import numpy as np
import pandas as pd
from src.warehouse import ROOT, initialize, ingest, normalize, source
from src.forecast import design, score
class WarehouseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT/'tests/fixtures/synthetic_meter.csv').open() as f: cls.fixture=list(csv.DictReader(f))
    def test_idempotence_late_arrival_and_order(self):
        with sqlite3.connect(':memory:') as cx:
            initialize(cx);self.assertEqual(ingest(cx,self.fixture),3);self.assertEqual(ingest(cx,self.fixture[::-1]),0)
            self.assertEqual(cx.execute('select sum(usage_centi_kwh) from meter').fetchone()[0],1870)
            self.assertEqual(cx.execute('select count(*) from meter').fetchone()[0],3)
    def test_conflict_rolls_back_whole_batch(self):
        with sqlite3.connect(':memory:') as cx:
            initialize(cx);ingest(cx,[self.fixture[0]])
            bad=dict(self.fixture[0],Usage_kWh='70.00')
            with self.assertRaisesRegex(ValueError,'Conflicting duplicate'): ingest(cx,[self.fixture[1],bad])
            self.assertEqual(cx.execute('select count(*) from meter').fetchone()[0],1)
    def test_midnight_maps_to_last_quarter_of_source_day(self):
        self.assertEqual(normalize(self.fixture[-1])[0],'2018-01-02 23:45')
        self.assertEqual(normalize(self.fixture[1])[0],'2018-01-02 00:00')
    def test_invalid_measurement_and_off_grid(self):
        for bad in [dict(self.fixture[0],Usage_kWh='-1'), dict(self.fixture[0],NSM='9'),dict(self.fixture[0],Usage_kWh='NaN'), dict(self.fixture[0],date='02/01/2018 00:33')]:
            with self.assertRaises(ValueError):normalize(bad)
    def test_raw_snapshot(self):
        rows=source();self.assertEqual(len(rows),35040);self.assertEqual(len(set(normalize(r)[0] for r in rows)),35040)
class ForecastTests(unittest.TestCase):
    def test_same_day_and_future_never_affect_features(self):
        i=pd.date_range('2018-05-01',periods=60*24,freq='h')
        y=pd.Series(np.arange(len(i))*.13,index=i)
        day='2018-06-15';perturbed=y.copy();perturbed.loc[day:]+=7777
        pd.testing.assert_frame_equal(design(y).loc[day],design(perturbed).loc[day])
        self.assertEqual(design(y).loc[day].lag_1d.iloc[-1],y.loc['2018-06-14 23:00'])
    def test_feature_warmup_and_weekly_baseline(self):
        i=pd.date_range('2018-01-01',periods=40*24,freq='h');y=pd.Series(np.arange(len(i)),index=i)
        x=design(y).dropna();self.assertEqual(x.index.min(),pd.Timestamp('2018-01-29'))
        self.assertEqual(x.lag_7d.iloc[0],21*24)
    def test_delivered_artifact_scores_and_bands(self):
        r=json.loads((ROOT/'outputs/studio.json').read_text());days=r['days']
        self.assertEqual([d['date'] for d in days],pd.date_range('2018-11-01','2018-12-31').strftime('%Y-%m-%d').tolist())
        for d in days:
            a,p,b,lo,hi=[np.asarray(d[k]) for k in ('actual','forecast','baseline','lower','upper')]
            for arr in (a,p,b,lo,hi):self.assertEqual(arr.shape,(24,));self.assertTrue(np.isfinite(arr).all())
            self.assertTrue((lo<=p).all() and (hi>=p).all());self.assertGreaterEqual(lo.min(),0)
            self.assertAlmostEqual(a.sum(),d['actual_total'],places=2)
            self.assertAlmostEqual(p.sum(),d['forecast_total'],places=2)
        a=np.concatenate([d['actual'] for d in days])
        for arr,key in [('forecast','model'),('baseline','baseline')]:
            p=np.concatenate([d[arr] for d in days]);s=score(a,p)
            for m in ('mae','rmse','bias'): self.assertAlmostEqual(s[m],r['metrics'][key][m],places=3)
        q=r['quality'];self.assertEqual(q['source_rows'],4*q['complete_hours']);self.assertEqual(q['rerun_inserted_rows'],0)
if __name__=='__main__':unittest.main()
