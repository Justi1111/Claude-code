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
PRIMARY LAYER (agreed with user): strength by mod category. Team and player map win rates / relative scores per
NM/HD/HR/DT/FM/TB, per year (current year weighted most), recomputed for the actual roster. Combine with pool
composition (maps per mod in this stage) and pick/ban logic (teams pick their strong mods, ban the opponent's;
observed pick order in lobbies shows real habits). Example: Russia strong on DT + many DT maps left after bans →
Russia's chances go up a bit.
SECOND LAYER (refinement, enable only if the prediction log shows it adds accuracy): the items below.
User insight: AR/OD/CS/BPM barely correlate with who plays a map better; aim/speed/tech/acc labels only
roughly. Skill is a continuous spectrum, not a list. So do NOT model maps by hand-picked features.
1. Latent factors (recommender-style): matrix player × map of relative performance (score vs lobby, e.g. z-score
   of log score within the game). Learn a 5–10 dim vector per player and per map (+ player overall strength,
   map noise). Similar players/maps emerge from who wins where.
2. Data volume: besides OWC, collect lobbies of other big osu!std tournaments (osu! wiki, last 2–3 years) where
   current OWC players appear — many more player × map observations.
3. Cold start for new pool maps:
   - public leaderboard scores of OWC players on that exact map (with mods if visible) — bonus only: many OWC
     maps are unranked at play time, especially osu!original customs (no leaderboard). Their `.osu` files are
     still downloadable (maps must be uploaded to be played in mp), and the mapper is a style signal;
   - early-round predictions (no in-round data yet) get lower confidence; update after each finished match;
   - pattern fingerprint from the public `.osu` file (jump distance/angle distributions, stream lengths/shape,
     rhythm complexity 1/3 1/6 changes, SV changes, object overlap) → learned mapping into the latent space,
     trained on past maps with known factors; also mapper identity;
   - within a round, every team plays the same pool: use earlier matches of the round as soon as they finish.
4. Per map: likely 4-player lineup → map win probability → simulate picks/bans → match win probability, score
   distribution. Overall strength + randomness dominate; mappool shifts picks/bans and close matches.
5. Human layer: user notes in `notes/` override the model (form, roster changes, map character).
6. Calibrate on `predictions/` log; report uncertainty honestly.

## Model
`python3 scripts/model.py predict "Team A" "Team B" --stage Finals --first-to 7 --bans 2` and
`python3 scripts/model.py backtest`. Skills are log-score offsets vs an average OWC player (+0.1 ≈ +10% score).
Production = ensemble mean(OWC-only + Huis met benen pp prior, with non-OWC) + slot-level skills (SLOT_LEVEL, λ=5; map Brier P=1.00) — see predictions/backtest.md (beats seeding, P=0.998). Evaluate changes with scripts/evaluate.py: tune on 2023–2025, confirm on 2026.
v4: + non-OWC tournaments weighted by field strength (OTHER_W 1.5, FIELD_WEIGHT, LAN_W 0.3, EZWC excluded). v2: recency τ=21 days, uses earlier matches of the same round, seed blend 0.3 in group stage (SEED_BLEND).
Local-time effect tested and rejected (confounded by region); --time is accepted but LOCAL_BETA = 0.
When predicting during a round, rerun after each finished match (in-round data improved backtest 70→72/88).
Known bias (2026): underrated Russia; check per-team "actual vs expected maps" form before finalizing.
Data bug: `placement` in tournaments/2026.json says "Lost in Semifinals" for teams still alive in lower bracket.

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
