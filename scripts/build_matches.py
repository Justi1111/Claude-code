"""Process cached lobbies into data/matches/<y>.jsonl, add star ratings/titles to data/mappools/<y>.json,
and add validation info. Usage: build_matches.py [years...]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, re, collections
from common import *
def lobby(mid):
    p=f'{RAW}/lobbies/{mid}.json'
    return json.load(open(p)) if os.path.exists(p) else None
def modstr(ms):
    out=[]
    for m in ms or []:
        out.append(m if isinstance(m,str) else m.get('acronym',''))
    return ''.join(sorted(x for x in out if x))
def game_of(e):
    return e.get('game') if isinstance(e.get('game'),dict) else None
def process_lobby(d, users, pool_ids, pool_sets, pool_slot, stage_pool_ids, qual=False):
    games=[]
    for e in d['events']:
        g=game_of(e)
        if not g or not g.get('scores') and not g.get('end_time'): continue
        if not g.get('end_time'): continue   # unfinished/aborted
        bm=g.get('beatmap') or {}; bs=bm.get('beatmapset') or {}
        bid=g.get('beatmap_id') or bm.get('id')
        sc=[]
        for s in g.get('scores',[]):
            m=s.get('match') or {}
            tm=m.get('team'); tm={'red':'r','blue':'b'}.get(tm,'-')
            sc_=s.get('total_score', s.get('score')); 
            sc.append([s['user_id'],tm,sc_,round(s.get('accuracy') or 0,4),s.get('max_combo'),modstr(s.get('mods')),0 if (m.get('pass')==False or s.get('passed')==False) else 1])
        in_pool = bid in stage_pool_ids
        slot=pool_slot.get(bid)
        games.append({'game_id':g['id'],'beatmap_id':bid,'beatmapset_id':bm.get('beatmapset_id'),
          'artist':bs.get('artist'),'title':bs.get('title'),'version':bm.get('version'),'stars':bm.get('difficulty_rating'),
          'start':g.get('start_time'),'mods':modstr(g.get('mods')),'scoring':g.get('scoring_type'),'team_type':g.get('team_type'),
          'slot':slot,'in_stage_pool':in_pool,'scores':sc})
    return games
def finish_game(g, color_team):
    tot={'r':0,'b':0}; acc={'r':[], 'b':[]}
    for u,t,s,a,c,m,p in g['scores']:
        if t in tot and p: tot[t]+=s or 0; acc[t].append(a)
    g['totals']={'red':tot['r'],'blue':tot['b']}
    if g['scoring']=='accuracy' and acc['r'] and acc['b']: ra,ba=sum(acc['r'])/len(acc['r']),sum(acc['b'])/len(acc['b'])
    else: ra,ba=tot['r'],tot['b']
    g['winner']='red' if ra>ba else 'blue' if ba>ra else None
    return g
def build(y):
    T=json.load(open(wd(f'tournaments/{y}.json'))); MP=json.load(open(wd(f'mappools/{y}.json')))
    R=json.load(open(wd(f'rosters/{y}.json')))['teams']
    code_of={n:r['code'] for n,r in R.items()}
    stage_ids={st:{v['beatmap_id']:k for k,v in mp.items() if v.get('beatmap_id')} for st,mp in MP['stages'].items()}
    stars={}   # (stage,slot)->stars
    out=[]; stats=collections.Counter(); problems=[]
    allitems=[('match',m) for m in T['matches']]+[('qual',q) for q in T['qualifier_lobbies']]
    for kind,m in allitems:
        mid=m.get('match_id')
        if not mid: stats['no_lobby_id']+=1; continue
        d=lobby(mid)
        if d is None: stats['lobby_missing']+=1; problems.append({'match_id':mid,'issue':'lobby not downloadable'}); continue
        stage=m['stage'] if kind=='match' else 'Qualifiers'
        users={u['id']:u for u in d['users']}
        sl=stage_ids.get(stage,{})
        games=process_lobby(d,users,None,None,sl,sl)
        # country majority per colour
        cc={'r':collections.Counter(),'b':collections.Counter()}
        for g in games:
            for u,t,*_ in g['scores']:
                if t in cc and u in users: cc[t][users[u].get('country_code')]+=1
        rec={'year':int(y),'match_id':mid,'stage':stage,'name':d['match'].get('name'),'start':d['match'].get('start_time'),'end':d['match'].get('end_time'),'lobby_complete':d.get('complete'),
             'score_fields':['user_id','team(r/b/-)','score','accuracy','max_combo','mods','passed']}
        if kind=='match':
            ca,cb=m['code_a'],m['code_b']
            red=cc['r'].most_common(1)[0][0] if cc['r'] else None
            colour_a='red' if red==ca else 'blue' if red==cb else None
            if colour_a is None:
                nm=re.findall(r'\(([^)]*)\)',rec['name'] or '')
                if len(nm)>=2 and nm[0].strip().lower()==m['team_a'].lower(): colour_a='red'
                elif len(nm)>=2 and nm[1].strip().lower()==m['team_a'].lower(): colour_a='blue'
                else: colour_a='red'; problems.append({'match_id':mid,'issue':'colour->team mapping guessed (default A=red)'})
            rec.update({'bracket_id':m['bracket_id'],'team_a':m['team_a'],'team_b':m['team_b'],'colour_a':colour_a,'wiki_score_a':m['score_a'],'wiki_score_b':m['score_b'],'showmatch':m['showmatch']})
        else:
            rec.update({'team_a':m['team'],'qualifier':True})
        # warmup flag: not in stage pool (when pool known), plus anything before first pool game
        first_pool=next((i for i,g in enumerate(games) if g['in_stage_pool']),None)
        for i,g in enumerate(games):
            g['possible_warmup']= bool(sl) and (not g['in_stage_pool'] or (first_pool is not None and i<first_pool))
            if not sl: g['possible_warmup']=None
            finish_game(g,None)
            if g['slot'] and g['stars']: stars[(stage,g['slot'])]=g['stars']
            if kind=='match':
                g['winner_team']=None if g['winner'] is None else (m['team_a'] if (g['winner']==colour_a) else m['team_b'])
        if kind=='match':
            def tally(gs):
                return (sum(1 for g in gs if g['winner_team']==m['team_a']),sum(1 for g in gs if g['winner_team']==m['team_b']))
            real=[g for g in games if not g['possible_warmup']]
            wiki=(m['score_a'],m['score_b']); reason=None
            if tally(real)!=wiki:
                # try to explain: drop up to 2 leading in-pool games (unflagged warmups), or the first of a consecutive replayed map
                cands=[]
                for k in (1,2): cands.append(('leading in-pool game(s) treated as warmup',real[:k]))
                for i in range(len(real)-1):
                    if real[i]['beatmap_id']==real[i+1]['beatmap_id']: cands.append(('map replayed/restarted; earlier result discarded',[real[i]]))
                for i in range(len(real)-1):
                    if real[i]['slot'] and real[i]['slot']==real[i+1]['slot']: cands.append(('same slot played twice; earlier result discarded',[real[i]]))
                for why,drop in cands:
                    keep=[g for g in real if g not in drop]
                    if tally(keep)==wiki:
                        for g in drop: g['possible_warmup']=True; g['warmup_inferred']=why
                        real=keep; reason=why; break
            wa,wb=tally(real)
            rec.update({'maps_won_a':wa,'maps_won_b':wb,'n_games':len(games),'n_warmup':len(games)-len(real)})
            ok=(wa,wb)==wiki; rec['score_matches_wiki']=ok
            if reason: rec['score_fixed_by']=reason; stats['explained']+=1
            stats['match_ok' if ok else 'match_mismatch']+=1
            if reason: problems.append({'match_id':mid,'stage':stage,'teams':f"{m['team_a']} v {m['team_b']}",'wiki':f"{wiki[0]}-{wiki[1]}",'lobby':f'{wa}-{wb}','n_games':len(games),'n_warmup':len(games)-len(real),'reason':reason,'resolved':True})
            if not ok and not m['showmatch']:
                why='wiki score invalid' if (wiki[0] is None or wiki[0]<0 or wiki[1]<0 or sum(wiki)==0) else ('lobby has fewer maps than wiki total: forfeit/defaults/missing games or wiki typo' if len(real)<sum(wiki) else 'lobby has more decided maps than wiki: unexplained (replays/aborts/wiki typo)')
                problems.append({'match_id':mid,'stage':stage,'teams':f"{m['team_a']} v {m['team_b']}",'wiki':f"{wiki[0]}-{wiki[1]}",'lobby':f'{wa}-{wb}','n_games':len(games),'n_warmup':len(games)-len(real),'reason':why,'resolved':False})
        rec['games']=games
        out.append(rec)
        for u in d['users']: pass
    with open(wd(f'matches/{y}.jsonl'),'w') as f:
        for r in out: f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
    # star ratings into mappool
    for st,mp in MP['stages'].items():
        for slot,v in mp.items():
            if (st,slot) in stars: v['stars']=round(stars[(st,slot)],2)
    json.dump(MP,open(wd(f'mappools/{y}.json'),'w'),indent=1,ensure_ascii=False)
    json.dump(problems,open(wd(f'../data/_validation_{y}.json'),'w'),indent=0,ensure_ascii=False)
    print(y,dict(stats),'records',len(out),'problems',len(problems))
if __name__=='__main__':
    for y in sys.argv[1:] or [str(i) for i in range(2026,2017,-1)]: build(y)
