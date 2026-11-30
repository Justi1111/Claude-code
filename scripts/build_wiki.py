"""Parse cached OWC wiki pages (https://osu.ppy.sh/wiki/en/Tournaments/OWC/<year>) into
data/tournaments/<y>.json, data/rosters/<y>.json, data/mappools/<y>.json (without star ratings; added by build_matches.py).
Usage: build_wiki.py [years...]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sys, re, json, html, datetime
from common import *
from wikiparse import parse
MONTHS={m:i for i,m in enumerate(['January','February','March','April','May','June','July','August','September','October','November','December'],1)}
SLOT={'nomod':'NM','no mod':'NM','hidden':'HD','hard rock':'HR','double time':'DT','freemod':'FM','free mod':'FM','tiebreaker':'TB','tie breaker':'TB'}
def mid_of(links):
    return [int(m.group(1)) for h,_ in links for m in [re.search(r'community/matches/(\d+)',h)] if m]
def uid_of(links):
    return [(int(m.group(1)),t.strip()) for h,t in links for m in [re.search(r'/users/(\d+)',h)] if m]
def toint(s):
    s=re.sub(r'[^\d-]','',s); return int(s) if s not in('','-') else None
def fnum(s):
    try: return float(s.replace(',','').replace('%','').strip())
    except: return None
def parse_date(t):
    m=re.search(r'(\d{1,2}) (\w+),? (\d{4})',t) 
    if m and m.group(2) in MONTHS: return f'{int(m.group(3)):04d}-{MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}'
    return None
def parse_mappools(path):
    h=open(path,encoding='utf-8').read()
    a=h.find('id="mappools"'); b=h.find('<h2',a+10); sec=h[a:b]
    parts=re.split(r'<h3[^>]*>',sec); res={}
    for p in parts[1:]:
        stage=html.unescape(re.sub(r'<[^>]+>','',p.split('</h3>')[0])).strip()
        maps={}; cur=None; idx=0
        for m in re.finditer(r'<li class="osu-md__list-item"><div>([A-Za-z ]+?)\s*<ol|href="https://osu.ppy.sh/beatmapsets/(\d+)(?:#\w+/(\d+))?">(.*?)</a>',p,re.S):
            if m.group(1): cur=SLOT.get(m.group(1).strip().lower(),m.group(1).strip()); idx=0; continue
            if cur is None: continue
            idx+=1; txt=html.unescape(m.group(4)).strip()
            mm=re.match(r'(.*?) - (.*) \[([^\]]*)\]$',txt,re.S)
            artist,title,ver=(mm.groups() if mm else ('',txt,''))
            mp_=re.match(r'^(.*?) \(([^()]*(?:\([^()]*\))?[^()]*)\)$',title); mapper=None
            if mp_: title,mapper=mp_.groups()
            n=sum(1 for k in maps if re.fullmatch(cur+r'\d*',k))
            maps[None]=None; maps.pop(None)
            maps[f'{cur}{idx}']={'beatmapset_id':int(m.group(2)),'beatmap_id':int(m.group(3)) if m.group(3) else None,'artist':artist,'title':title,'mapper':mapper,'version':ver}
        # single-map brackets (TB) -> plain 'TB'
        for k in [k for k in maps if k.startswith('TB')]:
            if k=='TB1' and 'TB2' not in maps: maps['TB']=maps.pop('TB1')
        res[stage]=maps
    return res
def build(y):
    path=f'{RAW}/wiki_{y}.html'
    if not os.path.exists(path):
        t=get(f'https://osu.ppy.sh/wiki/en/Tournaments/OWC/{y}',f'wiki_{y}.html')
        if t is None: print(y,'wiki missing'); return
    it=parse(path); sec=''; h3=''; lastdate=None; lastgroup=None
    T={'year':y,'source':f'https://osu.ppy.sh/wiki/en/Tournaments/OWC/{y}','schedule':[], 'stages':[], 'teams':{}, 'matches':[], 'qualifier_lobbies':[], 'groups':{}, 'upcoming':[]}
    ros={}; seeds={}
    for x in it:
        if x[0]=='h':
            if x[1]==2: sec=x[2]; h3=''; lastdate=None
            elif x[1]==3: h3=x[3]; lastdate=None
            continue
        if x[0]=='p':
            tx=x[1]['text']
            d=parse_date(tx) if re.match(r'^\w+day,',tx) else None
            if d: lastdate=d
            m=re.match(r'Group (\w+):',tx)
            if m: lastgroup=m.group(1)
            continue
        rows=x[1]; hdr=[c['text'] for c in rows[0]]
        if sec=='tournament-schedule':
            T['schedule']=[{'event':r[0]['text'],'when':r[1]['text']} for r in rows[1:] if len(r)>1]
        elif sec=='participants':
            for r in rows[1:]:
                if len(r)<3: continue
                name=r[1]['text']; code=(r[0].get('fcodes') or [''])[0]
                us=uid_of(r[2]['links']); cap=None; pl=[]
                # captain = first member (bold)
                for i,(u,n) in enumerate(us): pl.append({'user_id':u,'username':n,'captain':i==0})
                ros[name]={'country':name,'code':code,'captain':us[0][0] if us else None,'players':pl}
        elif any(h.startswith('Team') for h in hdr) and 'Match link' in hdr and sec=='match-results':
            ta=[i for i,h in enumerate(hdr) if h in('Team A','Team 1')][0]; li=hdr.index('Match link')
            idc=0 if hdr[0] in('ID',) else None
            for r in rows[1:]:
                if len(r)<=li: continue
                ids=mid_of(r[li]['links']); sa,sb=toint(r[ta+1]['text']),toint(r[ta+2]['text'])
                mid=r[idc]['text'] if idc is not None else None
                a,b=r[ta],r[ta+3]
                if sa is not None and sb is not None:
                    w='a' if sa>sb else 'b' if sb>sa else None
                else: w=None
                sm=(mid=='SM') or b['text'].lower()=='showmatch'
                T['matches'].append({'match_id':ids[0] if ids else None,'extra_lobby_ids':ids[1:],'bracket_id':mid,'stage':h3,
                  'team_a':a['text'],'team_b':b['text'],'code_a':(a.get('fcodes') or [''])[0],'code_b':(b.get('fcodes') or [''])[0],
                  'score_a':sa,'score_b':sb,'winner':(a['text'] if w=='a' else b['text'] if w=='b' else None),
                  'date':lastdate,'showmatch':sm,'lobby_url':f'https://osu.ppy.sh/community/matches/{ids[0]}' if ids else None})
        elif 'Match time' in hdr:
            for r in rows[1:]:
                T['upcoming'].append({'bracket_id':r[0]['text'],'stage':re.sub(r'^Match schedule:\s*','',[i for i in [''] ][0] or ''),'team_a':r[1]['text'],'team_b':r[2]['text'],'time':r[3]['text'],'date_section':h3})
        elif hdr and hdr[0].startswith('Seed') and 'Country' in hdr:
            for r in rows[1:]:
                nm=r[1]['text']; seeds[nm]=toint(r[0]['text'])
                q={'team':nm,'seed':toint(r[0]['text']),'metrics':{re.sub(r'\d+$','',hdr[i]).strip():fnum(r[i]['text']) for i in range(2,len(r)) if hdr[i]!='Lobby link'}}
                ids=mid_of(r[-1]['links']) if hdr[-1]=='Lobby link' else []
                if ids: q['match_id']=ids[0]
                T['qualifier_lobbies'].append(q)
        elif hdr[:2]==['#','Team'] and 'Wins' in hdr:
            T['groups'][lastgroup or '?']=[{'team':r[1]['text'],'rank':toint(r[0]['text']),'wins':toint(r[2]['text']),'losses':toint(r[3]['text']),'pf':toint(r[4]['text']),'pa':toint(r[5]['text']),'seed':toint(r[7]['text'])} for r in rows[1:]]
    for m in T['matches']:
        if m['team_a'] not in ros or m['team_b'] not in ros: m['showmatch']=True
    # upcoming stage fix
    for u in T['upcoming']: u['stage']='Finals' if y=='2026' else ''
    # stage list (page order = latest first)
    for m in T['matches']:
        if m['stage'] not in T['stages']: T['stages'].append(m['stage'])
    T['stages']=list(reversed(T['stages']))
    # teams
    for n,r in ros.items():
        T['teams'][n]={'code':r['code'],'seed':seeds.get(n),'placement':None}
    # win score per stage
    ws={}
    for m in T['matches']:
        if not m['showmatch'] and m['score_a'] is not None: ws[m['stage']]=max(ws.get(m['stage'],0),m['score_a'],m['score_b'])
    T['stage_first_to']=ws
    json.dump(T,open(wd(f'tournaments/{y}.json'),'w'),indent=1,ensure_ascii=False)
    json.dump({'year':y,'teams':ros},open(wd(f'rosters/{y}.json'),'w'),indent=1,ensure_ascii=False)
    mp=parse_mappools(path)
    json.dump({'year':y,'stages':mp},open(wd(f'mappools/{y}.json'),'w'),indent=1,ensure_ascii=False)
    print(y,'teams',len(ros),'matches',len(T['matches']),'quals',len(T['qualifier_lobbies']),'groups',len(T['groups']),'pools',{k:len(v) for k,v in mp.items()})
if __name__=='__main__':
    for y in sys.argv[1:] or [str(i) for i in range(2026,2017,-1)]: build(y)
