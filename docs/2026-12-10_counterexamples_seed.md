# External counterexample set (references, not proof)

These are external cognitive phenomena used as boundary cases. They are
**not** validation of this framework: every case has `verified=False`.
Sources are external references; our class decomposition is a hypothesis.

| id | phenomenon | classes (hypothesis) | destination | failure mode | source |
|---|---|---|---|---|---|
| X1 | false memory / DRM lure | IV associate + VII retrieve + III reconstruct + V assign | language/action | reconstructed item attributed to original source | Roediger & McDermott (1995), DOI 10.1037/0278-7393.21.4.803 |
| X2 | confabulation | VI generate + V assign + VII retrieve | language | generated content marked as observed | Stanford Encyclopedia of Philosophy: Confabulation |
| X3 | perseveration | II maintain + I gate + IX meta | action | inhibition/monitoring fail to switch | Wikipedia: Perseveration (secondary) |
| X4 | cognitive overload | I gate + II maintain + IX meta | scheduler/workspace | priority collapse; items lost | Sweller (1988), DOI 10.1207/s15516709cog1202_4 |
| X5 | Zeigarnik / interrupted goal | IX meta + VII retrieve + VIII output | goal/action | wrong task resumed; unfinished goal leaks | Wikipedia: Zeigarnik effect (secondary) |

## Required fields (implemented)

`ExternalCase` requires:

- case_id
- phenomenon
- before_state
- trigger
- transition_classes
- structure
- destination
- failure_mode
- source

## What this does not prove

- The class decomposition is our hypothesis, not the source's taxonomy.
- No independent reviewer has confirmed these cases map onto the framework.
- `semantic_verified=False` remains for every matrix cell.
- Closure is not proven.
