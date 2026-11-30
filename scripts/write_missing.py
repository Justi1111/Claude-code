"""Generate data/MISSING.md from validation files + static knowledge of blocked sources."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, glob
from common import *
L=['# Missing / uncertain data (fill in manually)\n']
L.append('''## Not obtainable here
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
''')
for y in range(2026,2017,-1):
    f=wd(f'../data/_validation_{y}.json')
    if not os.path.exists(f): continue
    P=json.load(open(f)); mm=[p for p in P if 'wiki' in p and not p.get('resolved')]; res=[p for p in P if p.get('resolved')]; miss=[p for p in P if p.get('issue')=='lobby not downloadable']; guess=[p for p in P if p.get('issue','').startswith('colour')]
    L.append(f'\n## {y}: wiki-vs-lobby score mismatches ({len(mm)}), undownloadable lobbies ({len(miss)}), guessed colour mapping ({len(guess)})')
    for p in res: L.append(f"- {p['match_id']} {p['stage']} {p['teams']}: wiki {p['wiki']} - RESOLVED: {p['reason']} (game flagged possible_warmup=true, warmup_inferred set)")
    for p in mm: L.append(f"- {p['match_id']} {p['stage']} {p['teams']}: wiki {p['wiki']} vs lobby {p['lobby']} ({p['n_games']} games, {p['n_warmup']} flagged warmup) - {p.get('reason')}")
    for p in miss: L.append(f"- lobby {p['match_id']} could not be downloaded (or not fetched yet: qualifiers only for 2022-2026)" )
    for p in guess: L.append(f"- {p['match_id']}: team colours guessed (likely showmatch/special lobby)")
open(wd('MISSING.md'),'w').write('\n'.join(L)+'\n')
