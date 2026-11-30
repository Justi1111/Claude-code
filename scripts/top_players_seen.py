"""Adds `top_players_seen` (distinct players of data/other/top_players.json that played >=1 non-warmup map) to every data/other/index.json entry.
Usage: python3 -I scripts/top_players_seen.py"""
import json, os
D=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'data','other')
top={int(k) for k in json.load(open(os.path.join(D,'top_players.json')))}
ip=os.path.join(D,'index.json'); idx=json.load(open(ip))
for e in idx:
    p=os.path.join(D,e['slug']+'.jsonl')
    if not os.path.exists(p): continue
    seen=set()
    for l in open(p):
        r=json.loads(l)
        for g in r['games']:
            if g.get('possible_warmup'): continue
            for row in g['scores']:
                if row[0] in top: seen.add(row[0])
    e['top_players_seen']=len(seen)
json.dump(idx,open(ip,'w'),indent=1,ensure_ascii=False)
for e in sorted(idx,key=lambda e:-e.get('top_players_seen',0)): print(e['slug'],e.get('top_players_seen'))
