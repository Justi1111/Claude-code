"""Fetch public profile data (rank, pp, country, username) for roster players. Caches a compact JSON per user.
Usage: fetch_profiles.py [years...] (newest first). Output cache: RAW/profiles_json/<id>.json"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, re, html, time
from common import *
def fetch(uid):
    p=f'{RAW}/profiles_json/{uid}.json'; os.makedirs(os.path.dirname(p),exist_ok=True)
    if os.path.exists(p): return json.load(open(p))
    t=get(f'https://osu.ppy.sh/users/{uid}/osu',f'profiles_tmp/{uid}.html')
    if t is None: return None
    m=re.search(r'data-initial-data="([^"]*)"',t)
    try:
        u=json.loads(html.unescape(m.group(1)))['user']; s=u.get('statistics') or {}
        r={'user_id':uid,'username':u.get('username'),'country_code':u.get('country_code'),'global_rank':s.get('global_rank'),'country_rank':s.get('country_rank'),
           'pp':s.get('pp'),'peak_rank':(u.get('rank_highest') or {}).get('rank'),'is_restricted':bool(u.get('is_restricted')),'fetched_at':time.strftime('%Y-%m-%d')}
    except Exception as e:
        return None
    json.dump(r,open(p,'w')); os.remove(f'{RAW}/profiles_tmp/{uid}.html'); return r
if __name__=='__main__':
    years=sys.argv[1:] or [str(y) for y in range(2026,2017,-1)]
    seen=set()
    for y in years:
        R=json.load(open(wd(f'rosters/{y}.json')))['teams']
        ids=[p['user_id'] for t in R.values() for p in t['players']]
        n=0
        for i in ids:
            if i in seen: continue
            seen.add(i); fetch(i); n+=1
        print(y,'players',n,flush=True)
