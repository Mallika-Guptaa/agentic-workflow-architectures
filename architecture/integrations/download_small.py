"""Fetch small real-data subsets explicitly. Not called by workflow or agent.
Preserves source selection and streamed-prefix hash (NOT a full-source checksum).
"""
import csv
import hashlib
import io
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]/'fixtures'/'downloaded'

def fetch():
    ROOT.mkdir(parents=True,exist_ok=True)
    sources={
      'ghcn': 'https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/USW00094728.dly',
      'nasa': 'https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M&community=AG&longitude=-73.97&latitude=40.78&start=20190101&end=20190107&format=JSON',
      'opsd': 'https://data.open-power-system-data.org/time_series/2020-10-06/time_series_60min_singleindex.csv'}
    for kind,url in sources.items():
        target=ROOT/(kind+({'ghcn':'.dly','nasa':'.json','opsd':'.csv'}[kind]))
        if target.exists(): print(kind+': already frozen'); continue
        h=hashlib.sha256(); consumed=0; selected=[]; complete=True
        with urllib.request.urlopen(url,timeout=45) as response:
            if kind=='nasa':
                raw=response.read(2_000_001)
                if len(raw)>2_000_000: raise ValueError('response too large')
                h.update(raw); consumed=len(raw); output=raw
            else:
                header=None
                for raw in response:
                    consumed+=len(raw); h.update(raw)
                    if consumed>250_000_000: raise ValueError('download byte budget')
                    line=raw.decode()
                    if kind=='ghcn':
                        if line[11:15]=='2019': selected.append(line)
                    elif header is None: header=line
                    elif line.startswith('2019-'):
                        selected.append(line)
                        if len(selected)==24: complete=False; break
                if not selected: raise ValueError('no 2019 rows')
                output=(''.join(([header] if header else [])+selected)).encode()
        target.write_bytes(output)
        provenance=dict(source_url=url,retrieved_utc=datetime.now(timezone.utc).isoformat(),
            consumed_bytes=consumed,consumed_stream_sha256=h.hexdigest(),complete_source_consumed=complete,
            saved_subset_sha256=hashlib.sha256(output).hexdigest(),selection={'ghcn':'station USW00094728, year 2019, all elements','nasa':'T2M, 2019-01-01 through 2019-01-07, point 40.78/-73.97','opsd':'first 24 UTC rows in 2019, all columns'}[kind])
        target.with_suffix(target.suffix+'.provenance.json').write_text(json.dumps(provenance,indent=2))
        print(kind+': subset saved')
if __name__=='__main__': fetch()
