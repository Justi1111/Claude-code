# Backtest OWC 2023–2026 (rolling origin)

`python3 scripts/evaluate.py run <config> 2023 2024 2025 2026` → `backtest/<config>.jsonl`;
`python3 scripts/evaluate.py report <config> [<other>]`. Each match predicted with data strictly before it
(fits cached per 6 h bucket), official rosters, FT per stage, 1 ban (FT≤6) / 2 bans (FT7). 307 matches, 2309 maps.

## Results (2026-11-30)
| Model | Match acc | Brier | Map acc | Map Brier |
|---|---|---|---|---|
| seed baseline | 79.2% | 0.1546 | — | — |
| v1 (OWC only, no recency) | 80.9% | 0.1411 | 65.6% | 0.2170 |
| v2 (+ recency, in-round, group seed blend) | — | 0.1394 | — | — |
| v4 (+ non-OWC tournaments, field-weighted) | 80.5% | 0.1399 | 65.9% | 0.2145 |
| **ensemble = mean(v2, v4)** | **81.8%** | **0.1334** | | |

Per year Brier (v4 / seed): 2023 0.135 / 0.160 · 2024 0.089 / 0.122 · 2025 0.181 / 0.176 · 2026 0.134 / 0.151.
Ensemble per year: 2023 0.131 · 2024 0.090 · 2025 0.164 · 2026 0.132.

Paired bootstrap (5000 resamples over matches, Brier difference):
- v4 vs seed: −0.0147 (95% CI −0.030…0.000), P(better) 0.975.
- ensemble vs seed: −0.0212 (CI −0.035…−0.008), P(better) 0.998 → **model beats seeding, significant**.
- ensemble vs v4: −0.0065 (CI −0.014…+0.001), P(better) 0.957.
- v4 vs v1: −0.0012 (CI −0.018…+0.015), P 0.56; v4 vs v2: +0.0005, P 0.48 → **non-OWC data: no proven gain alone**.
- group-stage seed blend: removing it is worse, +0.0044 (CI +0.001…+0.008), P 0.99 → keep.

By stage (Brier v4 / v1 / seed): non-OWC data helps cold starts (2023 R32/R16: 0.110 / 0.171 / 0.114) but hurt 2025
late KO (0.183 / 0.134 / 0.185). 2025 group stage is the weakest spot (model worse than seed: 0.204 vs 0.185).

Calibration (v4, favourite probability → actual win rate): 0.5–0.6: 69% (n58) · 0.6–0.7: 58% (n55) ·
0.7–0.8: 79% (n48) · 0.8–0.9: 88% (n59) · 0.9–1.0: 98% (n87). High-confidence predictions are well calibrated;
the 0.5–0.7 range is noisy. → Don't shade strong model favourites down without a concrete reason.

## Decisions
- Production prediction = ensemble mean(OWC-only, with-non-OWC) (implemented in `model.py predict`).
- Next candidates, to be tested with this harness on 2023–2025 and confirmed on 2026: real lineup selection,
  observed pick habits, per-player variance, rank/pp priors, latent map factors.

## Lineup prediction test (2026 playoffs, 656 team-maps)
Actual 4-player lineup vs predicted: top-4 by model skill 2.86/4 overlap (19% exact); past-habit frequency
(same team & mod, earlier 2026 matches) 2.85/4 (18%); mix 2.88/4 (19%). → Lineups are not predictable beyond
"best 4" from past habits; the remaining mismatch is effectively random per map. User's point confirmed:
a lineup-habit model would not help. Dropped from the plan.

## Slot-level skills (user idea: slot number ≈ skillset; NM1 jumps/bursts, NM2 stamina/streams, HR2 high CS…)
Player offset per pool slot on top of the mod offset (OWC slots only; non-OWC slot conventions differ).
| Config | Match Brier | Map Brier | Map acc | Map Brier tune 2023–25 | Map Brier 2026 (holdout) |
|---|---|---|---|---|---|
| v2 | 0.1394 | 0.2168 | 66.2% | 0.2148 | 0.2217 |
| v2 + slots λ=5 | 0.1388 | 0.2152 | 65.7% | 0.2130 | 0.2205 |
| v2 + slots λ=15 | 0.1395 | 0.2157 | 66.0% | 0.2137 | 0.2204 |
| v4 | 0.1399 | 0.2145 | 65.9% | 0.2118 | 0.2209 |
| **v4 + slots λ=5** | **0.1382** | **0.2123** | **66.9%** | **0.2097** | **0.2187** |
| v4 + slots λ=15 | 0.1394 | 0.2132 | 66.2% | 0.2107 | 0.2194 |
Ensemble match Brier: v2+v4 0.1334 → **slots λ=5: 0.1322**; λ=15: 0.1332.
Map-level paired bootstrap: v4+slots5 − v4 = −0.0021 (95% CI −0.0037…−0.0008), P(better) 1.00;
v2+slots5 − v2 = −0.0015 (CI −0.0033…+0.0002), P 0.96. Gain holds on the 2026 holdout → **adopted (λ=5)**.
Weaker shrinkage was better; λ<5 not yet tested.

## Huis met benen pp prior (time-aware)
Player skill/mod offsets shrink toward a prior learned from pp profile features (log weighted pp; aim/tap/acc/
reading shares) built only from scores dated before each match (scripts/hmb_prior.py).
| Config | Match acc | Match Brier | Map Brier | Map acc |
|---|---|---|---|---|
| v2_slot5 (OWC only) | 81.4% | 0.1388 | 0.2152 | 65.7% |
| v2_slot5 + pp prior | 82.4% | 0.1342 | 0.2124 | 66.4% |
| v4_slot5 (with non-OWC) | 80.5% | 0.1382 | 0.2123 | 66.9% |
| v4_slot5 + pp prior | 80.1% | 0.1377 | 0.2121 | 66.7% |
Maps paired bootstrap: v2+pp vs v2 −0.0028 (CI −0.0050…−0.0005), P 0.99; v4+pp vs v4 −0.0002, P 0.66.
→ pp profiles and non-OWC tournament data carry overlapping information (both fill in thin OWC history).
Ensembles (match Brier): v2_slot5+v4_slot5 0.1322 · **v2_slot5_pp+v4_slot5 0.1312 (adopted)** · all four 0.1314.
Adopted vs previous: −0.0010 (CI −0.0047…+0.0025), P 0.71 — not significant; adopted because the OWC-only
component is itself significantly better.

## Picks and bans (2026-11-30)
Rules from the OWC wiki: bans per team — 2023–25: 1 in Group stage/R32/R16, 2 from QF (ABBA); 2026: 1 in groups,
2 from R16. Picks alternate, roll winner chooses first picker. Implemented as `model.bans_for(year, stage)`.
Real pick behaviour (scripts/pick_analysis.py, 2256 picks 2023–26; picker inferred from alternation):
- mean rank of the picked map among available ones from the picker's view (model probabilities): 0.400;
  random-pick null with the same inference: 0.432; greedy model assumption: 0.0 → teams pick only slightly
  better than random by the model's measure.
- picking team wins its own pick 57.7% vs 53.0% model-expected → teams know which maps suit them (+4.7 pp).
Simulation variants (ensemble, stored per-slot probabilities, re-simulated): softmax pick temperature
{0, .05, .1, .2} × own-pick logit bonus {0, .15, .3}: match Brier 0.1310–0.1317 (all; tune 0.1327–0.1336;
2026 0.1259–0.1275) vs 0.1313 greedy with correct bans vs 0.1312 before the ban fix. → No measurable effect at
match level: the own-pick edge applies to both teams and largely cancels; picks shift single maps, not winners.
Decision: keep greedy picks, rule-based bans; record the +4.7 pp own-pick edge as a known effect.

## Local time (2026-11-30)
Team-maps 2023–26, actual − model-expected map win rate by the team's local hour at match start:
night 0–6 +6.7 pp (n=71, CI −4.2…+18.6) · morning 7–11 −4.5 pp (n=412, CI −8.8…−0.3) · afternoon 12–17 −1.7 pp
(n=1881) · evening 18–23 +2.0 pp (n=2254, CI −0.0…+3.9). → teams underperform in their morning, slightly
overperform in the evening (scripts/local_time.py; UTC offsets of the main population zone, November DST).
Logit shift β·(f(A) − f(B)) per map, f = −1 morning / +1 evening: ensemble match Brier
β=0: tune 0.1330 / 2026 0.1266 / all 0.1312 · β=0.05: 0.1313 / 0.1246 / 0.1294 · **β=0.1: 0.1309 / 0.1232 / 0.1287**
· β=0.2: 0.1328 / 0.1232 / 0.1300. β=0.1 vs 0: −0.0022 (CI −0.0064…+0.0021), P(better) 0.84; tuned on 2023–25,
gain holds on 2026. Adopted as LOCAL_BETA=0.1 (`model.py predict ... --time <UTC ISO>`); weak evidence.
**Reverted (same day):** by region the morning effect is Europe −11.6 pp (n=157), Americas −1.6 pp (n=165),
Asia/Oceania +2.5 pp (n=90) — not a general time-of-day effect (teams pick convenient slots; Europe's dip is
driven by a few teams, e.g. Germany 46 morning team-maps). Treated as confounding/noise; LOCAL_BETA = 0.
User's objection confirmed by the data.

## Out-of-sample: KEL Online Invitational (1v1, May–June 2026)
Recollected (was mislabelled 2025, bracket links missing): 44 lobbies, 28 bracket matches (xlsx hyperlinks).
`scripts/eval_other.py kel-online-invitational-2026` — each match predicted with data before it, production ensemble.
26 matches evaluated: model 21/26 (80.8%), Brier 0.175; baseline "higher pp wins" 15/24 (62.5%);
maps 63.1% (222). Misses: TTv_UFO–aknzx (model aknzx 82%), tekkito–alfiu (74%), misha awa–tekkito (75%),
TTv_UFO–NeliNyan (82%), FlyingTuna–mrekk Finals (mrekk 78%). 1v1 is noisier than 4v4 → model overconfident
there (Brier 0.175 vs 0.13 on OWC). Notable: Ivaxa lost 3–6 to rektygon in R16 (model rektygon 89%).
