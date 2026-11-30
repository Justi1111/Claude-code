"""Rolling-origin backtest of the OWC model over several years.

Every match is predicted using only data that existed before it started (fits are cached per 6-hour bucket, so
the cutoff is at most 6 h earlier than the match — never later). Rosters: the official 8-player roster of that
year (published before the tournament) plus anyone already seen for the team that year.

  python3 scripts/evaluate.py run <config> [years...]     # writes backtest/<config>.jsonl
  python3 scripts/evaluate.py report <config> [<config2>]  # metrics per year (+ paired bootstrap vs config2)

Configs are defined in CONFIGS below (module-level parameter overrides of scripts/model.py).
"""
import json, math, sys, random, datetime as dt, collections, os
sys.path.insert(0, os.path.dirname(__file__))
import model as M

ROOT = M.ROOT
OUT = f'{ROOT}/backtest'
CONFIGS = {
    'v1': dict(OTHER_W=0.0, TAU_DAYS=0, SEED_BLEND={}),
    'v2': dict(OTHER_W=0.0, TAU_DAYS=21, SEED_BLEND={'Group stage': 0.3}),
    'v4': dict(OTHER_W=1.5, TAU_DAYS=21, SEED_BLEND={'Group stage': 0.3}, FIELD_WEIGHT=True, LAN_W=0.3),
    'v2_slot5': dict(OTHER_W=0.0, TAU_DAYS=21, SEED_BLEND={'Group stage': 0.3}, SLOT_LEVEL=True, LAMBDA_E=5.0),
    'v2_slot15': dict(OTHER_W=0.0, TAU_DAYS=21, SEED_BLEND={'Group stage': 0.3}, SLOT_LEVEL=True, LAMBDA_E=15.0),
    'v4_slot5': dict(OTHER_W=1.5, TAU_DAYS=21, SEED_BLEND={'Group stage': 0.3}, FIELD_WEIGHT=True, LAN_W=0.3, SLOT_LEVEL=True, LAMBDA_E=5.0),
    'v4_slot15': dict(OTHER_W=1.5, TAU_DAYS=21, SEED_BLEND={'Group stage': 0.3}, FIELD_WEIGHT=True, LAN_W=0.3, SLOT_LEVEL=True, LAMBDA_E=15.0),
    'v2_slot5_pp': dict(OTHER_W=0.0, TAU_DAYS=21, SEED_BLEND={'Group stage': 0.3}, SLOT_LEVEL=True, LAMBDA_E=5.0, PP_PRIOR=True),
    'v4_slot5_pp': dict(OTHER_W=1.5, TAU_DAYS=21, SEED_BLEND={'Group stage': 0.3}, FIELD_WEIGHT=True, LAN_W=0.3, SLOT_LEVEL=True, LAMBDA_E=5.0, PP_PRIOR=True),
    'v2pp_bans': dict(OTHER_W=0.0, TAU_DAYS=21, SEED_BLEND={'Group stage': 0.3}, SLOT_LEVEL=True, LAMBDA_E=5.0, PP_PRIOR=True),
    'v4_bans': dict(OTHER_W=1.5, TAU_DAYS=21, SEED_BLEND={'Group stage': 0.3}, FIELD_WEIGHT=True, LAN_W=0.3, SLOT_LEVEL=True, LAMBDA_E=5.0),
    'v4_noblend': dict(OTHER_W=1.5, TAU_DAYS=21, SEED_BLEND={}, FIELD_WEIGHT=True, LAN_W=0.3),
}
SEED_K = 0.12


def bucket(ts):
    t = M._ts(ts)
    return t.replace(hour=t.hour - t.hour % 6, minute=0, second=0, microsecond=0).strftime('%Y-%m-%dT%H:%M:%SZ')


def roster(year, team, cut):
    seen = M.active_roster(team, year=year, before=cut)
    R = json.load(open(f'{ROOT}/data/rosters/{year}.json'))['teams'].get(team, {})
    official = [p['user_id'] for p in R.get('players', [])]
    return list(dict.fromkeys(seen + official))


def reweight(base, cut, year, tau):
    ref = M._ts(cut)
    out = []
    for o in base:
        if o[6] >= cut:
            continue
        w = o[4]
        if tau and o[6][:4] == str(year):
            w *= 0.4 + 0.6 * math.exp(-max((ref - M._ts(o[6])).days, 0) / tau)
        out.append(o[:4] + (w,) + o[5:])
    return out


def run(cfg, years):
    for k, v in CONFIGS[cfg].items():
        setattr(M, k, v)
    os.makedirs(OUT, exist_ok=True)
    path = f'{OUT}/{cfg}.jsonl'
    done = set()
    if os.path.exists(path):
        done = {(r['year'], r['match_id']) for r in map(json.loads, open(path))}
    f = open(path, 'a')
    for year in years:
        M.set_year(year)
        tau = M.TAU_DAYS
        base = M.load_obs(tau=0)
        T = json.load(open(f'{ROOT}/data/tournaments/{year}.json'))
        seed = {k: v.get('seed') for k, v in T['teams'].items()}
        ft = T.get('stage_first_to') or {}
        L = [json.loads(l) for l in open(f'{ROOT}/data/matches/{year}.jsonl')]
        L = [x for x in L if x['stage'] != 'Qualifiers' and not x.get('showmatch') and x.get('wiki_score_a') is not None
             and x.get('wiki_score_b') is not None and x['wiki_score_a'] != x['wiki_score_b'] and x.get('team_b')]
        L.sort(key=lambda x: x['start'])
        cache = {}
        for x in L:
            if (year, x['match_id']) in done:
                continue
            cut = bucket(x['start'])
            if cut not in cache:
                cache.clear()
                cache[cut] = M.Model().fit(reweight(base, cut, year, tau), iters=20, before=cut)
            m = cache[cut]
            a, b = x['team_a'], x['team_b']
            ra, rb = roster(year, a, cut), roster(year, b, cut)
            first_to = ft.get(x['stage']) or max(x['wiki_score_a'], x['wiki_score_b'])
            bans = M.bans_for(year, x['stage'])
            try:
                slots = M.pool_slots(x['stage'], year)
            except KeyError:
                continue
            sp = {s_: m.map_p(ra, rb, M.cat_of(s_), n=1500, slot=s_) for s_ in slots}
            wp, _, _ = M.simulate_match(m, ra, rb, slots, first_to, bans, n=1500, ps=sp)
            sa, sb = seed.get(a), seed.get(b)
            ps = 1 / (1 + math.exp(-SEED_K * (sb - sa))) if sa and sb else 0.5
            bl = M.SEED_BLEND.get(x['stage'], 0)
            p = (1 - bl) * wp + bl * ps
            a_red = x['colour_a'] == 'red'
            maps = []
            for g in x['games']:
                c = M.cat_of(g.get('slot'))
                if g.get('possible_warmup') or not c or not g.get('winner'):
                    continue
                maps.append([round(m.map_p(ra, rb, c, n=1500, slot=g.get('slot')), 4), int((g['winner'] == 'red') == a_red)])
            rec = dict(year=year, match_id=x['match_id'], stage=x['stage'], a=a, b=b, p=round(p, 4), p_seed=round(ps, 4),
                       ps={k: round(v, 4) for k, v in sp.items()}, first_to=first_to, bans=bans, bl=bl,
                       y=int(x['wiki_score_a'] > x['wiki_score_b']), score=[x['wiki_score_a'], x['wiki_score_b']], maps=maps)
            f.write(json.dumps(rec) + '\n'); f.flush()
            print(year, x['stage'], a, b, f'p={p:.2f} seed={ps:.2f} y={rec["y"]}', flush=True)


def metrics(R, key='p'):
    n = len(R)
    acc = sum((r[key] > .5) == r['y'] for r in R if r[key] != .5) + 0.5 * sum(r[key] == .5 for r in R)
    br = sum((r[key] - r['y']) ** 2 for r in R) / n
    ll = -sum(math.log(min(max(r[key] if r['y'] else 1 - r[key], 1e-3), 1)) for r in R) / n
    return acc / n, br, ll


def map_metrics(R):
    mp = [m for r in R for m in r['maps']]
    return sum((p > .5) == y for p, y in mp) / len(mp), sum((p - y) ** 2 for p, y in mp) / len(mp), len(mp)


def report(cfg, other=None):
    R = [json.loads(l) for l in open(f'{OUT}/{cfg}.jsonl')]
    years = sorted({r['year'] for r in R})
    print(f'config {cfg}')
    print('year  n    model acc/brier/logloss      seed acc/brier        maps acc/brier (n)')
    for y in years + ['all']:
        S = [r for r in R if y == 'all' or r['year'] == y]
        a, b, l = metrics(S); sa, sb, _ = metrics(S, 'p_seed'); ma, mb, mn = map_metrics(S)
        print(f'{y!s:5} {len(S):3}  {a:.3f} / {b:.4f} / {l:.3f}     {sa:.3f} / {sb:.4f}      {ma:.3f} / {mb:.4f} ({mn})')
    if other:
        O = {(r['year'], r['match_id']): r for r in map(json.loads, open(f'{OUT}/{other}.jsonl'))}
        pairs = [(r, O[(r['year'], r['match_id'])]) for r in R if (r['year'], r['match_id']) in O]
        d = [(r['p'] - r['y']) ** 2 - (o['p'] - o['y']) ** 2 for r, o in pairs]
        rng = random.Random(0)
        boots = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(5000))
        better = sum(x < 0 for x in boots) / len(boots)
        print(f'\npaired Brier diff {cfg} - {other} over {len(d)} matches: {sum(d)/len(d):+.4f} '
              f'(95% CI {boots[125]:+.4f} … {boots[4875]:+.4f}); P({cfg} better) = {better:.2f}')


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], [int(y) for y in sys.argv[3:]] or [2023, 2024, 2025])
    else:
        report(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
