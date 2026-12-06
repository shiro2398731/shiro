# Transition prior evaluation (2026-12-06)

Terms follow standard usage: pre-quential evaluation, top-1 accuracy, coverage,
top-k accuracy, behavior policy, ablation, McNemar test, Wilson interval.

## Protocol

- Model: interpolated transition model (Jelinek-Mercer; kappa=5).
- Stream: `data/state/l5_test_fixture.pkl`; no live edits.
- Prediction is made before the observed transition; the model is updated
  after it (pre-quential).
- Baselines: persistence (`next = current`), self-model point prediction.
- Conditions: natural policy; forced-LEAVE ablation; epsilon-greedy behavior
  policy (evaluation only).

## Results (5000 steps unless noted)

Natural policy:

| predictor | top-1 |
|---|---:|
| persistence | 0.9925 |
| self-model | 0.9842 |
| transition model | 0.9908 |
| mixture (λ=0.5) | 0.9917 |

Natural change rate was 0.0075 in 1200 steps; a 20k run still had only 9
observed changes. Transition model did not beat persistence overall.

Forced-LEAVE ablation:

| predictor | top-1 |
|---|---:|
| persistence | 0.1317 |
| self-model | 0.1233 |
| transition model | 0.9858 |
| mixture (λ=0.5) | 0.9867 |

Transition coverage 0.9958; top-5 0.9958 (no benefit beyond top-1).

Epsilon-greedy behavior policy (ε=0.1), 5 seeds:

- gate − persistence effect: +0.56, +18.08, +2.84, +24.92, +1.52 pp;
- McNemar p < 0.01 in each seed;
- effect magnitude tracked the observed change rate (218–1846 changes).

## Interpretation

- The transition model has high top-1 under forced-LEAVE and under
  epsilon-greedy behavior policies, where changes are frequent.
- In the natural policy, changes are too rare (0.075% in 1200 steps); overall
  top-1 is dominated by persistence and the transition prior does not beat it.
- The gate is calibrated (ECE=0.0088 at ε=0.1) but selective threshold 0.9
  reduced the effect to +0.1 pp (p=0.13).
- Therefore the positive effect is conditional on the behavior policy; it is
  not evidence of a natural-policy advantage.

## Status

Engineering: full suite 114/114 at the time of writing.
No change to `shiro` or `shiromo`. No forced use or reward shaping.
