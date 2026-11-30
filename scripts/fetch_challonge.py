"""One request per bracket (include_matches+participants), cached; never refetches. Budget-limited account: keep the list small."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import subprocess, time
from common import *
URLS=['OWC_2019','OWC_2020','OWC_2021','OWC_22','OWC_2023','OWC24','OWC2025','OWC25_Groups','OWC2026','OWC26_Groups']
for u in URLS:
    p=f'{RAW}/challonge/{u}.json'
    if os.path.exists(p) or os.path.exists(p+'.fail'): continue
    r=subprocess.run(['curl','-s','-w','\n%{http_code}',f'https://api.challonge.com/v1/tournaments/{u}.json?include_matches=1&include_participants=1'],capture_output=True)
    body,_,code=r.stdout.rpartition(b'\n')
    if code.strip()==b'200': open(p,'wb').write(body)
    else: open(p+'.fail','w').write(code.decode()+body[:200].decode('utf8','replace'))
    print(u,code,len(body)); time.sleep(2)
