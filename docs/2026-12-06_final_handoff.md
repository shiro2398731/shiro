# Final handoff: episodic-memory prediction (2026-12-06)

All terms are used in the standard AI/cognitive-science sense.

## Question

Does an episodic-memory transition prior improve next-state prediction over
the persistence and self-model baselines under pre-quential evaluation?

## Implementation

- `src/L5_cognition/transition_model.py`: interpolated transition model
  (Jelinek-Mercer backoff).
- `src/L5_cognition/change_gate.py`: online logistic regression for
  `P(change | features)`.
- `src/L5_cognition/stream.py`: optional transition prediction source
  (default off).
- Tools: `tools/transition_model_prequential.py`,
  `tools/change_gate_prequential.py`, `tools/synthetic_pomdp_memory.py`.

## Results

Natural policy:

| predictor | top-1 |
|---|---:|
| persistence | 0.9925 |
| self-model | 0.9842 |
| transition model | 0.9908 |
| mixture (lambda=0.5) | 0.9917 |

Natural change rate was 0.0075 in 1200 steps; a 20,000-step run still had
only 9 observed changes. The transition model did not beat persistence.

Forced-LEAVE ablation:

| predictor | top-1 |
|---|---:|
| persistence | 0.1317 |
| transition model | 0.9858 |
| mixture | 0.9867 |

This is an ablation, not natural behavior.

Epsilon-greedy behavior policy (epsilon=0.1), 13 seeds:

- mean effect 10.16 pp, SD 9.38, t-based 95% CI (4.49, 15.83);
- effect size correlates with observed change count r=0.9926;
- the advantage is explained by the change base rate, not a fixed natural
  gain; the effect range is outside the natural change-rate range.

Probability metrics (natural): transition Brier 0.0126/log-loss 0.0490 vs
persistence 0.0150/0.1036. Probability quality is better; top-1 is not.

Bayesian model averaging (persistence/self-model/transition; pre-quential):

- natural: final posterior [0.9996, 0.0, 0.0004]; BMA top-1 0.9925,
  equal to persistence; effect 0.0 pp.
- forced-LEAVE: final posterior [0.0, 0.0, 1.0]; BMA top-1 0.9867.
  The posterior chooses persistence under the natural policy; the transition
  model is not selected as useful there.

Successor representation (TD SR; alpha=0.1, gamma=0.9; pre-quential):
natural top-1 0.9908, below persistence 0.9925 (effect -0.17 pp);
forced-LEAVE 0.8375, below the transition model 0.9858. A different memory
mechanism did not change the natural-policy conclusion.

Controlled POMDP A (high change + observation aliasing; 20,000 transitions;
7,481 observed changes; not live):

| predictor | top-1 |
|---|---:|
| persistence | 0.6260 |
| first-order Markov self-model | 0.6256 |
| transition model | 0.6669 |
| TD SR | 0.3681 |
| episodic kNN | 0.6341 |

Transition conditional top-1 on changes 0.7705, Wilson 95% CI
(0.7608, 0.7799); self-model conditional top-1 0.0004, CI (0.0001, 0.0012).
Under A, B has enough changes for a conditional estimate; C shows the
transition model is better than SR/kNN on this task. The opposite ordering in
the natural-policy condition is a task/distribution difference, not evidence
that every memory mechanism helps.

## Limits

- The natural policy has too few changes for a conditional top-1 estimate.
- Forced-LEAVE and epsilon-greedy are behavior-policy evaluations.
- The optional Stream prediction source changed actions but lowered
  self_gain (0.8736 to 0.8124); it is not enabled.
- No evidence for a natural-policy gain.

## B: natural-policy transition collection

100 independent seeds x 200 steps from the same fixture (natural policy only,
no forced action): 20,000 transitions, 900 observed changes (4.5%).

Pre-quential:

| predictor | top-1 |
|---|---:|
| persistence | 0.9550 |
| first-order Markov self-model | 0.9648 |
| transition model | 0.9894 |

Conditional top-1 on changes: transition **0.8811**, Wilson 95% CI
(0.8583, 0.9007); self-model 0.3322, CI (0.3022, 0.3637). This is a positive
conditional result under natural-policy transitions, but the data come from
many independent initializations (mostly initial transients), not one long
stationary live run. It should not be reported as a live natural-policy gain.

Cross-seed validation (first 50 seeds train, last 50 seeds frozen test):

| predictor | top-1 | conditional top-1 |
|---|---:|---:|
| persistence | 0.9550 | 0.0 |
| self-model | 0.9650 | 0.3333 |
| transition | 0.9900 | 0.8889 |
| TD SR | 0.9550 | 0.2222 |
| episodic kNN | 0.9850 | 0.8889 |

Transition conditional CI (0.8565, 0.9147). Full pre-quential on all 100
seeds: transition 0.8811 vs kNN 0.8822, SR 0.2278. Learning curve on
conditional transition top-1: 0.8111 (10 seeds) to 0.8811 (100 seeds).

Out-of-sample validation on 100 new seeds (4101-4200; frozen train):

- transition top-1 0.9900, conditional 0.8889, Wilson CI (0.8667, 0.9078);
- kNN 0.9850 top-1, conditional 0.8889;
- SR 0.9550 top-1, conditional 0.2222;
- persistence 0.9550, conditional 0.0.

Long stationary natural trajectory (seed 4501, 20,000 steps):

- 9 observed changes, change rate 0.00045;
- transition conditional 0.3333, Wilson CI (0.1206, 0.6458);
- persistence top-1 0.9996; the stationary trajectory cannot estimate a
  conditional top-1. The multi-init result does not transfer to this setting.

Stream integration (optional, default off): transition, change gate, and
episodic kNN prediction sources were added and A/B tested. Transition lowered
self_gain (0.8736 to 0.8124); change gate lowered it (0.865 to 0.852); kNN
produced identical actions/self_gain (0.8088) and was not enabling a new
prediction. None was enabled by default.

Second-order transition model (context prev2/prev1/current, Jelinek-Mercer
backoff): frozen cross-seed conditional top-1 0.8889, identical to the
first-order model; full pre-quential 0.8867 vs 0.8850 (+0.17 pp), not a
material gain. No Stream integration.





## Verification

- Full suite: 114/114 at last run.
- Live: step guard and health checked; no change to shiro/shiromo.
- No forced recall, no reward shaping, no health/energy threshold criterion.

## Next options

A. Use a task/environment with frequent state changes.
B. Collect enough natural changes before fitting conditional models.
C. Move to a different memory mechanism.
