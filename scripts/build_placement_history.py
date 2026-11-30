"""Parse the 'history' (placement history) tab of the OWC 2023 information spreadsheet -> data/placement_history.json (official placement strings per country per OWC edition)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import csv, json
from common import *
rows=list(csv.reader(open(f'{RAW}/sheets/1kzHae-PAHE7_PLy5L3Nhu97lslRLJoc5T6u-GEW1x6E/2094715542.csv',encoding='utf-8')))
hi=next(i for i,r in enumerate(rows) if any(c.startswith('OWC 2023') for c in r))
hdr=rows[hi]; cols={c.strip():i for i,c in enumerate(hdr) if c.strip().startswith('OWC')}
out={}
for r in rows[hi+1:]:
    if len(r)<7 or not r[5].strip() or not r[4].strip(): continue
    out[r[4].strip()]={'team':r[5].strip(),'placements':{k.replace('OWC ',''):r[i].strip() for k,i in cols.items() if i<len(r) and r[i].strip()}}
json.dump({'source':'OWC 2023 information spreadsheet, tab history (Google Sheets); editions 2013-2023 (2013-2016 earlier name formats); DNP = did not participate','teams':out},open(wd('placement_history.json'),'w'),indent=0,ensure_ascii=False)
print(len(out),list(out.items())[:2])
