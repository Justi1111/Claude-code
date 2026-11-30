"""How do teams actually pick? Reconstruct pickers from lobby order (picks alternate, TB excluded), using
pre-match model probabilities (data strictly before the match).

For each lobby: two hypotheses (team A or B picked first); choose the one where picks agree more with each team's
own advantage. Then report: (1) rank of each pick among the maps still available, from the picker's view
(0 = best for picker), vs. the random expectation; (2) picker's win rate on own picks vs model expectation.
"""
import json, sys, os, collections, random
sys.path.insert(0, os.path.dirname(__file__))
import model as M
import evaluate as E

M.SLOT_LEVEL, M.LAMBDA_E, M.OTHER_W, M.FIELD_WEIGHT, M.LAN_W = True, 5.0, 1.5, True, 0.3


def analyse(years):
    ranks, rand_ranks, own, null = [], [], [], []
    by_stage = collections.defaultdict(list)
    for year in years:
        M.set_year(year)
        base = M.load_obs(tau=0)
        L = [json.loads(l) for l in open(f'{M.ROOT}/data/matches/{year}.jsonl')]
        L = [x for x in L if x['stage'] not in ('Qualifiers',) and not x.get('showmatch') and x.get('team_b')]
        L.sort(key=lambda x: x['start'])
        cache = {}
        for x in L:
            try:
                slots = [s for s in M.pool_slots(x['stage'], year) if M.cat_of(s) != 'TB']
            except KeyError:
                continue
            games = [g for g in x['games'] if not g.get('possible_warmup') and g.get('slot') in slots and g.get('winner')]
            if len(games) < 4:
                continue
            cut = E.bucket(x['start'])
            if cut not in cache:
                cache.clear()
                cache[cut] = M.Model().fit(E.reweight(base, cut, year, 21), iters=20)
            m = cache[cut]
            a, b = x['team_a'], x['team_b']
            ra, rb = E.roster(year, a, cut), E.roster(year, b, cut)
            pA = {s: m.map_p(ra, rb, M.cat_of(s), n=800, slot=s) for s in slots}
            a_red = x['colour_a'] == 'red'
            seq = [(g['slot'], (g['winner'] == 'red') == a_red) for g in games]
            # remove replays of the same slot (keep last)
            seen, clean = set(), []
            for s, w in reversed(seq):
                if s not in seen:
                    seen.add(s); clean.append((s, w))
            seq = clean[::-1]

            def score(first_is_a):
                tot = 0
                for i, (s, _) in enumerate(seq):
                    picker_a = (i % 2 == 0) == first_is_a
                    tot += (pA[s] - 0.5) if picker_a else (0.5 - pA[s])
                return tot
            first_a = score(True) >= score(False)
            # null model: random picks of the same length, same inference
            rng = random.Random(x['match_id'])
            rseq = [(s, None) for s in rng.sample(slots, len(seq))]
            seq_bak, seq = seq, rseq
            rfirst = score(True) >= score(False)
            seq = seq_bak
            avail = list(slots)
            for i, (s, _) in enumerate(rseq):
                picker_a = (i % 2 == 0) == rfirst
                val = lambda t: pA[t] if picker_a else 1 - pA[t]
                order = sorted(avail, key=lambda t: -val(t))
                null.append(order.index(s) / max(len(order) - 1, 1)); avail.remove(s)
            avail = list(slots)
            for i, (s, won_a) in enumerate(seq):
                picker_a = (i % 2 == 0) == first_a
                val = lambda t: pA[t] if picker_a else 1 - pA[t]
                order = sorted(avail, key=lambda t: -val(t))
                r = order.index(s) / max(len(order) - 1, 1)
                ranks.append(r); rand_ranks.append(0.5)
                by_stage[x['stage']].append(r)
                own.append((val(s), won_a if picker_a else not won_a))
                avail.remove(s)
    n = len(ranks)
    print(f'picks analysed: {n}')
    print(f'mean normalized rank of pick among available maps (0 = best for picker, 0.5 = random): {sum(ranks)/n:.3f}')
    dist = collections.Counter(min(int(r * 5), 4) for r in ranks)
    print('rank quintiles (0 = top 20% best for picker):', {k: f'{v/n:.0%}' for k, v in sorted(dist.items())})
    exp = sum(p for p, _ in own) / len(own); act = sum(w for _, w in own) / len(own)
    print(f'picker win rate on own picks: actual {act:.3f} vs model expected {exp:.3f}')
    for st, v in by_stage.items():
        print(f'  {st:15} n={len(v):4} mean rank {sum(v)/len(v):.3f}')
    print(f'NULL (random picks, same inference): mean rank {sum(null)/len(null):.3f}')
    print('note: picker identity is inferred with the same model → mean rank is biased toward 0; '
          'compare with the null below.')
    return ranks


if __name__ == '__main__':
    analyse([int(y) for y in sys.argv[1:]] or [2023, 2024, 2025, 2026])
