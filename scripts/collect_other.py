"""Collect lobbies of OTHER osu!standard tournaments (not OWC) into data/other/.
Usage: collect_other.py [slug ...]   (default: every tournament in scripts/other_config.py)
Sources: osu! wiki tournament pages (match tables with `community/matches/<id>` links, participants, mappools),
plus extra lobby lists given in the config (forum threads / sheets parsed by hand-written helpers).
Raw downloads are cached in $OWC_RAW (default: <scratchpad>/raw/other).  Reuses fetch_lobby() and process_lobby()
from the OWC collectors.  Output record format = data/matches/<y>.jsonl plus `tournament`, `lan`, `mode`.
"""
import os, sys
_RAW_OTHER='/tmp/claude-0/-home-user-Claude-code/b828cefb-9740-51cf-9b46-8643aa3bccaa/scratchpad/raw/other'
os.environ.setdefault('OWC_RAW',_RAW_OTHER)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import re, json, html, collections
import common
from common import get, wd, RAW
from wikiparse import parse
from build_wiki import parse_mappools
from build_matches import process_lobby, modstr
from fetch_lobbies import fetch_lobby

MID=re.compile(r'community/matches/(\d+)')
MPL=re.compile(r'(?:community/matches|/mp)/(\d+)')
def norm(s): return re.sub(r'[\s_]','',(s or '').casefold())
def nstage(s):
    s=(s or '').strip()
    s=re.sub(r'(?<=[A-Za-z])\d+$','',s)   # footnote digits glued to the name (Finals1)
    return re.sub(r'[^a-z0-9]','',s.lower())

def wiki_path(page):
    key='wiki/'+page.replace('/','_')+'.html'
    t=get('https://osu.ppy.sh/wiki/en/Tournaments/'+page,key)
    return None if t is None else os.path.join(RAW,key)

def parse_wiki(path):
    """-> matches[{mid, stage, cells[], team_a, team_b, score_a, score_b}], participants{team:[uid]}, teamnames"""
    it=parse(path); h3=''; sec=''; matches=[]; parts={}; seen=set()
    for x in it:
        if x[0]=='h':
            if x[1]==2: sec=x[2]; h3=''
            if x[1]>=3 or x[1]==2: h3=x[3] if x[1]>=3 else ''
            continue
        if x[0]=='p':
            for l in x[1]['links']:
                m=MID.search(l[0])
                if m and int(m.group(1)) not in seen and sec!='mappools':
                    seen.add(int(m.group(1))); matches.append({'mid':int(m.group(1)),'stage':h3 or sec,'cells':[x[1]['text'][:60]]})
            continue
        rows=x[1]
        if sec=='participants':
            hdr=[c['text'] for c in rows[0]]
            for r in rows[1:]:
                us=[(int(m.group(1)),t.strip()) for c in r for h,t in c['links'] for m in [re.search(r'/users/(\d+)',h)] if m]
                if not us: continue
                names=[c['text'] for c in r if c['text'] and not c['links'] and not re.fullmatch(r'[#\d.,%\- ]+',c['text'])]
                if 'Player' in hdr or (len(us)==1 and not names): nm=us[0][1]
                else: nm=names[0] if names else us[0][1]
                parts[nm]=[u for u,_ in us]; parts.setdefault('_names',{}).update({u:n for u,n in us})
            continue
        for r in rows:
            for ci,c in enumerate(r):
                for l in c['links']:
                    m=MID.search(l[0])
                    if not m or int(m.group(1)) in seen: continue
                    seen.add(int(m.group(1)))
                    cells=[cc['text'] for cc in r]
                    rec={'mid':int(m.group(1)),'stage':re.sub(r'(?<=[A-Za-z])\d+$','',h3 or sec),'cells':cells}
                    # Team1 | s1 | s2 | Team2 | link   (optionally with leading ID col)
                    for i in range(len(cells)-3):
                        if re.fullmatch(r'-?\d+',cells[i+1] or 'x') and re.fullmatch(r'-?\d+',cells[i+2] or 'x') and cells[i] and cells[i+3]:
                            rec.update({'team_a':cells[i],'score_a':int(cells[i+1]),'score_b':int(cells[i+2]),'team_b':cells[i+3]}); break
                    matches.append(rec)
    return matches, parts

def stage_pool(pools, stage, alias=None):
    """find the pool dict for a match stage name"""
    if alias and stage in alias: stage=alias[stage]
    ns=nstage(stage)
    by={nstage(k):k for k in pools}
    if ns in by: return by[ns], pools[by[ns]]
    base=nstage(re.sub(r'\(.*?\)','',stage))
    if base in by: return by[base], pools[by[base]]
    # 'Finals (week 1)' etc. vs 'Finals1'
    for k in pools:
        if nstage(re.sub(r'\(.*?\)','',k))==base: return k,pools[k]
    return None,None

def infer_slot(g):
    ms=[s[5] for s in g['scores']]
    base=lambda m: re.sub(r'(NF|SD|PF|V2|TD|SO)','',m)
    sets={base(m) for m in ms}
    if len(sets)>1: return 'FM'
    m=sets.pop() if sets else ''
    if 'DT' in m or 'NC' in m: return 'DT'
    if 'HR' in m: return 'HR'
    if 'HD' in m: return 'HD'
    if m=='': return 'NM'
    return 'FM'


# ---------------- Google Sheets sources ----------------
import subprocess, csv as _csv, io
SLOTRE=re.compile(r'^(NM|HD|HR|DT|FM|TB|EZ|FL|CM|SV|RC|LN|HB|FMDT|FMHR|FMHD|TB\d?)\s*-?\d{0,2}$',re.I)
HEADRE=re.compile(r'(round|final|semi|quarter|grand|qualif|group|swiss|bracket|week|stage|playoff|loser|winner|lan\b)',re.I)
def sheet_get(sid,key,url):
    return get(url,f'sheets/{sid}_{key}')
def sheet_tabs(sid):
    t=sheet_get(sid,'htmlview',f'https://docs.google.com/spreadsheets/d/{sid}/htmlview')
    if not t: return []
    return re.findall(r'items\.push\(\{name: "([^"]*)".*?gid: "(-?\d+)"',t)
def sheet_csv(sid,gid):
    t=sheet_get(sid,gid+'.csv',f'https://docs.google.com/spreadsheets/d/{sid}/export?format=csv&gid={gid}')
    return list(_csv.reader(io.StringIO(t))) if t else []
def sheet_extract(sid, tabs=None, stage_from_tab=False):
    """-> (matches, pools). matches: any row with an mp id; stage = last heading row in the tab (or tab name)."""
    matches=[]; pools={}; seen=set()
    for name,gid in sheet_tabs(sid):
        if tabs and name not in tabs: continue
        rows=sheet_csv(sid,gid)
        stage=name; ispool=bool(re.search(r'pool|map',name,re.I)) and not re.search(r'schedul|result|bracket',name,re.I)
        for r in rows:
            cells=[c.strip() for c in r]
            ne=[c for c in cells if c]
            if not ne: continue
            if len(ne)<=4 and HEADRE.search(ne[0]) and len(ne[0])<60 and not re.search(r'\d{5,}',ne[0]) and all(c.startswith('\u2501') or len(c)<=12 for c in ne[1:]):
                stage=re.sub(r'\s*/.*$','',ne[0]).strip(); stage=re.sub(r'[^\w\s()&-]','',stage).strip() or stage
                if stage.isupper(): stage=stage.title()
                if stage_from_tab: stage=name
                continue
            if ispool:
                sl=next((c for c in cells[:10] if SLOTRE.match(c)),None)
                if sl:
                    nums=[int(c) for c in cells if re.fullmatch(r'\d{5,8}',c)]
                    if nums:
                        sl=re.sub(r'\s|-','',sl.upper()); st=stage
                        pools.setdefault(st,{})[sl]={'beatmap_id':nums[-1],'title':next((c for c in cells if len(c)>8 and not c.isdigit()),'')}
                        continue
            ids=[]
            for c in cells:
                for m in MID.finditer(c): ids.append(int(m.group(1)))
                if re.fullmatch(r'1[0-2]\d{7}',c): ids.append(int(c))
            for i in ids:
                if i in seen: continue
                seen.add(i); matches.append({'mid':i,'stage':(name if stage_from_tab else stage),'cells':ne[:8]})
    return matches,pools


# ---------------- Google Sheets via xlsx export (keeps hyperlinks: "MP LINK" cells) ----------------
import xlsx_sheet as XS, zipfile
LABELRE=re.compile(r'^(round of \d+|ro\d+|top ?\d+|quarter ?-?finals?|semi ?-?finals?|(grand )?finals?|f|qf|sf|gf|lf|bf|br|l\d+|lr\d+\b.*|wr\d+\b.*|losers.? r\d+|lb\b.*|wb\b.*|losers?\b.*|winners?\b.*|group.*|swiss.*|week \d+.*|qualifiers?|playoffs?|bracket.*|play-?ins?.*|last chance.*)$',re.I)
def nice_label(l):
    l=re.sub(r'\s+',' ',l.strip()); k=l.lower()
    fixed={'qf':'Quarterfinals','sf':'Semifinals','f':'Finals','gf':'Grand Finals','lf':'Losers Final','br':'Bracket Reset','bf':'Bracket Final'}
    if k in fixed: return fixed[k]
    m=re.fullmatch(r"(?:lr|l|losers'? r(?:ound)?)\s*(\d+)\b.*",k)
    if m: return 'Losers Round '+m.group(1)
    return l.title() if l.isupper() else l
NUMLIKE=re.compile(r'^[\d.:\-/ ]+$')
def xlsx_extract(sid, tabs=None, stage_from_tab=False, skip_tabs=()):
    """-> (matches, pools) from the xlsx export. A link to community/matches/<id> or /mp/<id> in any cell marks a match row;
    stage = last label row (Round of 16 / Finals / LR1 ...) above it in the tab, else the tab name ('Qualifiers' for qualif tabs)."""
    p=XS.xl_get(sid)
    if not p: return [],{}
    z=zipfile.ZipFile(p); ss=XS.sst(z); matches=[]; pools={}; seen=set()
    for name,path in XS.sheets(z):
        if (tabs and name not in tabs) or name in skip_tabs: continue
        rows,links=XS.sheet_rows(z,path,ss)
        bylink={}
        for r,cn,u in links:
            m=MPL.search(u)
            if m: bylink.setdefault(r,[]).append(int(m.group(1)))
        ispool=bool(re.search(r'pool|map',name,re.I)) and not re.search(r'schedul|result|bracket',name,re.I)
        base='Qualifiers' if re.search(r'qualif',name,re.I) else ('Group Stage' if re.search(r'group',name,re.I) else name)
        label=None
        for rn in sorted(rows):
            d=rows[rn]; cells=[d[c] for c in sorted(d)]
            d={c:re.sub(r'^(-?\d+)\.0$',r'\1',v) for c,v in d.items()}; rows[rn]=d; cells=[d[c] for c in sorted(d)]
            lab=next((d[c] for c in sorted(d) if c<=3 and LABELRE.match(d[c].strip())),None)
            if not lab and not any(NUMLIKE.match(v) for v in cells) and rn not in bylink:
                lab=next((v for v in cells if LABELRE.match(v.strip())),None)
            if lab: label=nice_label(lab)
            if ispool:
                sl=next((c for c in cells[:5] if SLOTRE.match(c)),None)
                if sl:
                    ids=[int(m.group(1)) for r2,c2,u in links if r2==rn for m in [re.search(r'/(?:b|beatmaps)/(\d+)|#\w+/(\d+)',u)] if m for _ in [0] for m in [m]] if False else []
                    for r2,c2,u in links:
                        if r2==rn:
                            m=re.search(r'osu.ppy.sh/(?:b|beatmaps)/(\d+)|osu.ppy.sh/beatmapsets/\d+#\w+/(\d+)',u)
                            if m: ids.append(int(m.group(1) or m.group(2)))
                    if not ids: ids=[int(c) for c in cells if re.fullmatch(r'\d{5,8}',c)]
                    if ids:
                        sl=re.sub(r'\s|-','',sl.upper())
                        pools.setdefault(label or name,{})[sl]={'beatmap_id':ids[-1],'title':next((c for c in cells if len(c)>8 and not NUMLIKE.match(c)),'')}
                continue
            for mid in bylink.get(rn,[]):
                if mid in seen: continue
                seen.add(mid)
                st=name if stage_from_tab else (base if base in ('Qualifiers','Group Stage') else (label or base))
                txt=[c for c in cells if not c.startswith('http')]
                rec={'mid':mid,'stage':st,'cells':txt[:8]}
                for i in range(len(txt)-3):
                    if re.fullmatch(r'-?\d+',txt[i+1]) and re.fullmatch(r'-?\d+',txt[i+2]) and not NUMLIKE.match(txt[i]) and not NUMLIKE.match(txt[i+3]):
                        rec.update({'team_a':txt[i],'score_a':int(txt[i+1]),'score_b':int(txt[i+2]),'team_b':txt[i+3]}); break
                matches.append(rec)
    return matches,pools


def games_probe(d, pools):
    """(stage, pool) whose beatmap ids overlap most with the lobby's maps (for brackets whose stage labels do not match pool names)."""
    ids=[ev['game'].get('beatmap_id') or (ev['game'].get('beatmap') or {}).get('id') for ev in d.get('events',[]) if isinstance(ev.get('game'),dict)]
    ids=[i for i in ids if i]
    if not ids: return None
    best=None;bs=0
    for k,pl in pools.items():
        pids={v.get('beatmap_id') for v in pl.values()}
        sc=sum(1 for i in set(ids) if i in pids)
        if sc>bs: best,bs=(k,pl),sc
    return best if bs>=2 else None

def lobby_names(name):
    m=re.search(r'\((.*?)\)\s*vs\.?\s*\((.*?)\)\s*$',name or '') or re.search(r'\((.*?)\)\s*vs\.?\s*\((.*)\)',name or '')
    return (m.group(1).strip(),m.group(2).strip()) if m else (None,None)

def build(cfg, owc_ids):
    slug=cfg['slug']; year=cfg['year']; mode=cfg.get('mode')
    sources=[]; matches=[]; parts={}; pools={}
    if cfg.get('wiki'):
        p=wiki_path(cfg['wiki'])
        if p:
            sources.append('https://osu.ppy.sh/wiki/en/Tournaments/'+cfg['wiki'])
            ms,parts=parse_wiki(p); matches+=ms
            try: pools=parse_mappools(p)
            except Exception as e: pools={}
    for sh in cfg.get('sheets',[]):
        ms,pl=sheet_extract(sh['id'],sh.get('tabs'),sh.get('stage_from_tab',False))
        matches+=[m for m in ms if m['mid'] not in {x['mid'] for x in matches}]
        for k,v in pl.items(): pools.setdefault(k,{}).update(v)
        sources.append('https://docs.google.com/spreadsheets/d/'+sh['id'])
    for sh in cfg.get('xlsx',[]):
        ms,pl=xlsx_extract(sh['id'],sh.get('tabs'),sh.get('stage_from_tab',False),sh.get('skip_tabs',()))
        matches+=[m for m in ms if m['mid'] not in {x['mid'] for x in matches}]
        for k,v in pl.items(): pools.setdefault(k,{}).update(v)
        sources.append('https://docs.google.com/spreadsheets/d/'+sh['id'])
    for cs in cfg.get('corsace',[]):   # open.corsace.io JSON API: /api/stage/<id>/matchups (mp ids, teams, rosters, scores)
        txt=get(f"https://open.corsace.io/api/stage/{cs['id']}/matchups",f"corsace/stage{cs['id']}.json")
        if not txt: continue
        for mu in json.loads(txt).get('matchups',[]):
            if not mu.get('mp'): continue
            tm=mu.get('teams') or []
            for t in tm:
                parts[t['name']]=[int(x['osuID']) for x in t['members']]
                parts.setdefault('_names',{}).update({int(x['osuID']):x['username'] for x in t['members']})
            rec={'mid':int(mu['mp']),'stage':cs['name'],'cells':[mu.get('matchID')]}
            if len(tm)==2:
                rec.update({'team_a':tm[0]['name'],'team_b':tm[1]['name'],'score_a':mu.get('team1Score',0),'score_b':mu.get('team2Score',0)})
                if mu.get('forfeit'): rec['forfeit']=True
            matches.append(rec)
        if 'https://open.corsace.io' not in sources: sources.append('https://open.corsace.io')
    for m in cfg.get('extra_matches',[]): matches.append(m)
    sources+=cfg.get('sources',[])
    # clean pools: drop trailing digits in stage names
    pools={re.sub(r'\d+$','',k).strip() if re.search(r'[A-Za-z]\d+$',k) else k:v for k,v in pools.items()}
    if cfg.get('pools'): pools=cfg['pools']
    if cfg.get('nopool'): pools={}
    # roster maps
    team_of={}; names=parts.pop('_names',{})
    for t,us in parts.items():
        for u in us: team_of[u]=t
    h2h_team = cfg.get('team_mode')=='h2h-team'
    out=[]; fail=[]; stats=collections.Counter(); seen_owc=set(); owc_obs=0
    lan_cfg=cfg.get('lan',False)
    seen_mids=set()
    for m in matches:
        mid=m['mid']
        if mid in seen_mids: continue
        seen_mids.add(mid)
        d=fetch_lobby(mid)
        if d is None: fail.append({'match_id':mid,'stage':m['stage'],'issue':'lobby not downloadable'}); continue
        users={u['id']:u for u in d['users']}
        stage=m['stage']
        pk,pool=stage_pool(pools,stage,cfg.get('stage_alias'))
        if cfg.get('pool_by_overlap') and pools and games_probe(d,pools):
            pk,pool=games_probe(d,pools)
            if cfg.get('stage_from_pool') and pk and not re.search(r'qualif',stage,re.I):
                m['sheet_stage']=stage; stage=pk
        pid={}
        if pool:
            for slot,v in pool.items():
                if v.get('beatmap_id'): pid[v['beatmap_id']]=slot
        games=process_lobby(d,users,None,None,pid,pid)
        # fallback by set id when the pool has no difficulty ids
        if pool and not pid:
            sidmap={v['beatmapset_id']:s for s,v in pool.items()}
            for g in games:
                if g['beatmapset_id'] in sidmap: g['slot']=sidmap[g['beatmapset_id']]; g['in_stage_pool']=True
        rec={'tournament':slug,'year':year,'match_id':mid,'stage':stage,'name':d['match'].get('name'),'start':d['match'].get('start_time'),'end':d['match'].get('end_time'),
             'lobby_complete':d.get('complete'),'mode':mode or '','lan':bool(lan_cfg.get(stage,lan_cfg.get('*',False)) if isinstance(lan_cfg,dict) else lan_cfg),
             'score_fields':['user_id','team(r|b team-vs; a|b roster team in h2h-team; - otherwise)','score','accuracy','max_combo','mods','passed']}
        ta,tb=m.get('team_a'),m.get('team_b')
        na,nb=lobby_names(rec['name'])
        ta=ta or na; tb=tb or nb
        isqual=bool(re.search(r'qualif',stage,re.I)) or (na or '').lower()=='qualifiers'
        if isqual: ta=tb=None; rec['qualifier']=True
        first_pool=next((i for i,g in enumerate(games) if g['in_stage_pool']),None)
        for i,g in enumerate(games):
            g['possible_warmup']=(bool(pid) and (not g['in_stage_pool'] or (first_pool is not None and i<first_pool))) if pid else None
            if not g['slot']:
                g['slot']=infer_slot(g) if not pid else None
                if g['slot']: g['slot_inferred']=True
        # sides
        rec['pool_stage']=pk
        if m.get('sheet_stage'): rec['sheet_stage']=m['sheet_stage']
        tt=collections.Counter(g['team_type'] for g in games)
        gtype=tt.most_common(1)[0][0] if tt else None
        rec['team_type']=gtype
        colour_a=None
        if gtype=='team-vs':
            cc={'r':collections.Counter(),'b':collections.Counter()}
            for g in games:
                for u,t,*_ in g['scores']:
                    if t in cc: cc[t][team_of.get(u)]+=1
            red=[k for k,_ in cc['r'].most_common() if k]; blue=[k for k,_ in cc['b'].most_common() if k]
            def tally(ca):
                a=b=0
                for g in games:
                    if g.get('possible_warmup'): continue
                    tot={'r':0,'b':0}
                    for u,t,s,*r in g['scores']:
                        if t in tot and r[-1]: tot[t]+=s or 0
                    if tot['r']==tot['b']: continue
                    w='r' if tot['r']>tot['b'] else 'b'
                    if (w=='r')==(ca=='red'): a+=1
                    else: b+=1
                return a,b
            if red and ta and norm(red[0])==norm(ta): colour_a='red'
            elif red and tb and norm(red[0])==norm(tb): colour_a='blue'
            elif ta and na and norm(ta)==norm(na): colour_a='red'
            elif ta and nb and norm(ta)==norm(nb): colour_a='blue'
            if colour_a is None and 'score_a' in m:
                ra=tally('red');
                if ra==(m['score_a'],m['score_b']) and ra!=tally('blue'): colour_a='red'
                elif tally('blue')==(m['score_a'],m['score_b']): colour_a='blue'
            if colour_a is None: colour_a='red'; rec['colour_guessed']=True
            rec['colour_a']=colour_a
        rec['team_a']=ta; rec['team_b']=tb
        # per-game totals/winners
        for g in games:
            sc=g['scores']
            if gtype=='team-vs':
                tot={'r':0,'b':0}
                for u,t,s,a,c,mo,p in sc:
                    if t in tot and p: tot[t]+=s or 0
                g['totals']={'red':tot['r'],'blue':tot['b']}
                g['winner']='red' if tot['r']>tot['b'] else 'blue' if tot['b']>tot['r'] else None
                g['winner_team']=None if g['winner'] is None else (ta if g['winner']==colour_a else tb)
            else:
                # head-to-head: assign players to side a/b
                side={}
                if h2h_team and team_of:
                    for u,*_ in sc:
                        t=team_of.get(u)
                        side[u]='a' if t is not None and ta and norm(t)==norm(ta) else 'b' if t is not None and tb and norm(t)==norm(tb) else '-'
                else:
                    for u,*_ in sc:
                        un=norm(users.get(u,{}).get('username','')); tr=team_of.get(u)
                        side[u]='a' if ta and (un==norm(ta) or (tr and norm(tr)==norm(ta))) else 'b' if tb and (un==norm(tb) or (tr and norm(tr)==norm(tb))) else '-'
                for row in sc: row[1]=side[row[0]]
                if h2h_team:
                    tot={'a':0,'b':0}
                    for u,t,s,a,c,mo,p in sc:
                        if t in tot and p: tot[t]+=s or 0
                    g['totals']={'a':tot['a'],'b':tot['b']}
                    g['winner']='a' if tot['a']>tot['b'] else 'b' if tot['b']>tot['a'] else None
                    g['winner_team']=None if g['winner'] is None else (ta if g['winner']=='a' else tb)
                else:
                    ok=[r for r in sc if r[6]] if len(sc)<=2 else []
                    best=max(ok,key=lambda r:r[2] or 0) if ok else None
                    g['totals']={str(r[0]):r[2] for r in sc}
                    g['winner']=best[0] if best and (len(ok)<2 or sorted([r[2] or 0 for r in ok])[-1]>sorted([r[2] or 0 for r in ok])[-2]) else None
                    g['winner_team']=None if g['winner'] is None else (ta if side.get(g['winner'])=='a' else tb if side.get(g['winner'])=='b' else None)
        real=[g for g in games if not g.get('possible_warmup')]
        def tally(gs): return (sum(1 for g in gs if g['winner_team'] and g['winner_team']==ta),sum(1 for g in gs if g['winner_team'] and g['winner_team']==tb))
        if 'score_a' in m and tally(real)!=(m['score_a'],m['score_b']):
            cands=[('leading game(s) treated as warmup',real[:k]) for k in (1,2)]
            cands+=[('map restarted/replayed; earlier result discarded',[real[i]]) for i in range(len(real)-1) if real[i]['beatmap_id']==real[i+1]['beatmap_id']]
            cands+=[('same slot played twice; earlier result discarded',[real[i]]) for i in range(len(real)-1) if real[i]['slot'] and real[i]['slot']==real[i+1]['slot']]
            for why,drop in cands:
                keep=[g for g in real if g not in drop]
                if tally(keep)==(m['score_a'],m['score_b']):
                    for g in drop: g['possible_warmup']=True; g['warmup_inferred']=why
                    real=keep; rec['score_fixed_by']=why; break
        wa,wb=tally(real)
        rec.update({'maps_won_a':wa,'maps_won_b':wb,'n_games':len(games),'n_warmup':len(games)-len(real)})
        if 'score_a' in m:
            rec['wiki_score_a'],rec['wiki_score_b']=m['score_a'],m['score_b']; rec['score_matches_wiki']=(wa,wb)==(m['score_a'],m['score_b'])
        rec['games']=games
        out.append(rec); stats['lobbies']+=1
        for g in games:
            for row in g['scores']:
                if row[0] in owc_ids: seen_owc.add(row[0]); owc_obs+=1
    if pools: json.dump(pools,open(wd(f'other/mappools/{slug}.json'),'w'),indent=1,ensure_ascii=False)
    if not mode:
        cnt=collections.Counter()
        has_tv=any(r['team_type']=='team-vs' for r in out)
        for r in out:
            if has_tv and r['team_type']!='team-vs': continue   # qualifier / head-to-head lobbies would count as 1v1
            for g in r['games']:
                if g.get('possible_warmup'): continue
                k=collections.Counter(row[1] for row in g['scores'])
                if r['team_type']=='team-vs': cnt[max(k.get('r',0),k.get('b',0))]+=1
                else: cnt[1 if not h2h_team else max(k.get('a',0),k.get('b',0))]+=1
        n=cnt.most_common(1)[0][0] if cnt else None
        mode=f'{n}v{n}' if n else None
    if pools and not cfg.get('nopool'):
        gs=[g for r in out for g in r['games']]
        frac=sum(1 for g in gs if g['in_stage_pool'])/max(1,len(gs))
        if frac<0.35:
            print('  pool match rate too low (%.2f) for %s -> rebuilding with inferred slots'%(frac,slug)); c2=dict(cfg); c2['nopool']=True; return build(c2,owc_ids)
    for r in out: r['mode']=mode or ''
    with open(wd(f'other/{slug}.jsonl'),'w') as f:
        for r in out: f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
    lanst=sorted({r['stage'] for r in out if r['lan']})
    idx={'slug':slug,'name':cfg['name'],'year':year,'mode':mode,'rank_range':cfg.get('rank_range'),'scoring':cfg.get('scoring','ScoreV2'),
         'sources':sources,'lan':cfg.get('lan',False),'lan_stages':lanst,'stages':list(dict.fromkeys(r['stage'] for r in out)),
         'n_lobbies':len(out),'n_lobbies_failed':len(fail),'n_games':sum(len(r['games']) for r in out),
         'n_games_non_warmup':sum(1 for r in out for g in r['games'] if not g.get('possible_warmup')),
         'n_owc_players_seen':len(seen_owc),'n_owc_player_game_obs':owc_obs,'pool_found':bool(pools),'failed':fail,
         'notes':cfg.get('notes','')}
    if cfg.get('online_stable'): idx['online_stable']=True
    return idx

def owc_roster_ids():
    ids=set()
    for y in (2025,2026):
        for t in json.load(open(wd(f'rosters/{y}.json')))['teams'].values():
            for p in t['players']: ids.add(p['user_id'])
    return ids
if __name__=='__main__':
    from other_config import TOURNAMENTS
    want=sys.argv[1:]
    ids=owc_roster_ids()
    ip=wd('other/index.json')
    idx={t['slug']:t for t in json.load(open(ip))} if os.path.exists(ip) else {}
    for cfg in TOURNAMENTS:
        if want and cfg['slug'] not in want: continue
        r=build(cfg,ids); idx[cfg['slug']]=r
        print(r['slug'],'lobbies',r['n_lobbies'],'failed',r['n_lobbies_failed'],'games',r['n_games'],'owc',r['n_owc_players_seen'],'obs',r['n_owc_player_game_obs'],'pool',r['pool_found'],flush=True)
        json.dump(sorted(idx.values(),key=lambda t:(-t['year'],t['slug'])),open(ip,'w'),indent=1,ensure_ascii=False)
