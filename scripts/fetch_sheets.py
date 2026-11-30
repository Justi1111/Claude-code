"""Download every tab (CSV) of Google Sheets linked from the wiki. Usage: fetch_sheets.py year [max_sheets]. Cached in RAW/sheets/<id>/<gid>.csv"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import re, json
from common import *
def sheet_ids(y):
    h=open(f'{RAW}/wiki_{y}.html').read(); out=[]
    for m in re.finditer(r'href="(https://docs\.google\.com/spreadsheets/d/(e/)?([\w-]+)[^"]*)"[^>]*>(.*?)</a>',h,re.S):
        k=(m.group(3),bool(m.group(2)))
        if k not in [o[0] for o in out]: out.append((k,re.sub(r'<[^>]+>','',m.group(4)).strip()))
    return out
def tabs(sid,pub):
    base=f'https://docs.google.com/spreadsheets/d/{"e/" if pub else ""}{sid}'
    t=get(base+('/pubhtml' if pub else '/htmlview'),f'sheets/{sid}/_view.html')
    if not t: return []
    return re.findall(r'items.push\(\{name: "([^"]*)", pageUrl: "[^"]*", gid: "(\d+)"',t) or [('first','0')]
def fetch(y,maxn=99):
    res={}
    for (sid,pub),label in sheet_ids(y)[:maxn]:
        for name,gid in tabs(sid,pub):
            base=f'https://docs.google.com/spreadsheets/d/{"e/" if pub else ""}{sid}'
            url=base+(f'/pub?gid={gid}&single=true&output=csv' if pub else f'/export?format=csv&gid={gid}')
            t=get(url,f'sheets/{sid}/{gid}.csv')
            res.setdefault(sid,[]).append((label,name,gid,bool(t)))
    return res
if __name__=='__main__':
    y=sys.argv[1]; r=fetch(y,int(sys.argv[2]) if len(sys.argv)>2 else 99)
    for k,v in r.items(): print(y,k,[(a,b,d) for a,b,c,d in v][:8])
