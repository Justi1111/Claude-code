"""Download all lobbies (with pagination) for match ids found in data/tournaments/<year>.json. Usage: fetch_lobbies.py [years...]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sys, json, os
from common import *
def fetch_lobby(mid):
    key=f'lobbies/{mid}.json'; p=os.path.join(RAW,key)
    if os.path.exists(p): return json.load(open(p))
    os.makedirs(os.path.dirname(p),exist_ok=True)
    if os.path.exists(p+'.fail'): return None
    t=get(f'https://osu.ppy.sh/community/matches/{mid}',f'lobbies_pages/{mid}_0.json',True)
    if t is None:
        open(p+'.fail','w').write('x'); return None
    d=json.loads(t); events={e['id']:e for e in d['events']}; users={u['id']:u for u in d['users']}
    first=d['first_event_id']; n=0
    while first not in events and n<60:
        n+=1; before=min(events)
        t=get(f'https://osu.ppy.sh/community/matches/{mid}?before={before}&limit=100',f'lobbies_pages/{mid}_{n}.json',True)
        if t is None: break
        d2=json.loads(t)
        if not d2['events']: break
        for e in d2['events']: events[e['id']]=e
        for u in d2['users']: users.setdefault(u['id'],u)
        if min(events)>=before: break
    d['events']=[events[k] for k in sorted(events)]; d['users']=list(users.values()); d['complete']=first in events
    json.dump(d,open(p,'w')); return d
QUAL=False
if __name__=='__main__':
    QUAL='--qual' in sys.argv; sys.argv=[a for a in sys.argv if a!='--qual']
    years=sys.argv[1:] or [str(y) for y in range(2026,2017,-1)]
    for y in years:
        T=json.load(open(wd(f'tournaments/{y}.json')))
        ids=sorted({m['match_id'] for m in T['matches'] if m.get('match_id')}|({q['match_id'] for q in T.get('qualifier_lobbies',[]) if q.get('match_id')} if QUAL else set()))
        print(y,len(ids),flush=True); bad=0
        for i in ids:
            if fetch_lobby(i) is None: bad+=1
        print(y,'failed',bad,flush=True)
