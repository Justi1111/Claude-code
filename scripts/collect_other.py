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
def norm(s): return re.sub(r'[^a-z]','',(s or '').lower())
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
                    rec={'mid':int(m.group(1)),'stage':h3 or sec,'cells':cells}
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
    for m in cfg.get('extra_matches',[]): matches.append(m)
    sources+=cfg.get('sources',[])
    # clean pools: drop trailing digits in stage names
    pools={re.sub(r'\d+$','',k).strip() if re.search(r'[A-Za-z]\d+$',k) else k:v for k,v in pools.items()}
    if cfg.get('pools'): pools=cfg['pools']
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
        first_pool=next((i for i,g in enumerate(games) if g['in_stage_pool']),None)
        for i,g in enumerate(games):
            g['possible_warmup']=(bool(pid) and (not g['in_stage_pool'] or (first_pool is not None and i<first_pool))) if pid else None
            if not g['slot']:
                g['slot']=infer_slot(g) if not pid else None
                if g['slot']: g['slot_inferred']=True
        # sides
        rec['pool_stage']=pk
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
                        un=norm(users.get(u,{}).get('username',''))
                        side[u]='a' if ta and un==norm(ta) else 'b' if tb and un==norm(tb) else '-'
                for row in sc: row[1]=side[row[0]]
                if h2h_team:
                    tot={'a':0,'b':0}
                    for u,t,s,a,c,mo,p in sc:
                        if t in tot and p: tot[t]+=s or 0
                    g['totals']={'a':tot['a'],'b':tot['b']}
                    g['winner']='a' if tot['a']>tot['b'] else 'b' if tot['b']>tot['a'] else None
                    g['winner_team']=None if g['winner'] is None else (ta if g['winner']=='a' else tb)
                else:
                    ok=[r for r in sc if r[6]]
                    best=max(ok,key=lambda r:r[2] or 0) if ok else None
                    g['totals']={str(r[0]):r[2] for r in sc}
                    g['winner']=best[0] if best and (len(ok)<2 or sorted([r[2] or 0 for r in ok])[-1]>sorted([r[2] or 0 for r in ok])[-2]) else None
                    g['winner_team']=None if g['winner'] is None else (ta if side.get(g['winner'])=='a' else tb if side.get(g['winner'])=='b' else None)
        real=[g for g in games if not g.get('possible_warmup')]
        wa=sum(1 for g in real if g['winner_team'] and g['winner_team']==ta); wb=sum(1 for g in real if g['winner_team'] and g['winner_team']==tb)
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
        for r in out:
            for g in r['games']:
                if g.get('possible_warmup'): continue
                k=collections.Counter(row[1] for row in g['scores'])
                if r['team_type']=='team-vs': cnt[max(k.get('r',0),k.get('b',0))]+=1
                else: cnt[1 if not h2h_team else max(k.get('a',0),k.get('b',0))]+=1
        n=cnt.most_common(1)[0][0] if cnt else None
        mode=f'{n}v{n}' if n else None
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
