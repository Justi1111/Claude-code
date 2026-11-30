"""Add Challonge bracket data (cached in RAW/challonge) to data/tournaments/<y>.json: final_rank/bracket seed per team,
bracket matches with round numbers, and challonge_round/identifier on wiki matches (joined on team pair + score). Run after build_wiki.py."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, re
from common import *
MAP={2019:['OWC_2019'],2020:['OWC_2020'],2021:['OWC_2021'],2022:['OWC_22'],2023:['OWC_2023'],2024:['OWC24'],2025:['OWC2025','OWC25_Groups'],2026:['OWC2026','OWC26_Groups']}
def ordinal(r): return {1:'1st',2:'2nd',3:'3rd'}.get(r,f'{r}th')
for y,urls in MAP.items():
    p=wd(f'tournaments/{y}.json'); T=json.load(open(p)); T['challonge']={}
    for u in urls:
        f=f'{RAW}/challonge/{u}.json'
        if not os.path.exists(f): continue
        d=json.load(open(f))['tournament']; pid={x['participant']['id']:x['participant'] for x in d['participants']}
        name=lambda i: pid[i]['name'] if i in pid else None
        ms=[]
        for m in d['matches']:
            m=m['match']; sc=re.findall(r'\d+',m.get('scores_csv') or '')
            ms.append({'id':m['id'],'identifier':m.get('identifier'),'round':m['round'],'team_a':name(m['player1_id']),'team_b':name(m['player2_id']),
                       'score_a':int(sc[0]) if len(sc)>1 else None,'score_b':int(sc[1]) if len(sc)>1 else None,'winner':name(m['winner_id']),'state':m['state']})
        groups_stage='roup' in u
        T['challonge'][u]={'url':f'https://challonge.com/{u}','type':d['tournament_type'],'state':d['state'],
            'participants':[{'name':x['participant']['name'],'seed':x['participant']['seed'],'final_rank':x['participant']['final_rank']} for x in d['participants']],'matches':ms}
        if not groups_stage:
            for x in d['participants']:
                x=x['participant']; t=T['teams'].get(x['name'])
                if t is None: continue
                t['bracket_seed']=x['seed']
                if x['final_rank']: t['final_rank']=x['final_rank']; t['placement']=ordinal(x['final_rank'])
        # join to wiki matches
        used=set()
        for wm in T['matches']:
            for i,cm in enumerate(ms):
                if i in used or cm['team_a'] is None: continue
                if {cm['team_a'],cm['team_b']}=={wm['team_a'],wm['team_b']} and cm['score_a'] is not None:
                    sa,sb=(cm['score_a'],cm['score_b']) if cm['team_a']==wm['team_a'] else (cm['score_b'],cm['score_a'])
                    if (sa,sb)==(wm['score_a'],wm['score_b']):
                        wm['challonge_round']=cm['round']; wm['challonge_id']=cm['identifier']; used.add(i); break
    json.dump(T,open(p,'w'),indent=1,ensure_ascii=False)
    print(y,{u:len(v['matches']) for u,v in T['challonge'].items()},'joined',sum(1 for m in T['matches'] if 'challonge_round' in m),'/',len([m for m in T['matches'] if not m['showmatch']]))
