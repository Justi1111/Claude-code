# Missing / uncertain data (fill in manually)

## Not obtainable here
- Pick'em / community predictions (pickem.hwc.hr and similar) - host not reachable/not parsed; no data in repo.
- Podium is an image on the wiki. Placements: Challonge `final_rank` (2019-2026; ties like 5th-6th) and official strings from the OWC 2023 info sheet history tab (`placement_history.json`, covers 2013-2023; used for 2018). 2024-2026 official placement strings and 2026 final results are not available (2026 finals pending).
- OWC 2018: no Challonge bracket linked on the wiki; no qualifier seeding table (2018-2021 wiki has no qualifier seed table, so `seed` is null there; `bracket_seed` from Challonge exists for 2019-2026).
- Qualifier lobbies: only OWC 2025 (64 of 65 teams; one team has no lobby link) and 2026 (67) publish qualifier mp links (included as stage 'Qualifiers', qualifier:true). 2018-2024 qualifiers have no mp links on the wiki; the 2023 info sheet only has aggregated qualifier results (%max, score per map) - not ingested. Per-player qualifier data for 2018-2024 is therefore missing.
- Google Sheets linked on the wiki (information/stats spreadsheets, weekly statistics, drive folders) are reachable via CSV export but were NOT ingested (match data already comes from lobbies); e.g. 2025 overall stats `1Ho40YG74D_GyVTaL5Orcwak2kt_fAoLAEih7SzlYb8s` (MVP counts) and info sheet `1QM6MUJzZFW-mtD7r1ExRBQOCjs2eWoOmWNDDG-n2PHE`. Drive folders (weekly statistics) and mappack downloads (packs.ppy.sh, drive/mediafire/mega) not fetched.
- Reddit: blocked. Liquipedia and other sites: not tried / blocked. Twitch/YouTube VODs: only URLs on the wiki, not stored.
- Challonge: the public site is blocked (403); bracket data came from the Challonge API via the proxy (1 request per bracket, cached). Group-stage brackets (OWC25_Groups, OWC26_Groups) are stored under `challonge` in tournaments/2025,2026 but are not joined to wiki matches reliably (their structure is a pseudo double-elim, `challonge_round` is only set for the main bracket). Wiki also lists https://challonge.com/OWC2025, /OWC25_Groups/groups, /OWC2026, /OWC26_Groups, /OWC_2019, /OWC_2020, /OWC_2021, /OWC_22, /OWC_2023, /OWC24.
- osu! API v2 unusable (no pp per score, no beatmap attributes beyond what lobbies embed). Star ratings are nomod `difficulty_rating`; DT/HR-adjusted star rating, BPM, length, CS/AR/OD are missing.
- 2026 is in progress: Finals (Chile-South Korea, Poland-Russian Federation, then 44/43b/3rd place etc., 5-6 Dec 2026) are in `upcoming[]` of tournaments/2026.json with no lobbies; placements for 2026 are not final; Challonge ranks are mostly null.
- Players: profile rank/pp is a snapshot at fetch time; restricted/deleted accounts have `profile: null`. Rosters list 8 players per team; who actually played which match is only known from lobbies.
- Wiki rosters before the event ends can differ from who actually played (subs); lobby-only players have `in_roster: false`.
- Warmups: flagged heuristically (`possible_warmup` = map not in the stage's mappool or played before the first pool map). Maps replayed after a restart/abort are not de-duplicated.
- Seeding: 2022-2026 from the qualifier tables (`seed`); 2018-2021 absent (use `bracket_seed` for 2019-2021 bracket seeding).
- Match `date` from the wiki is often null (older years); use the lobby `start`.


## 2026: wiki-vs-lobby score mismatches (5), undownloadable lobbies (0), guessed colour mapping (0)
- 122233316 Semifinals United States v Chile: wiki 6-0 - RESOLVED: leading in-pool game(s) treated as warmup (game flagged possible_warmup=true, warmup_inferred set)
- 122193973 Quarterfinals Norway v Thailand: wiki 6-3 - RESOLVED: leading in-pool game(s) treated as warmup (game flagged possible_warmup=true, warmup_inferred set)
- 122195939 Quarterfinals Chile v Canada: wiki 6-2 - RESOLVED: leading in-pool game(s) treated as warmup (game flagged possible_warmup=true, warmup_inferred set)
- 122199901 Quarterfinals Hong Kong v Taiwan: wiki 6-2 - RESOLVED: leading in-pool game(s) treated as warmup (game flagged possible_warmup=true, warmup_inferred set)
- 122200443 Quarterfinals Poland v Germany: wiki 6-1 - RESOLVED: leading in-pool game(s) treated as warmup (game flagged possible_warmup=true, warmup_inferred set)
- 122200933 Quarterfinals United States v United Kingdom: wiki 6-2 - RESOLVED: leading in-pool game(s) treated as warmup (game flagged possible_warmup=true, warmup_inferred set)
- 122168337 Round of 16 Chile v Norway: wiki 6-0 - RESOLVED: leading in-pool game(s) treated as warmup (game flagged possible_warmup=true, warmup_inferred set)
- 122199612 Quarterfinals Russian Federation v France: wiki 6-2 vs lobby 6-3 (9 games, 0 flagged warmup) - lobby has more decided maps than wiki: unexplained (replays/aborts/wiki typo)
- 122200129 Quarterfinals Brazil v Norway: wiki 6-3 vs lobby 7-3 (10 games, 0 flagged warmup) - lobby has more decided maps than wiki: unexplained (replays/aborts/wiki typo)
- 122096042 Group stage Saudi Arabia v Uruguay: wiki 5-3 vs lobby 4-4 (8 games, 0 flagged warmup) - lobby has more decided maps than wiki: unexplained (replays/aborts/wiki typo)
- 122128322 Group stage Austria v Philippines: wiki 5-0 vs lobby 3-2 (5 games, 0 flagged warmup) - lobby has more decided maps than wiki: unexplained (replays/aborts/wiki typo)
- 122135425 Group stage Brazil v Austria: wiki 5-4 vs lobby 7-2 (9 games, 0 flagged warmup) - lobby has more decided maps than wiki: unexplained (replays/aborts/wiki typo)

## 2025: wiki-vs-lobby score mismatches (4), undownloadable lobbies (0), guessed colour mapping (2)
- 120078716 Grand Finals United States v Poland: wiki 3-7 - RESOLVED: leading in-pool game(s) treated as warmup (game flagged possible_warmup=true, warmup_inferred set)
- 120015136 Finals Australia v Canada: wiki 7-3 - RESOLVED: leading in-pool game(s) treated as warmup (game flagged possible_warmup=true, warmup_inferred set)
- 119902659 Quarterfinals France v New Zealand: wiki 3-6 - RESOLVED: leading in-pool game(s) treated as warmup (game flagged possible_warmup=true, warmup_inferred set)
- 119844472 Round of 16 Austria v Singapore: wiki 5-1 - RESOLVED: map replayed/restarted; earlier result discarded (game flagged possible_warmup=true, warmup_inferred set)
- 119846741 Round of 16 Spain v Argentina: wiki 5-1 vs lobby 6-0 (6 games, 0 flagged warmup) - lobby has more decided maps than wiki: unexplained (replays/aborts/wiki typo)
- 119722602 Group stage Spain v Italy: wiki 5-0 vs lobby 4-1 (5 games, 0 flagged warmup) - lobby has more decided maps than wiki: unexplained (replays/aborts/wiki typo)
- 119760678 Group stage Vietnam v Denmark: wiki 5-3 vs lobby 5-4 (9 games, 0 flagged warmup) - lobby has more decided maps than wiki: unexplained (replays/aborts/wiki typo)
- 119780784 Group stage Austria v Thailand: wiki 5-3 vs lobby 6-2 (8 games, 0 flagged warmup) - lobby has more decided maps than wiki: unexplained (replays/aborts/wiki typo)
- 120077197: team colours guessed (likely showmatch/special lobby)
- 120020776: team colours guessed (likely showmatch/special lobby)

## 2024: wiki-vs-lobby score mismatches (1), undownloadable lobbies (0), guessed colour mapping (0)
- 116432947 Grand Finals South Korea v United States: wiki 7-4 vs lobby 6-6 (12 games, 0 flagged warmup) - lobby has more decided maps than wiki: unexplained (replays/aborts/wiki typo)

## 2023: wiki-vs-lobby score mismatches (0), undownloadable lobbies (0), guessed colour mapping (0)
- 111534249 Grand Finals Australia v United States: wiki 1-7 - RESOLVED: leading in-pool game(s) treated as warmup (game flagged possible_warmup=true, warmup_inferred set)

## 2022: wiki-vs-lobby score mismatches (3), undownloadable lobbies (0), guessed colour mapping (0)
- 104901410 Quarterfinals Indonesia v Brazil: wiki 6-4 - RESOLVED: map replayed/restarted; earlier result discarded (game flagged possible_warmup=true, warmup_inferred set)
- 104615259 Round of 32 Norway v United Kingdom: wiki 2-5 - RESOLVED: leading in-pool game(s) treated as warmup (game flagged possible_warmup=true, warmup_inferred set)
- 105308638 Grand Finals United States v South Korea: wiki 7-4 vs lobby 7-5 (12 games, 0 flagged warmup) - lobby has more decided maps than wiki: unexplained (replays/aborts/wiki typo)
- 105014920 Semifinals Romania v China: wiki 0--1 vs lobby 3-6 (9 games, 0 flagged warmup) - wiki score invalid
- 105041241 Semifinals China v Russian Federation: wiki 0-0 vs lobby 6-5 (11 games, 0 flagged warmup) - wiki score invalid

## 2021: wiki-vs-lobby score mismatches (1), undownloadable lobbies (0), guessed colour mapping (0)
- 94572116 Grand Finals United States v Germany: wiki 7-5 - RESOLVED: leading in-pool game(s) treated as warmup (game flagged possible_warmup=true, warmup_inferred set)
- 93254527 Round of 16 Canada v Taiwan: wiki 5-2 - RESOLVED: leading in-pool game(s) treated as warmup (game flagged possible_warmup=true, warmup_inferred set)
- 94267511 Finals United States v Germany: wiki 7-6 vs lobby 6-7 (13 games, 0 flagged warmup) - lobby has more decided maps than wiki: unexplained (replays/aborts/wiki typo)

## 2020: wiki-vs-lobby score mismatches (0), undownloadable lobbies (0), guessed colour mapping (0)

## 2019: wiki-vs-lobby score mismatches (1), undownloadable lobbies (0), guessed colour mapping (0)
- 57155016 Finals week 2 United States v South Korea: wiki 7-0 - RESOLVED: leading in-pool game(s) treated as warmup (game flagged possible_warmup=true, warmup_inferred set)
- 56634054 Quarterfinals China v Sweden: wiki 6-1 vs lobby 4-3 (9 games, 2 flagged warmup) - lobby has more decided maps than wiki: unexplained (replays/aborts/wiki typo)

## 2018: wiki-vs-lobby score mismatches (6), undownloadable lobbies (0), guessed colour mapping (0)
- 47967031 Finals week 1 Russian Federation v Canada: wiki 7-5 vs lobby 6-6 (14 games, 2 flagged warmup) - lobby has more decided maps than wiki: unexplained (replays/aborts/wiki typo)
- 47795151 Semifinals Hong Kong v Taiwan: wiki 3-7 vs lobby 3-6 (12 games, 3 flagged warmup) - lobby has fewer maps than wiki total: forfeit/defaults/missing games or wiki typo
- 47799551 Semifinals South Korea v Brazil: wiki 4-7 vs lobby 3-7 (13 games, 3 flagged warmup) - lobby has fewer maps than wiki total: forfeit/defaults/missing games or wiki typo
- 47822484 Semifinals Japan v United States: wiki 2-7 vs lobby 2-6 (11 games, 3 flagged warmup) - lobby has fewer maps than wiki total: forfeit/defaults/missing games or wiki typo
- 47830929 Semifinals Taiwan v Russian Federation: wiki 2-7 vs lobby 2-6 (11 games, 3 flagged warmup) - lobby has fewer maps than wiki total: forfeit/defaults/missing games or wiki typo
- 47336601 Group stage Romania v Denmark: wiki 2-5 vs lobby 1-6 (9 games, 2 flagged warmup) - lobby has more decided maps than wiki: unexplained (replays/aborts/wiki typo)

## Other tournaments (data/other/)
Collected 44 tournaments / 2715 lobbies / 22788 games (25 earlier + 19 top-level online ones, see `data/other/index.json`). Not collected or incomplete:
- **Corsace Open**: collected via the open.corsace.io JSON API (`/api/stage/<id>/matchups`): **2023 and 2024 editions only** (corsace-open-2023: 119 lobbies, corsace-open-2024: 85 lobbies, online stable, no mappool -> slots inferred). The API has no 2025/2026 edition (the tournament endpoint returns 2024 for any later year; the forum has no 2025/2026 thread) - the series appears to have ended with 2024. **Corsace Closed** has no API/list entry; only Corsace Closed 2024 exists (sheet-based, collected, bracket only: 29 lobbies, qualifiers not linked). Corsace Open mappools (slots) would need the tournament sheet/pool pages (not public).
- **COE x Yuki Aim 1v1 2024 / 2025 / 2026** (LAN at cavoe's osu! event, Brabanthallen, 's-Hertogenbosch; 34-46 OWC players on the pages): played in osu!lazer on LAN, wiki "Match link" column is a placeholder (`#1`), no mp ids anywhere. Only the results from the wiki exist (no scores). User could provide any lazer match/score exports.
- **Moscow osu! Event 2024 / 2025** (LAN, top Russian players, forum t/1936170, t/2106195), **Other LAN events** (osu! AtLANta, Colorado LAN Duels, Oklahoma LAN, EPIC UK LAN, Sidi's Winter Invitational II, YuniCup Austria, Bingsu SG, Circles in Seoul, osu! Argentina LAN, ...): schedules in sheets/Challonge have no mp ids or few OWC players. Collected only those with mp ids and OWC players: KEL LAN 3, Sidi's Winter Invitational (2024), Sweden LAN 2026, Kinguin 2v2. osu! AtLANta '26 and Sidi's Winter Invitational II were collected but dropped (0 OWC players). Challonge was NOT used (0 requests).
- **Cope Cup 3 / 3.5** (4v4; 16-18 top players on the sheets): even the xlsx export has no mp links. (old note:) (4v4 invitational "world cup", t/2013876): schedule sheet has results but no mp ids. **SMST Invitationals 3**: only the final week's sheet is public (31 lobbies, 2 OWC players) - dropped. **RMoT Invitational #22-24** (rank-limited 20k-72k, sheet without mp ids), **EZ World Cup 2024-26**, **Newcomers WC** (rank/gimmick-restricted) - skipped.
- Aus/NZ osu!standard Tournament 11/12, UK Community Cup 13 (no lobbies on its wiki page yet), 3 Digit World Cup 2024 (no wiki page), 4WC 2026 / 3WC 2024: no data found. OFFC (FumoFumo Cup, Chinese, ~1 OWC player) skipped. mania/taiko/catch tournaments skipped by design.
- Qualifier stages of wiki-based tournaments (RESC, 3WC, 4WC, Donut, NDC, FDC, ...) have no mp links on the wiki -> no qualifier lobbies; only bracket lobbies are included.
- **Failed lobbies**: Kinguin Esports Lounge 2v2 (2024): 11 of 27 listed lobby ids are not downloadable (404/deleted); all other tournaments 0 failed.
- Sheet-based tournaments (Corsace Closed has a pool; KEL LAN 3, Sidi, Sweden LAN, Kinguin, KEL Online) have `slot_inferred` for most games (pool not parsed) and no per-stage wiki scores; warmups are not flagged (`possible_warmup: null`) for them.
- Wiki score mismatches (`score_matches_wiki: false`, ~5-15% of lobbies, many in NDC): lobby has one extra decided map (restart/replay/forfeit); the heuristic that drops leading/duplicate maps is applied first (`warmup_inferred`). Rank-restricted national-team tournaments (3WC #100-999, 4WC #1,000-9,999, Donut Cup <= #1,000 BWS, WGMRT, OMT, NDC/OIT national) were kept because many OWC players appear.
- Not obtained: pp / star-rating adjusted values, lobbies played in lazer outside mp, Corsace/other private Discord-only data.

### Top-level online tournaments search (2026-11-30, see `data/other/index.json` fields `online_stable`, `top_players_seen`)
- **mrekk Grandmaster Cup**: only one edition exists (Oct 2023, forum t/1813319; no 2024-26 edition on forum/wiki). Collected as `mgc-2023` (bracket only, 28 lobbies); the qualifier lobby list is an IMPORTRANGE from a private sheet (1H2jmfzOKIR7TZPTHtQ7ZPF5a10G9SoHFzhzqBl1TMv8) -> qualifier lobbies (~45 of the top players) not obtainable; user could provide that sheet/mp links.
- **The Perennial**: editions 2021, 2022, 2024 (no 2023, none found for 2025/2026). 2024 collected (online stable, 4v4).
- **Interstellar Challengers** (2026, 1v1-in-teams "2v2" format, online stable): collected (`interstellar-challengers-2026`). `osu!Challengers` (t/2142656) is a daily-challenge style event, not a tournament.
- **COE / YEAST (YokesPai's Extravagant Accuracy Sightread Tournament 1-3)**: COE x Yuki Aim 1v1 2024/2025/2026 are LAN + lazer (see above); YEAST sheets have no mp links. Not collected.
- Found but not collected: Aim Cup 4/5 (relax, STD RX), The Roundtable Open 2025/2026 (LAN), Rubber Royale LAN, Sidi's Winter Invitational II (LAN), Aim Event 5 (19 top players on the sheet, no mp ids), Resurrection Cup (already collected), osu!Collegiate League 2025/2026 (university teams, 17-18 top players, 230-300 lobbies: not collected, low relevance), Lightin's Crystal Tide (19 lobbies), RMoT Invitational (rank-limited), Matcherino osu! Open #1/#2 (not checked in detail).

## Huis met benen (pp profiles)
- 12 of 1045 OWC players not in the Huis met benen database (ids in `data/hmb/missing.txt`).
- No per-beatmap aim/tap/reading difficulty endpoint exists; map character only via per-score pp of players.
