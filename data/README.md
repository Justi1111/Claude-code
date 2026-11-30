# OWC (osu! World Cup, standard) database

Built 2026-11-30 by `scripts/` from the public osu! wiki pages (`/wiki/en/Tournaments/OWC/<year>`), public match lobbies
(`/community/matches/<id>` JSON) and public profile pages. Years covered: 2018-2026 (2026 is in progress: Finals on 5-6 Dec 2026).
Rebuild: `python3 -I scripts/build_wiki.py; python3 -I scripts/fetch_lobbies.py [--qual]; python3 -I scripts/fetch_profiles.py; python3 -I scripts/build_matches.py; python3 -I scripts/build_aggregates.py` (raw downloads are cached outside the repo, in `$OWC_RAW`).

## Files
- `tournaments/<y>.json` - `{year, source, schedule[{event,when}], stages[chronological], stage_first_to{stage: maps needed to win}, teams{name:{code,seed,placement,last_stage}}, matches[], qualifier_lobbies[], groups{A..}, upcoming[]}`.
  `matches[]`: `match_id` (osu lobby id), `bracket_id` (wiki ID like 45, B1, 46a; null in old years), `stage`, `team_a/team_b` (country names), `code_a/code_b` (ISO-2), `score_a/score_b` (maps won, from wiki), `winner`, `date` (from wiki, often null; lobby `start` is authoritative), `showmatch` (true = exhibition, exclude from stats), `extra_lobby_ids`, `lobby_url`.
  `qualifier_lobbies[]`: `{team, seed, metrics{rating|%MAX, avg. score}, match_id}`. `placement`: derived (Champion / Runner-up = winner / loser of last non-showmatch match of the final stage; otherwise "Lost in <stage>"); official 3rd/4th are NOT on the wiki as text (podium is an image).
- `rosters/<y>.json` - `{teams{country:{country, code, captain(user_id), players[{user_id,username,captain}]}}}`. Captain = first (bold) member on the wiki.
- `mappools/<y>.json` - `{stages{stage:{slot:{beatmapset_id,beatmap_id,artist,title,mapper,version,stars?}}}}`; slots NM1.., HD1.., HR1.., DT1.., FM1.., TB. `stars` = difficulty_rating (nomod) seen in lobbies; absent if the map was never played.
- `matches/<y>.jsonl` - one lobby per line: `match_id, year, stage, name, start, end, lobby_complete, team_a, team_b, colour_a (red|blue), bracket_id, wiki_score_a/b, maps_won_a/b (from lobby, non-warmup), n_games, n_warmup, score_matches_wiki, showmatch, games[]`. Qualifier lobbies have `qualifier:true` and only `team_a`.
  `games[]`: `game_id, beatmap_id, beatmapset_id, artist, title, version, stars, start, mods (game-level), scoring, team_type, slot (pool slot or null), in_stage_pool, possible_warmup (true if map not in the stage's mappool or played before the first pool map; null if pool unknown), scores[], totals{red,blue}, winner (red|blue|null), winner_team`.
  `scores[]` rows: `[user_id, team(r|b|-), score, accuracy(0-1), max_combo, mods, passed(1|0)]`. Team totals sum scores of passing players.
- `players.json` - `{user_id:{user_id, username, country (roster code), years{year:{team,captain}}, in_roster, profile{global_rank,country_rank,pp,peak_rank,country_code,fetched_at}|null, stats{overall{maps,wins,win_rate,avg_score,avg_acc}, by_slot_type{NM,HD,HR,DT,FM,TB:{...}}}|null}}`. Stats are over non-warmup, non-showmatch bracket/group games in the lobbies (qualifiers excluded). Profile data is a snapshot (see `fetched_at`).
- `teams_summary.json` - per country code: `years, placements{year}, seed{year}, matches{w,l,win_rate}, maps{w,l,win_rate}` (from wiki scores, showmatches excluded), `by_year{year:{matches,maps}}`, `by_category{year:{NM..TB:{played,won,win_rate}}}` (from lobbies), `h2h{opponent_code:{matches,maps}}`.
- `_validation_<y>.json` - wiki-vs-lobby mismatches and lobbies that could not be downloaded (also summarised in `MISSING.md`).
- `MISSING.md` - what could not be obtained.
