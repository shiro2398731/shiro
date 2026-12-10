# External counterexample set (references, not proof)

These are external cognitive phenomena used as boundary cases. They are
**not** validation of this framework: every case has `verified=False`.
Sources are external references; our class decomposition is a hypothesis.

| id | phenomenon | before state | trigger | classes (hypothesis) | structure | destination | failure mode | source | source level |
|---|---|---|---|---|---|---|---|---|---|
| X1 | false memory / DRM lure | stored list + cue | cue activates related unseen items | III transform + IV associate + V assign + VII retrieve | similarity | language/action | reconstructed item attributed to original source | Roediger & McDermott (1995), DOI 10.1037/0278-7393.21.4.803 | primary |
| X2 | confabulation | gap in retrieved memory + social demand | pressure to answer | V assign + VI generate + VII retrieve | causal | language | generated content marked as observed | Stanford Encyclopedia of Philosophy: Confabulation | secondary_strong |
| X3 | perseveration | previously rewarded action | feedback says it is no longer appropriate | I gate + II maintain + IX meta | value | action | inhibition/monitoring fail to switch | Wikipedia: Perseveration | secondary_weak |
| X4 | cognitive overload | working memory near capacity | multiple demands arrive together | I gate + II maintain + IX meta | value | scheduler/workspace | priority collapse; items lost | Sweller (1988), DOI 10.1207/s15516709cog1202_4 | primary |
| X5 | Zeigarnik / interrupted goal | unfinished goal | interruption then later cue | VII retrieve + VIII output + IX meta | temporal | goal/action | wrong task resumed; unfinished goal leaks | Wikipedia: Zeigarnik effect | secondary_weak |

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
- source_level

## Evidence scope

- These are **class-level** references, not evidence for all 54 event×operator
  cells.
- The class decomposition is our hypothesis, not the source's taxonomy.
- No independent reviewer has confirmed these cases map onto the framework.
- `semantic_verified=False` remains for every matrix cell.
- Closure is not proven.
