"""Explicit offline extraction from downloaded original source files. No fabricated observations.
Usage: python integrations/freeze_data.py ghcn original.dly frozen.json
       python integrations/freeze_data.py opsd original.csv frozen.json
       python integrations/freeze_data.py nasa original.json frozen.json
"""
import argparse
import calendar
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

SOURCES={
 'ghcn':('station_observations','https://www.ncei.noaa.gov/pub/data/ghcn/daily/'),
 'opsd':('reported_aggregated_power_system_data','https://data.open-power-system-data.org/time_series/2020-10-06/'),
 'nasa':('reanalysis_meteorology_not_station_observations','https://power.larc.nasa.gov/docs/methodology/communities/')}

def extract(kind,path):
    rows=[]
    if kind=='ghcn':
        for line in path.read_text().splitlines():
            if line[11:15]!='2019' or line[17:21] not in ('TMAX','TMIN'): continue
            month=int(line[15:17])
            for day in range(1,calendar.monthrange(2019,month)[1]+1):
                block=line[21+(day-1)*8:21+day*8]; value=int(block[:5])
                # GHCN qflag blank is required; preserve measurement and source flags.
                if value==-9999 or block[6]!=' ': continue
                rows.append(dict(date=f'2019-{month:02}-{day:02}',station=line[:11],element=line[17:21],
                    value=value/10,units='degC',measurement_flag=block[5],quality_flag=block[6],source_flag=block[7]))
    elif kind=='opsd':
        with path.open(newline='') as f:
            for row in csv.DictReader(f):
                if row['utc_timestamp'].startswith('2019-') and row.get('DE_load_actual_entsoe_transparency'):
                    rows.append(dict(timestamp=row['utc_timestamp'],value=float(row['DE_load_actual_entsoe_transparency']),
                                     units='MW',series='DE_load_actual_entsoe_transparency'))
    else:
        doc=json.loads(path.read_text()); values=doc['properties']['parameter']['T2M']; fill=doc['header'].get('fill_value',-999)
        for date,value in values.items():
            if date.startswith('2019') and value!=fill:
                rows.append(dict(date=date,value=value,units=doc['parameters']['T2M']['units'],parameter='T2M'))
    if not rows: raise ValueError('no valid 2019 rows; refusing empty fixture')
    return rows

def main():
    p=argparse.ArgumentParser();p.add_argument('kind',choices=SOURCES);p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    rows=extract(a.kind,a.input)
    provenance=dict(kind=SOURCES[a.kind][0],source=SOURCES[a.kind][1],year=2019,
                    source_sha256=hashlib.sha256(a.input.read_bytes()).hexdigest(),
                    retrieved_or_frozen_utc=datetime.now(timezone.utc).isoformat(),
                    extraction_version='1',row_count=len(rows))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x') as f: json.dump(dict(provenance=provenance,rows=rows),f,indent=2)
    print(json.dumps({'rows':len(rows),'output':str(a.output)}))
if __name__=='__main__': main()
