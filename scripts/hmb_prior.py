"""Time-aware skill priors from Huis met benen per-score pp (data/hmb/scores.jsonl.gz).

profile(uid, before): weighted pp (0.95^i over top scores dated before `before`) for total/aim/tap/acc/reading.
Features: log total pp, and aim/tap/acc/reading shares. Prior means for the model's player skill (a) and
mod offsets (d) are learned by regressing fitted skills on these features over well-observed players, using
only data before the cutoff — no look-ahead.
"""
import gzip, json, math, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DATA = None


def _load():
    global _DATA
    if _DATA is None:
        _DATA = {}
        with gzip.open(f'{ROOT}/data/hmb/scores.jsonl.gz', 'rt') as f:
            for line in f:
                x = json.loads(line)
                s = x['scores']
                if not s:
                    continue
                dates = np.array([r[0] for r in s])
                vals = np.array([[r[3] or 0, r[4] or 0, r[5] or 0, r[6] or 0, r[7] or 0] for r in s], dtype=float)
                order = np.argsort(dates)
                _DATA[int(x['user_id'])] = (dates[order], vals[order])
    return _DATA


W = 0.95 ** np.arange(2000)


def features(before):
    """{uid: np.array([log_total, aim_share, tap_share, acc_share, read_share])} as of date `before` (YYYY-MM-DD...)."""
    d = _load()
    cut = before[:10]
    out = {}
    for uid, (dates, vals) in d.items():
        k = np.searchsorted(dates, cut)  # scores strictly before cut date
        if k < 20:
            continue
        v = vals[:k]
        order = np.argsort(-v[:, 0])
        v = v[order]
        w = W[:len(v)]
        tot = float(w @ v[:, 0])
        parts = w @ v[:, 1:]
        s = parts.sum()
        if tot <= 0 or s <= 0:
            continue
        out[uid] = np.concatenate([[math.log(tot)], parts / s])
    return out


def learn_priors(model, feats, min_obs=25):
    """Regress fitted skills on features. Returns (prior_a, prior_d) dicts uid -> value / array over CATS."""
    pl = [u for u in model.players if u in feats and model.n_obs_all.get(u, 0) >= min_obs]
    if len(pl) < 30:
        return {}, {}
    X = np.array([np.concatenate([[1.0], feats[u]]) for u in pl])
    ia = np.array([model.pi[u] for u in pl])
    ridge = 1e-2 * np.eye(X.shape[1])
    ca = np.linalg.solve(X.T @ X + ridge, X.T @ model.a[ia])
    cd = np.linalg.solve(X.T @ X + ridge, X.T @ model.d[ia])  # (features+1) x cats
    pa, pd = {}, {}
    for u, f in feats.items():
        x = np.concatenate([[1.0], f])
        pa[u] = float(x @ ca)
        pd[u] = x @ cd
    return pa, pd
