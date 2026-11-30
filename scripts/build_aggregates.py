"""Build data/players.json, data/teams_summary.json and fill team placements in data/tournaments/<y>.json.
Reads data/{tournaments,rosters,matches}/<y>.* and cached profiles (RAW/profiles_json)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, glob, collections, re
from common import *
YEARS=[y for y in range(2018,2027) if os.path.exists(wd(f'tournaments/{y}.json'))]
CATS=['NM','HD','HR','DT','FM','TB']
def cat(slot): 
    return slot[:2] if slot and slot[:2] in CATS else None
def wl(): return {'w':0,'l':0}
def place(T):
    ms=[m for m in T['matches'] if m['match_id'] and not m['showmatch'] and m['winner']]
    last={}
    for m in sorted(ms,key=lambda m:m['match_id']):
        for t in (m['team_a'],m['team_b']): last[t]=m
    final=max(ms,key=lambda m:m['match_id']) if ms else None
    for n,t in T['teams'].items():
        lm=last.get(n)
        if t.get('final_rank'): t['last_stage']=lm['stage'] if lm else None; continue
        if lm is None: t['placement']='No bracket/group match played'; t['last_stage']=None
        else:
            t['last_stage']=lm['stage']
            t['placement']=f"Lost in {lm['stage']}" if lm['winner']!=n else f"Won last match ({lm['stage']})"
    # champion only if final stage complete (final stage's max match decides)
    if final and not any(t.get('final_rank') for t in T['teams'].values()) and T['year'] not in ('2026',) and final['stage']==T['stages'][-1]:
        T['teams'][final['winner']]['placement']='Champion'
        lo=final['team_b'] if final['winner']==final['team_a'] else final['team_a']
        T['teams'][lo]['placement']='Runner-up'
    elif T['year']=='2026': 
        for t in T['teams'].values():
            if t['placement'] and t['placement'].startswith('Won last'): t['placement']='Still in tournament (finals Dec 5-6 2026)' 
    return T
def official(T):
    f=wd('placement_history.json')
    if not os.path.exists(f): return
    H=json.load(open(f))['teams']
    for n,t in T['teams'].items():
        v=H.get(t['code'],{}).get('placements',{}).get(T['year'])
        if v: t['official_placement']=v
        if v and not t.get('final_rank') and v not in('DNP',): t['placement']=v
def main():
    players={}; teams={}; usernames={}
    for y in YEARS:
        T=json.load(open(wd(f'tournaments/{y}.json'))); T=place(T); official(T); json.dump(T,open(wd(f'tournaments/{y}.json'),'w'),indent=1,ensure_ascii=False)
        R=json.load(open(wd(f'rosters/{y}.json')))['teams']; code={n:r['code'] for n,r in R.items()}
        for n,r in R.items():
            tc=teams.setdefault(r['code'],{'country':n,'code':r['code'],'years':[],'placements':{},'seed':{},'matches':wl(),'maps':wl(),'by_year':{},'by_category':{},'h2h':{}})
            tc['years'].append(y); tc['placements'][y]=T['teams'][n]['placement']; tc['seed'][y]=T['teams'][n]['seed']
            for p in r['players']:
                pl=players.setdefault(p['user_id'],{'user_id':p['user_id'],'username':p['username'],'country':r['code'],'years':{},'profile':None,'stats':None})
                pl['username']=p['username']; pl['years'][y]={'team':n,'captain':p['captain']}
        # wiki match + map records
        for m in T['matches']:
            if m['showmatch'] or m['winner'] is None or m['score_a'] is None: continue
            a,b=m['code_a'],m['code_b']
            for x,y_,sx,sy in ((a,b,m['score_a'],m['score_b']),(b,a,m['score_b'],m['score_a'])):
                if x not in teams: continue
                t=teams[x]; t['matches']['w' if sx>sy else 'l']+=1; t['maps']['w']+=sx; t['maps']['l']+=sy
                by=t['by_year'].setdefault(y,{'matches':wl(),'maps':wl()}); by['matches']['w' if sx>sy else 'l']+=1; by['maps']['w']+=sx; by['maps']['l']+=sy
                h=t['h2h'].setdefault(y_,{'matches':wl(),'maps':wl()}); h['matches']['w' if sx>sy else 'l']+=1; h['maps']['w']+=sx; h['maps']['l']+=sy
        # lobby based: per category + player stats
        p_=wd(f'matches/{y}.jsonl')
        if not os.path.exists(p_): continue
        for line in open(p_):
            r=json.loads(line)
            for g in r['games']:
                pass
            if r.get('qualifier') or r.get('showmatch'): continue
            ca=code.get(r['team_a']); cb=code.get(r['team_b']); col={r['colour_a']:ca,('blue' if r['colour_a']=='red' else 'red'):cb}
            for g in r['games']:
                if g['possible_warmup'] or g['winner'] is None: continue
                c=cat(g['slot'])
                for colr in ('red','blue'):
                    tc=teams.get(col[colr])
                    if tc is None or c is None: continue
                    d=tc['by_category'].setdefault(y,{}).setdefault(c,{'played':0,'won':0})
                    d['played']+=1; d['won']+=g['winner']==colr
                for u,t,s,acc,combo,mods,pas in g['scores']:
                    colr={'r':'red','b':'blue'}.get(t)
                    if colr is None: continue
                    pl=players.setdefault(u,{'user_id':u,'username':None,'country':col[colr],'years':{},'profile':None,'stats':None,'in_roster':False})
                    st=pl.setdefault('_acc',{})
                    for k in ('ALL',c):
                        if k is None: continue
                        d=st.setdefault(k,{'maps':0,'score_sum':0,'wins':0,'acc_sum':0.0})
                        d['maps']+=1; d['score_sum']+=s or 0; d['wins']+=g['winner']==colr; d['acc_sum']+=acc or 0
    # usernames/countries for non-roster players from lobbies
    for f in glob.glob(f'{RAW}/lobbies/*.json'):
        try: d=json.load(open(f))
        except: continue
        for u in d['users']:
            if u['id'] in players:
                if not players[u['id']]['username']: players[u['id']]['username']=u['username']
                players[u['id']].setdefault('lobby_country',u.get('country_code'))
    # profiles
    for uid,pl in players.items():
        pp=f'{RAW}/profiles_json/{uid}.json'
        if os.path.exists(pp):
            pr=json.load(open(pp)); pl['profile']={k:pr[k] for k in('global_rank','country_rank','pp','peak_rank','country_code','fetched_at')}
            if pr.get('username'): pl['current_username']=pr['username']
        acc=pl.pop('_acc',None)
        if acc:
            def f(d): return {'maps':d['maps'],'wins':d['wins'],'win_rate':round(d['wins']/d['maps'],3),'avg_score':round(d['score_sum']/d['maps']),'avg_acc':round(d['acc_sum']/d['maps'],4)}
            pl['stats']={'overall':f(acc['ALL']),'by_slot_type':{c:f(acc[c]) for c in CATS if c in acc}}
        pl.setdefault('in_roster',bool(pl['years']))
    for t in teams.values():
        for k in ('matches','maps'): 
            n=t[k]['w']+t[k]['l']; t[k]['win_rate']=round(t[k]['w']/n,3) if n else None
        for c in t['by_category'].values():
            for d in c.values(): d['win_rate']=round(d['won']/d['played'],3)
    json.dump(dict(sorted(players.items())),open(wd('players.json'),'w'),ensure_ascii=False,separators=(',',':'))
    json.dump(dict(sorted(teams.items())),open(wd('teams_summary.json'),'w'),ensure_ascii=False,indent=1)
    print('players',len(players),'with profile',sum(1 for p in players.values() if p['profile']),'teams',len(teams))
main()
