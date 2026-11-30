"""OWC prediction model (primary layer: player strength by mod category).

log(score) = map_effect[beatmap] + player_skill[p] + player_mod_offset[p, category] + noise
Fitted with ridge-regularised alternating least squares on lobby data (current year weighted most,
qualifiers included). Map win probability = Monte Carlo of team sums of the best 4 players for that category.
Match = alternating picks/bans over the stage pool, first to N, tiebreaker on N-1:N-1.

Usage:
  python3 scripts/model.py backtest            # train before SF week 2026, test on SF games/matches
  python3 scripts/model.py predict TeamA TeamB [--stage Finals] [--first-to 7] [--bans 2]
"""
import json, math, random, sys, collections, datetime as dt
import numpy as np

ROOT = __file__.rsplit('/scripts/', 1)[0]
CATS = ['NM', 'HD', 'HR', 'DT', 'FM', 'TB']
CURRENT_YEAR = 2026
PREV_YEAR_W = 0.35
YEAR_W = {2026: 1.0, 2025: 0.35}
LAMBDA_A, LAMBDA_D = 3.0, 8.0
SLOT_LEVEL = True  # player offset per pool slot (NM1, NM2, HR2, ...) — slot number as skillset label (user idea)
LAMBDA_E = 5.0     # shrinkage of slot offsets toward the mod offset
OTHER_SLOTS = False
PP_PRIOR = False
PICK_TEMP = 0.0   # 0 = greedy picks; >0 = softmax over picker's map win prob (real picks are far from greedy)
PICK_BONUS = 0.0
LOCAL_BETA = 0.1  # local-time logit shift per map (morning −1, evening +1); backtest P=0.84, holdout 2026 Brier 0.1266→0.1232  # logit bonus for the picking team on its own pick (teams know their maps better than the model)  # shrink skills toward a prior from Huis met benen pp profile (as of the cutoff date)  # also learn slot offsets from non-OWC tournaments (their slot conventions differ)
TAU_DAYS = 21  # recency: current-year weight = 0.4 + 0.6*exp(-age/TAU)
SEED_BLEND = {'Group stage': 0.3}  # early stages: mix with seed prior (backtest-chosen)
OTHER_W = 1.5  # weight of non-OWC tournaments (data/other), times OTHER_YEAR_W[year]; backtest-chosen
OTHER_YEAR_W = {2026: 1.0, 2025: 0.5, 2024: 0.25, 2023: 0.12}
OTHER_DECAY = (1.0, 0.5, 0.25, 0.12)  # weight of non-OWC data from the current year, -1, -2, -3


def set_year(y):
    """Re-target the model at OWC year y (for backtests of earlier years)."""
    global CURRENT_YEAR, YEAR_W, OTHER_YEAR_W
    CURRENT_YEAR = y
    YEAR_W = {y: 1.0, y - 1: PREV_YEAR_W}
    OTHER_YEAR_W = {y - i: w for i, w in enumerate(OTHER_DECAY)}
FIELD_WEIGHT = True  # scale each non-OWC tournament by its field strength: min(1, top_players_seen / FIELD_FULL)
FIELD_FULL = 50
SPECIAL_W = {'ezwc': 0.0, 'aim-legends': 0.5}  # special formats (EZ-only, aim-only pools): excluded / reduced
LAN_W = 0.3  # extra multiplier for LAN lobbies (LAN ~4% noisier within a game; small sample)


def cat_of(slot):
    if not slot:
        return None
    for c in CATS:
        if slot.startswith(c):
            return c
    return None


def slot_key(slot):
    """'NM2' -> 'NM2'; TB and unknown -> None (TB is already its own category)."""
    c = cat_of(slot)
    if not c or c == 'TB':
        return None
    num = ''.join(ch for ch in slot[len(c):] if ch.isdigit())
    return c + num if num else None


def _ts(s):
    return dt.datetime.fromisoformat(s.replace('Z', '+00:00')) if 'T' in s else dt.datetime.fromisoformat(s + 'T00:00:00+00:00')


def load_obs(before=None, tau=None):
    tau = TAU_DAYS if tau is None else tau
    ref = _ts(before) if before else dt.datetime.now(dt.timezone.utc)
    obs = []  # (player, beatmap_key, cat, logscore, weight, team, date)
    for y, w in YEAR_W.items():
        for line in open(f'{ROOT}/data/matches/{y}.jsonl'):
            x = json.loads(line)
            if x.get('showmatch'):
                continue
            if before and x['start'] >= before:
                continue
            qual = x.get('stage') == 'Qualifiers'
            col = {}
            if not qual:
                a_red = x.get('colour_a') == 'red'
                col = {'r': x['team_a'] if a_red else x['team_b'], 'b': x['team_b'] if a_red else x['team_a']}
            for g in x['games']:
                if g.get('possible_warmup'):
                    continue
                c = cat_of(g.get('slot'))
                if not c:
                    continue
                for uid, t, s, acc, combo, mods, passed in g['scores']:
                    if s < 10000:
                        continue
                    team = x['team_a'] if qual else col.get(t)
                    ww = w
                    if tau and y == max(YEAR_W):
                        ww = w * (0.4 + 0.6 * math.exp(-max((ref - _ts(x['start'])).days, 0) / tau))
                    obs.append((uid, (y, g['beatmap_id'], c), c, math.log(s), ww, team, x['start'], slot_key(g.get('slot'))))
    if OTHER_W:
        import glob
        field = {t['slug']: t.get('top_players_seen') or 0 for t in json.load(open(f'{ROOT}/data/other/index.json'))}
        for f in sorted(glob.glob(f'{ROOT}/data/other/*.jsonl')):
            slug = f.rsplit('/', 1)[1][:-6]
            tw = 1.0
            if FIELD_WEIGHT:
                tw = max(0.1, min(1.0, field.get(slug, 0) / FIELD_FULL))
            for pre, sw in SPECIAL_W.items():
                if slug.startswith(pre):
                    tw *= sw
            if not tw:
                continue
            for line in open(f):
                x = json.loads(line)
                if before and x['start'] >= before:
                    continue
                w = tw * OTHER_W * OTHER_YEAR_W.get(x.get('year'), 0) * (LAN_W if x.get('lan') else 1.0)
                if not w:
                    continue
                if tau and x.get('year') == max(YEAR_W):
                    w *= 0.4 + 0.6 * math.exp(-max((ref - _ts(x['start'])).days, 0) / tau)
                for g in x['games']:
                    if g.get('possible_warmup'):
                        continue
                    c = cat_of(g.get('slot'))
                    if not c:
                        continue
                    for uid, t, s, *_ in g['scores']:
                        if s >= 10000:
                            sk = slot_key(g.get('slot')) if OTHER_SLOTS and not g.get('slot_inferred') else None
                            obs.append((uid, ('o', x['tournament'], g['beatmap_id'], c), c, math.log(s), w, None, x['start'], sk))
    return obs


class Model:
    def fit(self, obs, iters=30, before=None):
        if PP_PRIOR:
            return self._fit_with_prior(obs, iters, before)
        return self._fit(obs, iters)

    def _fit_with_prior(self, obs, iters, before):
        import hmb_prior
        self._fit(obs, iters)  # stage 1: zero prior, to learn the feature→skill mapping
        feats = hmb_prior.features(before or dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d'))
        pa, pd = hmb_prior.learn_priors(self, feats)
        return self._fit(obs, iters, pa, pd)

    def _fit(self, obs, iters=30, prior_a=None, prior_d=None):
        self.players = sorted({o[0] for o in obs})
        self.maps = sorted({o[1] for o in obs}, key=str)
        pi = {p: i for i, p in enumerate(self.players)}
        mi = {m: i for i, m in enumerate(self.maps)}
        ci = {c: i for i, c in enumerate(CATS)}
        P = np.array([pi[o[0]] for o in obs]); M = np.array([mi[o[1]] for o in obs])
        C = np.array([ci[o[2]] for o in obs]); Y = np.array([o[3] for o in obs]); W = np.array([o[4] for o in obs])
        self.slots = sorted({o[7] for o in obs if len(o) > 7 and o[7]}) if SLOT_LEVEL else []
        si = {k: i for i, k in enumerate(self.slots)}
        S = np.array([si.get(o[7], -1) if len(o) > 7 else -1 for o in obs])
        has = S >= 0
        NS = max(len(self.slots), 1)
        a = np.zeros(len(self.players)); d = np.zeros((len(self.players), len(CATS))); m = np.zeros(len(self.maps))
        e = np.zeros((len(self.players), NS))
        A0 = np.array([(prior_a or {}).get(u, 0.0) for u in self.players])
        D0 = np.array([(prior_d or {}).get(u, np.zeros(len(CATS))) for u in self.players]) if prior_d else np.zeros((len(self.players), len(CATS)))
        def E():
            return np.where(has, e[P, np.maximum(S, 0)], 0.0)
        for _ in range(iters):
            ev = E()
            r = Y - a[P] - d[P, C] - ev
            m = np.bincount(M, W * r, len(self.maps)) / np.maximum(np.bincount(M, W, len(self.maps)), 1e-9)
            r = Y - m[M] - d[P, C] - ev
            a = (np.bincount(P, W * r, len(self.players)) + LAMBDA_A * A0) / (np.bincount(P, W, len(self.players)) + LAMBDA_A)
            r = Y - m[M] - a[P] - ev
            k = P * len(CATS) + C
            n = len(self.players) * len(CATS)
            d = ((np.bincount(k, W * r, n) + LAMBDA_D * D0.ravel()) / (np.bincount(k, W, n) + LAMBDA_D)).reshape(-1, len(CATS))
            if self.slots:
                r = (Y - m[M] - a[P] - d[P, C])[has]
                k2 = P[has] * NS + S[has]
                n2 = len(self.players) * NS
                e = (np.bincount(k2, W[has] * r, n2) / (np.bincount(k2, W[has], n2) + LAMBDA_E)).reshape(-1, NS)
        res = Y - m[M] - a[P] - d[P, C] - E()
        self.sigma = {c: float(np.sqrt(np.average(res[C == ci[c]] ** 2, weights=W[C == ci[c]]))) for c in CATS}
        self.a, self.d, self.e, self.pi, self.ci, self.si = a, d, e, pi, ci, si
        self.n_obs_all = collections.Counter(o[0] for o in obs)
        self.prior_a = prior_a or {}
        self.n_obs = collections.Counter()
        for o in obs:
            if o[1][0] == max(YEAR_W) and o[5] is not None:
                self.n_obs[o[0]] += 1
        return self

    def skill(self, uid, c, slot=None):
        i = self.pi.get(uid)
        if i is None:
            return self.prior_a.get(uid, -0.6) if getattr(self, 'prior_a', None) else -0.6  # unseen player
        v = self.a[i] + self.d[i, self.ci[c]]
        k = slot_key(slot) if slot else None
        if k in self.si:
            v += self.e[i, self.si[k]]
        return v

    def lineup(self, roster, c, k=4, slot=None):
        return sorted(roster, key=lambda u: -self.skill(u, c, slot))[:k]

    def map_p(self, ra, rb, c, n=6000, rng=np.random.default_rng(0), lineups=None, slot=None):
        la, lb = lineups if lineups else (self.lineup(ra, c, slot=slot), self.lineup(rb, c, slot=slot))
        s = self.sigma[c]
        sa = np.array([self.skill(u, c, slot) for u in la]); sb = np.array([self.skill(u, c, slot) for u in lb])
        ta = np.exp(sa[None, :] + rng.normal(0, s, (n, len(sa)))).sum(1)
        tb = np.exp(sb[None, :] + rng.normal(0, s, (n, len(sb)))).sum(1)
        return float((ta > tb).mean())


def active_roster(team, year=None, before=None):
    """Players who played for the team in this year's lobbies (bracket or qualifiers)."""
    year = year or CURRENT_YEAR
    seen = collections.Counter()
    for line in open(f'{ROOT}/data/matches/{year}.jsonl'):
        x = json.loads(line)
        if before and x['start'] >= before:
            continue
        if team not in (x.get('team_a'), x.get('team_b')):
            continue
        qual = x.get('stage') == 'Qualifiers'
        side = None if qual else ('r' if (x['team_a'] == team) == (x['colour_a'] == 'red') else 'b')
        for g in x['games']:
            for uid, t, *_ in g['scores']:
                if qual or t == side:
                    seen[uid] += 1
    return [u for u, _ in seen.most_common()]


def pool_slots(stage, year=None):
    year = year or CURRENT_YEAR
    pools = json.load(open(f'{ROOT}/data/mappools/{year}.json'))['stages']
    return list(pools[stage].keys())


def bans_for(year, stage):
    """Bans per team from OWC rules: 2026 — 1 in groups, 2 from R16; 2023–25 — 1 until R16, 2 from QF."""
    early = {'Group stage', 'Round of 32'} if year >= 2026 else {'Group stage', 'Round of 32', 'Round of 16'}
    return 1 if stage in early else 2


def _logit(p):
    p = min(max(p, 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def simulate_match(model, ra, rb, slots, first_to, bans, n=4000, seed=1, ps=None):
    rng = random.Random(seed)
    cats = {s: cat_of(s) for s in slots}
    if ps is None:
        ps = {s: model.map_p(ra, rb, cats[s], slot=s) for s in slots}  # per slot (equal per mod unless SLOT_LEVEL)
    if PICK_BONUS:
        pa_pick = {s: 1 / (1 + math.exp(-(_logit(ps[s]) + PICK_BONUS))) for s in slots}
        pb_pick = {s: 1 / (1 + math.exp(-(_logit(ps[s]) - PICK_BONUS))) for s in slots}
    else:
        pa_pick = pb_pick = ps

    def choose(pool, a_picks):
        if not PICK_TEMP:
            return max(pool, key=lambda s: ps[s]) if a_picks else min(pool, key=lambda s: ps[s])
        v = [(ps[s] if a_picks else 1 - ps[s]) / PICK_TEMP for s in pool]
        mx = max(v); w = [math.exp(x - mx) for x in v]
        r = rng.random() * sum(w)
        for s, wi in zip(pool, w):
            r -= wi
            if r <= 0:
                return s
        return pool[-1]
    p = {c: float(np.mean([ps[s] for s in slots if cats[s] == c])) for c in set(cats.values())}
    tb = [s for s in slots if cats[s] == 'TB']
    scores = collections.Counter()
    wins = 0
    for _ in range(n):
        pool = [s for s in slots if cats[s] != 'TB']
        # bans: each team removes the map best for the opponent (alternating)
        turn = rng.random() < 0.5
        for _b in range(2 * bans):
            key = (lambda s: ps[s]) if turn else (lambda s: -ps[s])
            pool.remove(min(pool, key=key))  # A bans lowest-p-for-A map; B bans highest-p-for-A map
            turn = not turn
        sa = sb = 0
        turn = rng.random() < 0.5
        while sa < first_to and sb < first_to:
            if sa == sb == first_to - 1 or not pool:
                pa = ps[tb[0]] if tb else 0.5
            else:
                pick = choose(pool, turn)
                pool.remove(pick)
                pa = pa_pick[pick] if turn else pb_pick[pick]
                turn = not turn
            if rng.random() < pa:
                sa += 1
            else:
                sb += 1
        scores[(sa, sb)] += 1
        wins += sa > sb
    return wins / n, scores, p


def backtest():
    cut = '2026-11-28'
    model = Model().fit(load_obs(before=cut))
    ll = br = acc = nmaps = 0
    rows = []
    for line in open(f'{ROOT}/data/matches/2026.jsonl'):
        x = json.loads(line)
        if x['stage'] != 'Semifinals':
            continue
        a_red = x['colour_a'] == 'red'
        ra = active_roster(x['team_a'], before=cut); rb = active_roster(x['team_b'], before=cut)
        for g in x['games']:
            c = cat_of(g.get('slot'))
            if g.get('possible_warmup') or not c or not g.get('winner'):
                continue
            pa = model.map_p(ra, rb, c)
            ya = (g['winner'] == 'red') == a_red
            pa = min(max(pa, 0.02), 0.98)
            ll += -math.log(pa if ya else 1 - pa); br += (pa - ya) ** 2; acc += (pa > 0.5) == ya; nmaps += 1
        wp, sc, _ = simulate_match(model, ra, rb, pool_slots('Semifinals'), 6, 1)
        rows.append((x['team_a'], x['team_b'], x['maps_won_a'], x['maps_won_b'], wp, sc.most_common(1)[0][0]))
    print(f'map-level on SF ({nmaps} maps): accuracy {acc/nmaps:.3f}  brier {br/nmaps:.3f}  logloss {ll/nmaps:.3f}')
    for r in rows:
        print(f'  {r[0]} {r[2]}-{r[3]} {r[1]}   model P({r[0]})={r[4]:.2f} most likely {r[5]}')
    mb = sum((r[4] - (r[2] > r[3])) ** 2 for r in rows) / len(rows)
    print(f'match-level: correct {sum((r[4]>0.5)==(r[2]>r[3]) for r in rows)}/{len(rows)}  brier {mb:.3f}')


def predict(a, b, stage='Finals', first_to=7, bans=2, time=None):
    global OTHER_W
    ra, rb = active_roster(a), active_roster(b)
    # Ensemble (backtest 2023-26, 307 matches): mean of OWC-only model and model with non-OWC data.
    # Brier 0.133 vs 0.139/0.140 for either alone and 0.155 for seeding.
    global PP_PRIOR
    ow, pp = OTHER_W, PP_PRIOR
    OTHER_W, PP_PRIOR = 0.0, True  # OWC-only part uses the Huis met benen pp prior (map Brier P=0.99 vs without)
    m_owc = Model().fit(load_obs())
    PP_PRIOR = pp
    slots = pool_slots(stage)
    shift = 0.0
    if time and LOCAL_BETA:
        import local_time
        t = _ts(time)
        shift = LOCAL_BETA * (local_time.f(a, t) - local_time.f(b, t))
        print(f'  [local time: {a} {local_time.local_hour(a, t):.0f}h, {b} {local_time.local_hour(b, t):.0f}h → logit shift {shift:+.2f}]')

    def probs(m):
        return {s_: 1 / (1 + math.exp(-(_logit(m.map_p(ra, rb, cat_of(s_), slot=s_)) + shift))) for s_ in slots}
    wp_owc, sc_owc, p_owc = simulate_match(m_owc, ra, rb, slots, first_to, bans, ps=probs(m_owc))
    OTHER_W = ow
    model = Model().fit(load_obs())
    wp_all, sc, p = simulate_match(model, ra, rb, slots, first_to, bans, ps=probs(model))
    wp = (wp_owc + wp_all) / 2
    sc = sc + sc_owc
    p = {c: (p[c] + p_owc[c]) / 2 for c in p}
    print(f'  [ensemble parts: OWC-only {wp_owc:.3f}, with other tournaments {wp_all:.3f}]')
    bl = SEED_BLEND.get(stage, 0)
    if bl:
        seeds = {k: v.get('seed') for k, v in json.load(open(f'{ROOT}/data/tournaments/{CURRENT_YEAR}.json'))['teams'].items()}
        if seeds.get(a) and seeds.get(b):
            wp = (1 - bl) * wp + bl / (1 + math.exp(-0.12 * (seeds[b] - seeds[a])))
    print(f'{a} vs {b} — {stage}, FT{first_to}, {bans} bans each')
    for team, r in ((a, ra), (b, rb)):
        print(f'  {team} active roster:')
        for u in r:
            name = PLAYERS.get(str(u), {}).get('username', u)
            sk = ' '.join(f'{c}{model.skill(u, c):+.2f}' for c in CATS[:5])
            print(f'    {name:16} n2026={model.n_obs[u]:3}  {sk}')
    for c in CATS:
        la = [PLAYERS.get(str(u), {}).get('username', u) for u in model.lineup(ra, c)]
        lb = [PLAYERS.get(str(u), {}).get('username', u) for u in model.lineup(rb, c)]
        print(f'  {c}: P({a})={p[c]:.2f}   {a}: {", ".join(map(str, la))} | {b}: {", ".join(map(str, lb))}')
    print(f'  MATCH: P({a})={wp:.3f}')
    for (x, y), k in sc.most_common(6):
        print(f'    {x}-{y}: {k/sum(sc.values()):.3f}')


PLAYERS = json.load(open(f'{ROOT}/data/players.json'))
PLAYERS = PLAYERS.get('players', PLAYERS)

if __name__ == '__main__':
    if sys.argv[1] == 'backtest':
        backtest()
    else:
        args = sys.argv[2:]
        opts = {'stage': 'Finals', 'first_to': 7, 'bans': 2}
        pos = []
        i = 0
        while i < len(args):
            if args[i].startswith('--'):
                k = args[i][2:].replace('-', '_'); opts[k] = args[i + 1] if k in ('stage', 'time') else int(args[i + 1]); i += 2
            else:
                pos.append(args[i]); i += 1
        predict(pos[0], pos[1], **opts)
