# OWC 2026 — observations (user + data)

## Russian Federation
- User (watched live, 2026-11-29): Russia "played really well this year"; the TB win vs Canada shocked everyone;
  Chicony cried on stream for ~40 min afterwards (emotional high going into Finals week).
- Data, SF lower vs Canada (6-5): led 3-0 → 4-1 → 5-3, Canada came back to 5-5, Russia won TB (katagiri – Kyuukou)
  by +4.0% (1,247,081 vs 1,197,108). TB top scorers: Welter 375k, desuqe 353k; Chicony 273k.
  Biggest map: DT3 Stark Raving Mad +44% — DT is Russia's best mod (consistent with model).
  Canada won the HD and FM1 maps by big margins (HD3 −33.5%, FM1 −24.7%) → Russia's weak spots: HD/FM.
- Model underrated Russia in 3 of 6 playoff misses; Russia +3.5 maps above model expectation in SF week.

## Poland
- User (2026-11-30): MALISZEWSKI is probably the #2 tournament player in the world after mrekk; Ivaxa is playing
  and is also very strong.
- Data agrees: model 2026 ranking (min 15 maps) — #1 mrekk +0.78, #2 MALISZEWSKI +0.76, then a big gap to
  #3 ASecretBox/Gonzah +0.60; Ivaxa #6 (+0.55). Russia's best, Chicony, is #9 (+0.54).
- User (2026-11-30): Chicony said on stream that Russia has little chance vs MALISZEWSKI — they expect to take
  some maps but will play for a good team result rather than to win. User agrees Russia's chances are low.
  Effect is ambiguous (less pressure vs. lower intensity); nudged POL 0.75 → 0.77.

## South Korea — [Karcher] (user_id 11443437)
- Profile (user link 2026-11-30): [Karcher], KR, global #39 (peak #15), 21,044 pp, BN; previous names Oo_Karcher_oO, mx10001.
- Played OWC for Korea 2020–2025 (40 maps in 2025). NOT in the 2026 roster, 0 maps in 2026.
- In 2026 he mapped two Finals pool maps: NM2 "Dreamin' attraction!!" and HR1 "Kirameki Inokori Daisensou"
  → likely a mappool contributor this year (probably why he is not playing; rule not verified).
- Model skill (from 2023–2025 data): +0.55…+0.64 — would be Korea's best player by the numbers. Korea 2026 is
  without him; the reddit post's "core of Tuna, Karcher, Amamya Kokoro" was wrong on Karcher.
- hyeok = **Suyung_** (user_id 8472976, user link 2026-11-30): global #134 (peak #79), KR flag now; played OWC for
  Philippines 2020/2021/2023, Korea 2024 and 2026 (not 2025). 2026: 47 maps, Korea's #1–2 player in the model
  (+0.70…+0.75 with v4 data). The reddit "if hyeok comes back → top 4" condition is TRUE. (Not the same as Suyong_.)
- Amamya Kokoro = **NeliNyan** (user_id 2511839): global #234; Korea 2020, 2022–2026; 2026: 44 maps, +0.55…+0.72
  (best on HD).
- User (2026-11-30): "Ivaxa will dominate" the Finals DT3 (DJ SHARPNEL – Over the Fullereneshift, ~300 BPM).
  Model disagrees (Ivaxa DT3 +0.76, 10th among finalists) but has little data: Ivaxa = global #3 (peak #2,
  30,165 pp) yet only ~40 OWC maps, 1–4 per slot (DT3 n=3). In non-OWC tournaments his DT is +0.26 vs lobby
  (n=32). Likely underrated by the model where tournament data is thin → argument for a rank/pp prior.
- Verified from Ivaxa's public top-50 plays (osu.ppy.sh/users/15406985/scores/best, works without API v2):
  50/50 are DT, median effective BPM 348, many 375–405 BPM plays (The Violation 405, MEGALOMANIA 405,
  Sweets Holic 405, Anemone 384). User: his strength is short streams at extreme speed. Chicony (on stream)
  also says Ivaxa will clear DT3. → Override model on DT3: Poland strong favourite there; Russia's best map gone.
  POL vs RUS adjusted 0.79 → 0.82.
- User correction: BPM in top plays is misleading — Sweets Holic etc. are "aim slop" (1/2 jumps ≈ 200 BPM
  streams in difficulty); The Violation is real 400 BPM bursts. Ivaxa = short bursts at extreme speed is his
  strength; long streams (stamina) he reportedly can't control well. → good on burst-speed maps like Finals DT3,
  not necessarily on stamina maps (DT2 = speed + stamina, NM2 = stamina/streams).
  General lesson (matches user's earlier point): raw BPM ≠ speed difficulty; need note density/pattern (1/2 vs
  1/4, burst length) — only available from .osu files, not from top-play metadata.

## Skill profiles from Huis met benen (pp.huismetbenen.nl, live rework, 2026-11-30)
API (public, no auth): `https://api.pp.huismetbenen.nl/player/userdata/<user_id>/1` (weighted aim/tap/acc/
reading pp), `/player/scores/<user_id>/1/topranks` (per-score aim/tap/acc/reading pp, speed_deviation, beatmap
bpm/ar/cs/length/objects, score_date). Raw finalists data: data/hmb/finalists_userdata_2026-11-30.json.
- Highest tap share among finalists: Ivaxa 41% (and 30k pp → largest absolute tap pp), killer2007 39%,
  superi0r 39%, Rafis 34%, Chicony 33%, Zyntex 32%. The Violation (Ivaxa): 1791 pp = aim 460 / tap 1153.
- South Korea: all ≤30% tap (aim-heavy roster) → consistent with Chile's only edge being DT.
- TTv_UFO (USA): reading 21% — highest reading share in the Finals.
Caveat: pp profile = ceiling on ranked maps (mostly ScoreV1 farm), not tournament ScoreV2 performance. Current
snapshot only — a fair backtest needs profiles rebuilt from scores dated before each match (score_date exists).
- User (2026-11-30): rektygon is very strong but doesn't farm pp. Data agrees: among the top-60 tournament players
  (model skill, ≥60 maps), rektygon is #7 by tournament skill but #24 by pp (19.5k). Similar "tournament > pp"
  players: worst hr player, fragranceofpage, criller, Suyung_, tekkito, Allegrissimo, decaten, Pezz. Opposite
  (pp ≫ tournament): NINERIK, Zylice, milosz, Kamensh1k. → pp is a weak proxy; tournament data dominates when
  available (consistent with the pp prior helping only the OWC-only model).
- User (2026-12-06), before lower final USA–Poland: "100% sure USA wins; USA too strong, Poland has few chances".
  Model 0.671 USA; logged prediction USA 0.65. Track user vs model on this one.

## Grand Finals pool (showcase 2026-12-06; GF weekend 12–13 Dec)
NM: Helblinde – Grief & Malice · Kneel Before The Death – I Am The One · Jane Remover – Psychoboost ·
Cattle Decapitation – With All Disrespect · K4Y5 – soyosoyo. HD: Hatsune Miku no Shoushitsu (funny, fooders) ·
suzumu – Shinzou Connect · **HD3 nuphory – absolute [non-negative infinity] (Megafan)** — user: "insane banger".
HR: You're Better Off Alive · Battle – a3 · XenjeS – Odyssi-S (0ppInOsu, nooj). DT: Euphorium · Industrial
Nation · goreshit – there are no angels here. · KOTOKO – resolution of soul. FM: Reiwai Terrorism ·
rhythm-changer · FULL MOON · **yax03 – down**. TB: BilliumMoto & Silentroom – A Capriccio in Blue.
Reddit post check: "yax03 – Down" ✔ (as FM4, predicted NM3); "XenjeS mapped by nooj" ✔ (HR3 Odyssi-S, with
0ppInOsu); Cycle Hit DT2 ✘; xi/Dragonforce TB ✘ (BilliumMoto & Silentroom).
Lower-bracket final USA–Poland not played as of 2026-12-10 (GF weekend). mappools/2026.json lacks the GF pool
until the collector is rerun.
