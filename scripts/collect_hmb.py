#!/usr/bin/env python3
"""Collect Huis met benen (pp.huismetbenen.nl) live-pp skill data for all OWC players.
Raw responses cached outside the repo; resumable. Usage: collect_hmb.py fetch|build [--cache DIR]"""
import json, os, sys, time, gzip, glob, urllib.request, urllib.error
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = '/tmp/claude-0/-home-user-Claude-code/b828cefb-9740-51cf-9b46-8643aa3bccaa/scratchpad/raw/hmb'
BASE = 'https://api.pp.huismetbenen.nl/player/'
OUT = os.path.join(ROOT, 'data', 'hmb')
_last = [0.0]

def player_ids():
    order, seen, by_year = [], set(), {}
    for y in (2026, 2025, 2024, 2023):
        p = os.path.join(ROOT, 'data/rosters/%d.json' % y)
        ids = [pl['user_id'] for t in json.load(open(p))['teams'].values() for pl in t['players']]
        by_year[y] = ids
        for i in ids:
            if i not in seen: seen.add(i); order.append(i)
    lobby = []
    for y in (2026, 2025, 2024, 2023):
        for line in open(os.path.join(ROOT, 'data/matches/%d.jsonl' % y)):
            for g in json.loads(line).get('games', []):
                for s in g['scores']:
                    if s[0] not in seen: seen.add(s[0]); lobby.append(s[0])
    return order + lobby, by_year, set(order)

def get(url):
    delay = 5
    for attempt in range(7):
        wait = 1.1 - (time.time() - _last[0])
        if wait > 0: time.sleep(wait)
        _last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'owc-kb-collector'}), timeout=60) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code in (404, 400, 422): return e.code, b''
            if e.code != 429 and e.code < 500: return e.code, b''
        except Exception: pass
        time.sleep(delay); delay = min(delay * 2, 300)
    return None, b''

def fetch():
    os.makedirs(CACHE, exist_ok=True)
    ids, _, _ = player_ids()
    for n, uid in enumerate(ids):
        ud, sc = [os.path.join(CACHE, '%d.%s.json' % (uid, k)) for k in ('user', 'scores')]
        if os.path.exists(ud) and (os.path.exists(sc) or os.path.getsize(ud) == 0): continue
        st, body = get(BASE + 'userdata/%d/1' % uid)
        if st is None: continue
        ok = False
        try: ok = bool(json.loads(body).get('weighted_aim_pp') is not None)
        except Exception: pass
        if not ok:
            open(ud, 'wb').close(); continue
        st2, b2 = get(BASE + 'scores/%d/1/topranks' % uid)
        if st2 is None: continue
        open(sc, 'wb').write(b2); open(ud, 'wb').write(body)
        if n % 25 == 0: print(n, len(ids), flush=True)
    print('done', flush=True)

def r(x, d=1):
    return None if x is None else round(x, d)

def build():
    ids, by_year, rost = player_ids()
    users, missing, nsc = {}, [], 0
    os.makedirs(OUT, exist_ok=True)
    fetched = {}
    with gzip.open(os.path.join(OUT, 'scores.jsonl.gz'), 'wt') as f:
        for uid in ids:
            ud = os.path.join(CACHE, '%d.user.json' % uid)
            if not os.path.exists(ud): continue
            if os.path.getsize(ud) == 0: missing.append(uid); continue
            u = json.load(open(ud)); fetched[uid] = os.path.getmtime(ud)
            users[uid] = dict(name=u.get('name'), country=u.get('country'), pp=u.get('old_pp'), aim=u.get('weighted_aim_pp'),
                tap=u.get('weighted_tap_pp'), acc=u.get('weighted_acc_pp'), reading=u.get('weighted_reading_pp'),
                fl=u.get('weighted_fl_pp'), bonus=u.get('bonus_pp'),
                fetched_at=time.strftime('%Y-%m-%d', time.gmtime(fetched[uid])))
            try: sc = json.load(open(os.path.join(CACHE, '%d.scores.json' % uid)))
            except Exception: sc = []
            rows = []
            for s in sc:
                b, v = s.get('beatmap') or {}, s.get('values') or {}
                rows.append([(s.get('score_date') or '')[:10], b.get('id'), ''.join(m['acronym'] for m in s.get('mods') or []),
                    r(v.get('local_pp')), r(v.get('aim_pp')), r(v.get('tap_pp')), r(v.get('acc_pp')), r(v.get('reading_pp')),
                    r(v.get('speed_deviation'), 1), r(s.get('accuracy'), 4), r(b.get('bpm'), 1), r(b.get('star_rating'), 2),
                    b.get('hit_length'), b.get('count_normal'), b.get('count_slider'), r(b.get('ar'), 1), r(b.get('cs'), 1), r(b.get('od'), 1)])
            nsc += len(rows)
            f.write(json.dumps({'user_id': uid, 'scores': rows}, separators=(',', ':')) + '\n')
    json.dump(users, open(os.path.join(OUT, 'userdata.json'), 'w'), separators=(',', ':'))
    open(os.path.join(OUT, 'missing.txt'), 'w').write('\n'.join(map(str, missing)) + '\n')
    print('attempted', len(ids), 'found', len(users), 'missing', len(missing), 'scores', nsc)
    for y, l in by_year.items():
        l = set(l); print(y, 'roster', len(l), 'found', len(l & set(users)), 'missing', len(l & set(missing)))

if __name__ == '__main__':
    if '--cache' in sys.argv: CACHE = sys.argv[sys.argv.index('--cache') + 1]
    fetch() if sys.argv[1] == 'fetch' else build()
