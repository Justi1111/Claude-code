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
