# Huis met benen skill profiles (pp.huismetbenen.nl, rework id 1 = live osu! pp)

Fetched 2026-11-30 by `scripts/collect_hmb.py` (`fetch` → raw cache in scratchpad, `build` → files below).
Public API, no auth:
- `https://api.pp.huismetbenen.nl/player/userdata/<user_id>/1` — weighted aim/tap/acc/reading/fl pp.
- `https://api.pp.huismetbenen.nl/player/scores/<user_id>/1/topranks` — per-score pp breakdown.
No per-beatmap difficulty breakdown endpoint exists.

Coverage: 1045 players (OWC 2023–2026 rosters + lobby-only), 1033 found, 12 missing (`missing.txt`);
680,958 scores. Per roster year found: 2026 519/520 · 2025 501/505 · 2024 498/506 · 2023 436/439.

Files
- `userdata.json`: {user_id: {name, country, pp, aim, tap, acc, reading, fl, bonus, fetched_at}}.
- `scores.jsonl.gz`: one line per player {"user_id", "scores": [[score_date, beatmap_id, mods, local_pp, aim_pp,
  tap_pp, acc_pp, reading_pp, speed_deviation, accuracy, bpm, star_rating, hit_length, count_normal,
  count_slider, ar, cs, od], ...]}.
- `finalists_userdata_2026-11-30.json`: raw userdata of the 2026 finalists (manual fetch).

Caveats: values are the CURRENT live pp algorithm applied to ranked plays — a ranked-play ceiling (mostly
ScoreV1 farm), not tournament ScoreV2 performance. `userdata.json` is a 2026-11-30 snapshot; a fair backtest
must rebuild profiles from scores with score_date before each match.
