"""Out-of-sample check on non-OWC tournaments (data/other): predict every team-vs lobby with data strictly before
it (production ensemble: OWC-only+pp prior, and with non-OWC data; slot-level skills).

Rosters = players who played for each side in that lobby (the registered team; small leak: exact roster known).
Map level: actual lineups per map. Match level: simulated over the stage pool (or the maps played if no pool),
best `team size` players per slot, first-to = winner's map count, 1 ban each.
Baseline: team with higher mean pp (Huis met benen, scores before the match) wins; probability via logistic on
the log-pp difference fitted on the same data (reported for accuracy only).

  python3 scripts/eval_other.py <slug> [<slug> ...]  → backtest/other_<slug>.jsonl + summary
"""
import json, math, os, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
import model as M
import evaluate as E
import hmb_prior

ROOT = M.ROOT


def configure(owc_only):
    M.SLOT_LEVEL, M.LAMBDA_E, M.TAU_DAYS = True, 5.0, 21
    if owc_only:
        M.OTHER_W, M.PP_PRIOR = 0.0, True
    else:
        M.OTHER_W, M.PP_PRIOR, M.FIELD_WEIGHT, M.LAN_W = 1.5, False, True, 0.3


def run(slug):
    L = [json.loads(l) for l in open(f'{ROOT}/data/other/{slug}.jsonl')]
    L = [x for x in L if x.get('team_type') in ('team-vs', 'head-to-head') and not x.get('qualifier') and not x.get('lan')
         and 'qualif' not in (x.get('stage') or '').lower()]
    L.sort(key=lambda x: x['start'])
    pools = {}
    pf = f'{ROOT}/data/other/mappools/{slug}.json'
    if os.path.exists(pf):
        pools = json.load(open(pf)).get('stages', {})
    out = open(f'{ROOT}/backtest/other_{slug}.jsonl', 'w')
    cache = {}
    for x in L:
        SIDE = {'r': 'red', 'a': 'red', 'b': 'blue'}
        games = [g for g in x['games'] if not g.get('possible_warmup') and M.cat_of(g.get('slot')) and g.get('winner')]
        for g in games:  # head-to-head: winner is a user id -> side
            if g['winner'] not in ('red', 'blue'):
                side = {r[0]: SIDE.get(r[1]) for r in g['scores']}.get(g['winner'])
                g['winner'] = side
        games = [g for g in games if g['winner'] in ('red', 'blue')]
        if len(games) < 3:
            continue
        sides = {'red': set(), 'blue': set()}
        for g in games:
            for r in g['scores']:
                if r[1] in SIDE:
                    sides[SIDE[r[1]]].add(r[0])
        if not sides['red'] or not sides['blue']:
            continue
        k = max(1, round(sum(len([r for r in g['scores'] if SIDE.get(r[1]) == 'red']) for g in games) / len(games)))
        year = int(x['start'][:4])
        cut = E.bucket(x['start'])
        wins = collections.Counter(g['winner'] for g in games)
        first_to = max(wins.values())
        stage_pool = pools.get(x.get('pool_stage') or x.get('stage') or '', {})
        slots = [s for s in stage_pool if M.cat_of(s)] or sorted({g['slot'] for g in games})
        if not any(M.cat_of(s) == 'TB' for s in slots):
            slots = slots + ['TB']
        probs = []
        for owc_only in (True, False):
            configure(owc_only); M.set_year(year)
            key = (cut, owc_only, year)
            if key not in cache:
                for kk in [kk for kk in cache if kk[0] != cut]:
                    del cache[kk]
                cache[key] = M.Model().fit(M.load_obs(before=cut), iters=20, before=cut)
            m = cache[key]
            ra, rb = list(sides['red']), list(sides['blue'])
            ps = {}
            for s in slots:
                c = M.cat_of(s)
                ps[s] = m.map_p(ra, rb, c, n=1000, slot=s, lineups=(m.lineup(ra, c, k, s), m.lineup(rb, c, k, s)))
            wp, _, _ = M.simulate_match(m, ra, rb, slots, first_to, 1, n=1500, ps=ps)
            mp = []
            for g in games:
                c = M.cat_of(g['slot'])
                la = [r[0] for r in g['scores'] if SIDE.get(r[1]) == 'red']; lb = [r[0] for r in g['scores'] if SIDE.get(r[1]) == 'blue']
                if la and lb:
                    mp.append([m.map_p(ra, rb, c, n=1000, slot=g['slot'], lineups=(la, lb)), int(g['winner'] == 'red')])
            probs.append((wp, mp))
        feats = hmb_prior.features(cut)
        def lpp(side):
            v = [feats[u][0] for u in side if u in feats]
            return sum(v) / len(v) if v else None
        pa, pb = lpp(sides['red']), lpp(sides['blue'])
        y = int(wins['red'] > wins['blue'])
        rec = dict(slug=slug, match_id=x['match_id'], stage=x.get('stage'), size=k, y=y,
                   p=round((probs[0][0] + probs[1][0]) / 2, 4),
                   maps=[[round((a[0] + b[0]) / 2, 4), a[1]] for a, b in zip(probs[0][1], probs[1][1])],
                   a=x.get('team_a'), b=x.get('team_b'), score=[wins['red'], wins['blue']], date=x['start'][:10],
                   pp_diff=None if pa is None or pb is None else round(pa - pb, 4))
        out.write(json.dumps(rec) + '\n'); out.flush()
    out.close()


def summary(slugs):
    allr = []
    print(f'{"tournament":32} {"n":>4} {"size":>4}  model acc/Brier   pp-baseline acc   maps acc/Brier (n)')
    for slug in slugs:
        R = [json.loads(l) for l in open(f'{ROOT}/backtest/other_{slug}.jsonl')]
        if not R:
            continue
        allr += R
        report(slug, R)
    report('ALL', allr)


def report(name, R):
    n = len(R)
    acc = sum((r['p'] > .5) == r['y'] for r in R) / n
    br = sum((r['p'] - r['y']) ** 2 for r in R) / n
    B = [r for r in R if r['pp_diff'] is not None and r['pp_diff'] != 0]
    bacc = sum((r['pp_diff'] > 0) == r['y'] for r in B) / len(B) if B else float('nan')
    mp = [m for r in R for m in r['maps']]
    macc = sum((p > .5) == y for p, y in mp) / len(mp); mbr = sum((p - y) ** 2 for p, y in mp) / len(mp)
    sz = collections.Counter(r['size'] for r in R).most_common(1)[0][0]
    print(f'{name:32} {n:4} {sz:4}  {acc:.3f} / {br:.4f}    {bacc:.3f} (n={len(B)})      {macc:.3f} / {mbr:.4f} ({len(mp)})')


if __name__ == '__main__':
    slugs = sys.argv[1:]
    for s in slugs:
        run(s)
        print('done', s, flush=True)
    summary(slugs)
