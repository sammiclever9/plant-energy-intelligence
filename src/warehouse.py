"""Pin licensed source bytes, normalize interval ends, and verify a typed SQL mart."""
from __future__ import annotations
import csv, hashlib, io, json, re, sqlite3, urllib.request, zipfile
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT/'data/raw/uci-851.zip'
URL = 'https://archive.ics.uci.edu/static/public/851/steel+industry+energy+consumption.zip'
DOI = 'https://doi.org/10.24432/C52G8C'
ZIP_SHA = 'd82d28b33780ff1582507fcf08ae764ff648af459d58234370c551e62aadeaef'
CSV_SHA = '9b1cee6f9cb9cd9df2b95814ca90a9a2ff15b7f5f1fba0fae3c643e82072eacc'
FIELDS = ['date','Usage_kWh','Lagging_Current_Reactive.Power_kVarh','Leading_Current_Reactive_Power_kVarh','CO2(tCO2)','Lagging_Current_Power_Factor','Leading_Current_Power_Factor','NSM','WeekStatus','Day_of_week','Load_Type']
DAY_CODES = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
def sha(b): return hashlib.sha256(b).hexdigest()

def source(archive=ARCHIVE):
    """Fetch only if missing. Never accept a silently revised archive."""
    archive.parent.mkdir(parents=True,exist_ok=True)
    if not archive.exists():
        with urllib.request.urlopen(URL,timeout=60) as response: data=response.read()
        if sha(data)!=ZIP_SHA: raise ValueError('UCI ZIP checksum mismatch; review source version.')
        archive.write_bytes(data)
    data=archive.read_bytes()
    if sha(data)!=ZIP_SHA: raise ValueError('UCI ZIP checksum mismatch.')
    with zipfile.ZipFile(io.BytesIO(data)) as z: raw=z.read('Steel_industry_data.csv')
    if sha(raw)!=CSV_SHA: raise ValueError('UCI CSV checksum mismatch.')
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    if reader.fieldnames!=FIELDS: raise ValueError('Unexpected UCI schema')
    return list(reader)

def normalize(r):
    dt=datetime.strptime(r['date'],'%d/%m/%Y %H:%M')
    if dt.minute not in (0,15,30,45): raise ValueError('off-grid timestamp')
    if int(r['NSM']) != dt.hour*3600+dt.minute*60: raise ValueError('inconsistent source clock')
    if DAY_CODES[dt.weekday()]!=r['Day_of_week']: raise ValueError('inconsistent weekday')
    if ('Weekend' if dt.weekday()>4 else 'Weekday')!=r['WeekStatus']: raise ValueError('inconsistent weekend')
    if dt.hour==0 and dt.minute==0: dt+=timedelta(days=1)
    start=(dt-timedelta(minutes=15)).isoformat(sep=' ',timespec='minutes')
    e=Decimal(r['Usage_kWh'])
    if not e.is_finite() or e<0 or e*100!=int(e*100): raise ValueError('invalid measured kWh')
    return start,int(e*100),r['date']

def initialize(cx):
    cx.executescript((ROOT/'sql/warehouse.sql').read_text())
def ingest(cx, records):
    """Identical repeated readings are no-ops; conflicting readings fail atomically."""
    before=cx.total_changes
    with cx:
        for r in records:
            t,v,l=normalize(r)
            cur=cx.execute('INSERT INTO meter VALUES(?,?,?) ON CONFLICT(start_local) DO NOTHING',(t,v,l))
            if cur.rowcount==0 and cx.execute('SELECT usage_centi_kwh,source_label FROM meter WHERE start_local=?',(t,)).fetchone()!=(v,l):
                raise ValueError('Conflicting duplicate reading at '+t)
    return cx.total_changes-before

def build():
    rows=source(); nulls=sum(v is None or v.strip()=='' for r in rows for v in r.values())
    if len(rows)!=35040 or nulls: raise ValueError('row completeness check failed')
    # Validate the source-specific convention rather than assuming midnight from locale.
    dates={}
    for r in rows: dates.setdefault(r['date'].split()[0],[]).append(int(r['NSM']))
    if len(dates)!=365 or not all(ts==list(range(900,86400,900))+[0] for ts in dates.values()):
        raise ValueError('unexpected daily clock convention; revisit normalizer')
    unique=len({normalize(r)[0] for r in rows})
    if unique!=len(rows): raise ValueError('duplicate source event key')
    with sqlite3.connect(ROOT/'data/warehouse.sqlite') as cx:
        initialize(cx); ingest(cx,rows)
        if ingest(cx,rows)!=0: raise ValueError('second load was not a no-op')
        h=pd.read_sql_query('SELECT * FROM hourly ORDER BY hour_local',cx)
        raw_total,zeros=cx.execute('SELECT sum(usage_centi_kwh),sum(usage_centi_kwh=0) FROM meter').fetchone()
    h.index=pd.to_datetime(h.hour_local,format='%Y-%m-%d %H:%M')
    y=h.kwh.rename('kwh')
    if not h.index.equals(pd.date_range('2018-01-01',periods=8760,freq='h')) or not h.intervals.eq(4).all(): raise ValueError('hourly calendar invalid')
    if int(round(100*y.sum()))!=raw_total: raise ValueError('energy not conserved')
    return y,{'source_rows':len(rows),'source_columns':len(FIELDS),'missing_cells':nulls,'duplicate_event_keys':len(rows)-unique,
        'interval_minutes':15,'days':len(dates),'complete_hours':len(h),'zero_intervals':zeros,'total_kwh':raw_total/100,
        'rerun_inserted_rows':0,'csv_sha256':CSV_SHA,'archive_sha256':ZIP_SHA,'timezone':'plant-local civil time (South Korea), no UTC conversion'}
