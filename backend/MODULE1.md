# Module 1: tyre stint pace

## Question
How will lap time change later in a stint, compared with its first three clean laps?

## Data
OpenF1, 2023 to 2025. 62 races, 50,569 scored laps, 24 circuit names.
Races with wet or intermediate tyres are excluded. See DATA.md.

## Method
Each race held out in turn. Inputs: laps since reference, tyre age, lap number, compound.

## Results (mean absolute error, seconds)
| Model | All | Hard | Medium | Soft |
|---|---|---|---|---|
| Boosted trees | 0.732 | 0.747 | 0.724 | 0.678 |
| Linear | 0.758 | 0.776 | 0.741 | 0.719 |
| No change | 0.797 | 0.834 | 0.768 | 0.686 |

About 8% better than no change. 80% range: -1.08 to +1.18 s, which held on 80% of unseen laps.

## By circuit (all seasons pooled)
Better than no change at 15 of 24, equal at Shanghai, worse at 8: Catalunya, Imola,
Interlagos, Mexico City, Sakhir, Spielberg, Yas Marina and Zandvoort.
Largest error: Monte Carlo (1.98).

## Limits
- Net pace change: fuel, wear, traffic and driver management are not separated.
- A held-out race can share its circuit with other seasons in training, and training
  includes later seasons. This is not a forecast of a new circuit or season.
- Compound names do not mean the same rubber at every event.
- The model was chosen on these same held-out races.