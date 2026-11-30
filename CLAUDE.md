# OWC match prediction knowledge base

This repo is a knowledge base for predicting osu! World Cup (osu!standard) matches.
Claude is the predictor; the data here is its memory. Answer the user in Russian.

## Where things are
- `data/README.md` — schemas of all data files.
- `data/tournaments/<year>.json` — teams, placements, match results per year.
- `data/rosters/<year>.json` — team rosters (osu user ids).
- `data/matches/<year>.jsonl` — every map of every lobby with per-player scores and mappool slot.
- `data/mappools/<year>.json` — mappools by stage/slot.
- `data/players.json`, `data/teams_summary.json` — aggregates (mod-category win rates, head-to-head).
- `data/MISSING.md` — gaps the user may fill manually.
- `notes/` — hand-written knowledge: user-provided info, scouting notes, community predictions.
- `predictions/` — log of every prediction made and its actual result (for calibration).
- `scripts/` — collectors (stdlib Python). Refresh data with them; don't hand-edit generated files.

## Data collection
- Bulk collection is cheap work: delegate it to a Sonnet subagent, not the main model.
- Public osu.ppy.sh pages work (wiki; `community/matches/<id>` with `Accept: application/json`).
- osu! API v2 calls fail in the cloud env: the proxy injects the saved Basic credential over the Bearer token.
- Anything unobtainable → `data/MISSING.md` and ask the user.

## Analysis depth (user requirement)
Predictions must come from deep analysis, not team rank alone: who plays for the team, where each player is
strong/weak, which mods/skillsets the team wins or loses, how they match up against this specific opponent,
and how this stage's mappool fits both rosters. Always show the reasoning chain.

## Mappool modeling
1. Map profile: star rating, AR/OD/CS/BPM/length (after mod), aim vs speed vs tech/accuracy/reading/consistency
   character; showcase/mappooler labels when available.
2. Player skill profile: tournament results normalized per map (relative to the lobby, e.g. z-score or score / map
   median) regressed on map features → per-player strengths (fast DT streams, HR aim, low-AR reading, tech, acc...).
   Profile top plays add a ceiling signal.
3. Similar maps: for a pool map find the most similar past tournament maps; check how current players did on them.
4. Per map: likely 4-player lineup (best by mod) → map win probability → simulate picks/bans (each side bans the
   opponent's strongest maps, picks its own) → match win probability and score distribution.
5. Human layer: user notes (`notes/`) about form, roster changes, map character override statistics.
6. Calibrate on `predictions/` log; adjust weights where predictions miss.

## How to predict a match (team A vs team B)
1. Rosters: who is actually playing this year (rosters file + notes). Weight the top 4–6 players; OWC is 4v4.
2. Current form: this year's matches > last year > older. Recency matters more than history.
3. Mappool fit: per-mod-category map win rates (NM/HD/HR/DT/FM) and player per-slot averages vs this stage's pool.
   Picks/bans: each team bans the opponent's strongest category; model remaining maps.
4. Map win probability per slot → simulate best-of-N (first to N with TB) → match win probability and most likely score.
5. Adjust for: roster changes, known player absences/timezone, upset history, notes from the user.
6. Output: winner, win probability, most likely score, 2–3 key reasons, confidence.
7. Log every prediction in `predictions/<year>.md` (date, stage, prediction, probability); fill in the actual
   result later and track Brier score / accuracy to recalibrate.
