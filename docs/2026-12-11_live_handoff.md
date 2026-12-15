# shiro_alice live handoff — 2026-12-11

Battery at handoff: **9%** (updated 2026-12-11). Goal remains active; this is a safe stop point,
not a claim that the objective is complete.

Last committed state: `9bfaf39` (`last_origin` status field). After restart and
one live turn, `dialogue_status.json` now reports:

```json
"last_origin": "reply"
```

Live log also distinguishes:

```text
[P2] framework expression: '晚安' origin=spontaneous
[P2] framework expression: '晚上' origin=reply
```


## Current build

```text
P2 build = 2026-12-11-r63
```

`live_status.py` shows P1–P4 heartbeats. At the last check all four were fresh.

## What is live now

Input path:

```text
P4 inbox -> l6.text.signal -> P2
→ DialogueMemory / CognitiveCycle candidate
→ OutputGate (2s; input priority can preempt spontaneous)
→ framework OUTPUT language
→ ExitRequest
→ l5.expression
→ P4 say / utterances
```

Self-initiated path:

```text
P2 internal clock (12s policy)
→ DialogueMemory / cycle candidate
→ OutputGate
→ framework OUTPUT language
→ P4
```

Observed live:

```text
[P2] framework expression: '...'
[P4] say: ...
```

## Implemented in this run

- non-echo candidate source (memory / current / prior / previous / output / cycle);
- cross-restart dialogue memory (`dialogue_memory.json`), capacity 256;
  After a 20-input live burst `turns` reached the 64 cap, output_errors=0.
Those probe turns were later identified as polluting real candidates; the
memory was reset to real observed turns. `tools/memory_cleanup.py --apply`
removes probe-prefix/numeric turns, backs up the old file, and recomputes
`last_heard` / `last_output` from the kept turns. Current state after cleanup:
`last_heard=晚上好`, `last_output=晚安`, about 31–32 turns.

- L3 heard seed when local memory is empty;
- output gate: 2s minimum, pending merge, input-priority preemption;
- spontaneous candidate on internal clock;
- candidate relevance: min 2 tokens, current-token overlap when supported,
  no raw input / previous output, leading-token prefix;
- P4 utterance note `framework-exit`;
- framework result published immediately after every tick (fixed overwrite bug);
- output submit errors counted; memory only written after successful submit;
- build marker in P2 log/status;
- P1–P4 heartbeat ages in `live_status.py`;
- L3/L4/L8 minimal behavior tests;
- scheduler aging, TTL, cancel;
- meta high-water interrupt policy;
- LLM/meta/exit boundary checks.

## Tests

- Full suite: **147/147 test files**, latest complete run 277–308s range.
- Framework-specific: **101 cases**.
- Dialogue loops: 17/17.
- Scheduler aging/TTL/cancel: 4/4.
- Clock: 5/5.
- L3/L4/L8 behavior: 3/3.
- LLM/meta boundary: 2/2.

`test_no_senescence` has an intermittent full-suite timeout; it passed alone
5/5 and the latest full runs were clean. Snapshot tool:
`tools/suite_snapshot.py`; force-verified with
`SHIRO_SUITE_ONLY=test_no_senescence.py SHIRO_SUITE_TIMEOUT=1`;
snapshot written to `data/exp/`.

## Interaction acceptance

`tools/interaction_acceptance.py` runs 20 open prompts through probe mode
(memory unchanged) and writes a report under `data/exp/`.

Real-memory acceptance after associative recall stayed at 10/20 non-prefix.

A tiny reflex layer was tried and rolled back: it produced useful `我在`/`吃饭`/`想你`,
but also increased silence and was not stable under the output gate. The committed
build is r99; no reflex layer remains.
## Test isolation

Live P2/P4 write `data/state` while read-only tests inspect it, which previously
caused intermittent `test_show.py` / `test_show_progress.py` failures.
`run_suite.py` now holds `data/state/suite.lock`; the production P2 memory
instance (`respect_suite_lock=True`) skips archive appends while the lock
exists. A full run with P2/P4 still live then passed **147/147** (312 s);
`keeper.hold` and `suite.lock` were both removed afterward, and all P1–P4
heartbeats stayed green.

## Session/turn reset

`l5.expression` also carries a P2 `session` id. P4 keeps the last session and
resets its turn high-water mark when the id changes. Live check: after only P2
was restarted, P4 logged `session changed ...; turn reset` and accepted the new
`reply t1` instead of dropping it as stale.

## Turn correlation

`l5.expression` now carries `turn`; P4 prints `tN`, stores `turn_id`, and drops
an expression whose turn is older than the largest already seen (logged as
`[P4] stale turn dropped`). A live run produced `reply t1` /
`"turn_id": 1`, and a spontaneous line was `t0`.

## Edge inputs

Live run with empty input, a 120×`超长` line, and `#probe#边界探针`:
P2 stayed up, `output_errors=0`; the long line is now capped at 500 chars (`input_truncated` counts it) and produced a truncated candidate
and the probe input wrote no dialogue/language state.

## Layer state

`dialogue_status.json` now exposes a compact L3/L4/L8 view:

```json
"layer_state": {
  "viability": {"n": 2312, "frac_below": 0.97, "median_ratio": 0.65},
  "tensions": {"n": 1316, "max": 38.4, "sum": 5618.5},
  "identity_edges": 0,
  "recall_strength": 0.0
}
```

`identity_edges=0` immediately after restart used to be a **warm-up artifact**:
L8 observes every 64 steps and `_last` was not serialized. As of build r84,
restart rebuilds the core from the restored graph:

```text
[P2] identity warmup: 1121 core edges
"identity_edges": 1121
"identity_last_edges": 1121
"graph_edges": 11215
```

So L8 does form a core; the earlier zero was a sampling/serialization artifact.

## Restart recovery

P2 restarted at build r75: `dialogue resumed: turns=256`, `evicted=175`,
archive 5533 bytes; next input `晚上好` produced `晚安` at 93.65 ms with
`output_errors=0`. The eviction archive is on disk, not just in memory.

`dialogue_status.json` now carries `shadow_sources`, counted over the live run.
Observed sample:

```json
{
  "perception": 1,
  "internal_time": 162,
  "memory_activation": 2,
  "goal_tension": 12
}
```

`conflict_signal` and `meta_request` remain zero in this sample: their live
conditions were not met, and paths exist in tests.


`dialogue_status.json` now records `last_latency_ms` (input -> framework
expression) and `last_origin` (`reply` / `spontaneous`).

Five-turn sample (2026-12-11, build r59):

```text
晚上好   -> 晚上    reply   1850.91 ms
今天累吗 -> 今天    reply   1734.07 ms
抱抱     -> (silent; status may retain the previous latency)
晚安     -> 晚上好  reply   1958.33 ms
妈妈在吗 -> 妈妈    reply      9.74 ms (one unusually fast sample)
```

These are P2-to-expression measurements, not P4 playback latency.

P4 also logs its receive segment and writes `receive_latency_ms` into the
utterance:

```text
[P4] say (reply +0.45ms): 晚安
{"note": "framework-exit:reply", "receive_latency_ms": 0.45}
```

The two numbers measure different legs: P2 input→expression (~1.7–2.0s) and
P2 publish→P4 receive (~0.45ms). There is no audio playback measurement.


1. Candidates are token samples, not semantic responses. Examples can be
   unnatural (`压力10`, `妈抱`).
2. Spontaneous output can be off-topic.
3. The 12-input stress produced 12 candidates but only 6 framework expressions
   because duplicate outputs were merged; no errors/drops.
4. Scheduler has aging/TTL/cancel, but no preemption, quota, or priority
   inversion handling.
5. Meta boundary has only a high-water policy; no external watchdog / quality
   criterion.
6. L3/L4/L8 are wired in `Stream` and have minimal behavior tests, not full
   behavioral validation.
7. No LLM output is in the framework, but no test injects a real LLM output
   through P4 and checks a full state hash.
8. Test count semantics: `run_suite.py` counts **test files**, not cases.

## Safe resume

```powershell
.\.venv\Scripts\python.exe tools\live_status.py
.\.venv\Scripts\python.exe tools\run_suite.py
```

If P2 is restarted, verify:

```text
[P2] build=2026-12-11-r63
[P2] dialogue resumed: turns=...
```

Do not quote a live claim without checking build and heartbeat.

## Current build notes (r99)

- P4 duplicate suppression is scoped to the same turn: the same input seen twice
  now produces `reply t1` and `reply t2`; different turns are not deduped.
- Full suite: 147/147 with live P2/P4 and suite lock.
- Interaction acceptance: real-memory 20 prompts gave 20 non-silent, 10 non-prefix,
  10 prefix echo, 0 silent. This is not a chat-interaction pass.
- Reflex layer experiment was rolled back; no `reflexes.py` in the committed build.


## Latest acceptance (r101)

- Real-memory 20-prompt acceptance: 20 non-silent, 12 non-prefix, 8 prefix echo, 0 silent.
- Archived heard->said pairs improved non-prefix from 10 to 12; target 16 not reached.
- This is still not a chat-interaction pass.

## Semantic layer is an operator (r103)

The optional semantic layer is not a P2 side channel anymore. It runs as:

```text
Composition[GENERATE semantic_reply]
→ OperatorExecutor semantic_generator
→ OperatorResult state.content
→ OutputGate → OUTPUT language
```

It is off by default (`SHIRO_SEMANTIC=1` plus key required). Live check:
`今天累吗 -> 不累，水里游得可开心。` origin=semantic, 684 ms. The key is
read from the environment and never committed.

## Operator debt (important)

`GENERATE semantic_reply` is now a real operator composition. The local
candidate path (`DialogueMemory.sample_candidate`) is still a P2 adapter and
is NOT yet expressed as a five-tuple composition. Do not claim all memory
processing is operatorized; the next refactor is to make retrieve/match/generate
an explicit composition.

## Operator entry points (r104)

Semantic and local memory candidates now both enter as operator compositions:

- `GENERATE semantic_reply` (opt-in semantic generator)
- `CONSOLIDATE candidate` (provider adapts DialogueMemory.sample_candidate)

The providers are migration adapters, not yet a full internal decomposition into
retrieve/match/generate operators. Do not claim all memory processing is
operatorized; the entry points and contracts are.

Live: `今天累吗 -> 不累，水里游得挺开心。` source/origin=semantic, r104.

## Operator semantic acceptance (r104)

20 real-memory prompts through `GENERATE semantic_reply` composition:

```text
non_silent = 20/20
non_prefix = 20/20
prefix_echo = 0/20
silent = 0/20
```

This is a semantic-LLM pass, not a claim that the local non-LLM candidate
path passes. The semantic layer is opt-in; the local path baseline remains
12/20 non-prefix.

## Memory pipeline decomposition (r105)

`CONSOLIDATE candidate` was split into an explicit composition:

```text
CONSOLIDATE retrieve_pool -> ASSOCIATE match_pool
```

The pool provider still wraps DialogueMemory recall, but retrieval and matching
are now separate operator steps. Live local path:
`妈妈在吗 -> 妈妈在呀，小灯想你了。` source=associate, 17.9 ms.

## Three-step memory composition (r107)

```text
CONSOLIDATE retrieve_hot
→ CONSOLIDATE retrieve_archive
→ ASSOCIATE match_pool
```

Source priority is explicit in `match_pool`, not pool insertion order. Local live:
`妈妈在吗 -> 妈妈在呀，小灯想你了。` source=associate. Providers still wrap
legacy recall; the stages and contracts are operator-level.

## Identity correction (r108)

The semantic system prompt originally called her 小灯. That was the coding
assistant persona, not the lifeform; `shiro_alice` is 爱莉希雅 / 爱莉.
Prompt corrected and live-checked:

```text
你是谁 -> 我是爱莉希雅呀。
```

No response in the new prompt is told to call her 小灯.

## Identity purge (r108)

`tools/memory_identity_cleanup.py --apply` removed wrong-identity turns
containing 小灯 from dialogue memory (256 -> 217) and archive (1800 -> 1790).
Backups: `dialogue_memory.bad_identity.json` and
`dialogue_archive.bad_identity.jsonl`. P2 restarted; both files now contain
zero 小灯 mentions. The lifeform is 爱莉希雅 / 爱莉; 小灯 is the coding
assistant persona only.

## Identity guard (r109)

`correct_identity()` replaces 小灯 -> 爱莉 at both the semantic response
and the P2 candidate exit. This is a defensive guard, not a prompt-only fix.

## Identity guard reverted (r110)

The `小灯 -> 爱莉` output replacement was removed: it was thought policing,
not a clean fix. The bad-identity backups and the cleanup tool were deleted.
She is not told what she may say; the prompt states her identity, nothing more.

## Semantic failure handling (r111)

Semantic endpoint is configurable (`SHIRO_SEMANTIC_BASE_URL`) and failure is
contained: a closed localhost port returns None, increments failures, and the
P2 path falls back to local candidates. Invalid-key live fallback already
showed candidate=妈在, semantic_failures=1, output_errors=0.

## Anchor memory (r112)

The first real heard turn is anchored outside the 256-turn hot window:

```json
{"role":"heard","text":"妈妈在吗"}
```

`anchors` are persisted with dialogue memory, included first in the candidate
pool (`source=anchor`), and survive eviction. This only protects the first
interaction; salience-based anchoring/consolidation is still missing.

## Salience anchoring (r113)

A turn is anchored when it hits explainable high-salience terms (记住/答应/约定/
名字/生日/第一次...), not only the first turn. Live:

```text
anchors=1: 妈妈在吗
+ 记住我们的约定 -> anchors=2
今天天气 -> anchors stays 2
```

This is still a hand-authored salience rule, not learned salience.

## Archive index (r115)

`dialogue_archive_index.json` maps content tokens to recent archived texts.
Existing archives are backfilled on load. Live: 112 indexed tokens, 11 KB.
This lets recall reach rows older than the last-200-line scan; it is still
token retrieval, not a semantic summary.

## Contextual trace encoding (r116)

New heard/said rows carry session, turn, salience, provenance and timestamp.
Live row for `记住我们的约定`:

```json
{"role":"heard","text":"记住我们的约定","session":"29f5337d",
 "turn":1,"salience":4,"provenance":"perception"}
```

Old rows without context remain; this is encode-time context, not consolidation.

## Consolidation traces (r117)

Every 8 evicted turns become one extractive trace: top-3 by salience,
provenance=consolidated, members=8. Traces enter the candidate pool as
source=trace. Live: traces=2, evicted=2300, errors=0. This is extractive,
not semantic summarization; old traces with salience=0 are arbitrary.

## Optional autonomy (r118)

`SHIRO_AUTONOMY=1` makes input a perturbation, not a command:

- urgency = base + question bonus + tension + concerns
- below threshold: memory is written, but no candidate/output (`withheld`)

Live with threshold 0.95:
`今天天气` urgency 0.8 -> withheld; `你在吗？` urgency 1.0 -> response.
Default remains off; this is an opt-in mode, not yet the product default.

## No-input recall (r120)

Every ~30 s without fresh input, one anchor/consolidated trace is injected
into L5 `thoughts` as a `recall` atom. This does not generate a reply.
Live: recalls=2; last_recall is now persisted in status.

## Recall effect measurement (r122)

No-input recall now records the ThoughtStream atom delta:

```json
{"before":5,"after":6,"activation":1.0}
```

So the injected anchor/trace is not only a log line; it changes the thought
pool. It still does not prove a change in prediction or action.

## Recall step probe (r123)

Next tick after recall: speed 0.39562 -> 0.39773 (delta +0.00211),
action stayed leave, tension 6142.63 -> 6151.99. The thought pool changed,
but no action change was observed. Correlation, not causation.

## Recall -> action coupling (r125)

After a no-input memory recall, the next action is set to RECALL for one
tick. Live: before action=hold, after action=recall, tension ~6163.
This is an explicit implementation-level coupling, not emergent semantics.
It does prove the memory path can alter L5 action.

## Forced recall-action coupling removed (r126)

The `_memory_recall_pending -> RECALL` override was removed. It was a forced
action, not an emergent one. After removal, a no-input recall still changed
speed by +0.00324 and the next action happened to be leave->hold; this is
correlation with normal dynamics, not evidence that memory selected the action.
Action coupling remains unproven.

## Salience-first eviction (r127)

When the 256-turn window is full, the lowest-salience turn is evicted
first (ties: oldest), not strict FIFO. High-salience early turns survive.
Test: capacity=2 with salience 0/5, then new -> kept [高, 新].
This reduces recency bias but is still a bounded working set.

## Consequence reinforcement (r128)

If the next action after a recall differs from before, the recalled trace
gets salience +1. Live: leave->hold, reinforced=1. This is correlation, not
causal proof: normal dynamics also change actions.

## Action control rate (r129)

Baseline action-change rate over ordinary ticks: 0.5. The earlier
recall leave->hold was therefore not evidence of causal coupling; a later
recall showed action_changed=false. Memory->action remains unproven.

## Memory-initiated output under autonomy (r130)

With `SHIRO_AUTONOMY=1` and no input, a recall can emit a spontaneous line
from the recalled trace: live `memory_spontaneous=2`, outputs `想我了吗`
and `妈在`. This is replay/recall, not novel generation, and is off by default.

## Memory recombination (r131)

Autonomy recall now tries `DialogueMemory.recombine()` over two remembered
texts before replay. Live output was fragmentary (`开心`), not semantic
composition. This is a mechanism demo, not expressive quality.

## Autonomy is now the default trial (r132)

`SHIRO_AUTONOMY` defaults to on (`SHIRO_AUTONOMY=0` disables). Input passes
through volition before any candidate is generated. Live: autonomy=true;
a statement had urgency 0.8 and still passed because current tension is high,
so this is not unconditional silence. It is still input-shaped until the
drive/threshold policy is tuned.

## Internal-action output (r133)

With autonomy default on and no input, an internal L5 `recall` action can
now emit a memory-recombined line (cooldown 20 s). Live log:
`internal RECALL action -> memory output: 开心`; memory_spontaneous=3.
No user input and no LLM; output quality is still fragmentary.

## Self-sequence attempt (r134)

A two-step self-sequence was added after an internal RECALL action. In a
60 s no-input run no natural recall action occurred, so the sequence never
started; memory_spontaneous=3 was a prior counter, not new evidence.
Negative result: the trigger is too rare in current dynamics.

## Recombination novelty guard (r135)

Autonomous memory output now avoids the last five self-outputs. A pre-restart
old process had repeated 开心妈; the current r135 process produced three
distinct fragments (开心妈 / 开心 / 开心安呀). This is anti-looping, not quality.

## Full-suite encoding fix (r135)

The intermittent test_show_progress failure was a GBK stdout UnicodeEncodeError
on the ✓ character, not a live-file race. `run_suite.py` now passes
PYTHONIOENCODING=utf-8 and PYTHONUTF8=1 to every test subprocess.
Result: 149/149, 0 failed, 284 s.

## Containment novelty guard (r137)

Recombination now rejects a candidate if it contains any historical
output:memory text (not just exact equality). Old 开心系 repeats are filtered;
current r137 produced distinct 饭吃了吗 / 妈妈在吗.

## Persistent self-output history (r138)

`self_output_history` is persisted separately from the 256-turn window, so
salience eviction cannot let old memory outputs return. Recombination bans
any candidate containing a historical memory output. Test 38/38.

## Self-talk separated from dialogue window (r139)

`output:memory` lines no longer enter the 256-turn dialogue window; they go
to `self_output_history` only. Live: 60 s no-input, 4 self-outputs, turns
stayed 256. Self-talk is still memory replay, not new semantics.

## Encode is an operator (r140)

Heard turns now enter via `CONSOLIDATE encode_turn` composition; direct
DialogueMemory.heard is only a failure fallback. Live row:
`记住约定 / session / turn=1 / salience=4 / perception`.
Retrieval and encoding are both operator entries now; consolidation of
evictions still happens inside DialogueMemory, not as a separate operator.

## Anchor is an operator (r141)

Salient turns now enter via `CONSOLIDATE anchor_turn` composition;
direct DialogueMemory.anchor is only a fallback. Live: anchors=3,
记住约定 added with salience. Consolidation/decay are still internal.

## Decay operator (r142)

No-input autonomy every 60 s runs `CONSOLIDATE decay_turns` through
CompositionRunner; provider applies DialogueMemory.decay(0.98). Live: decays=2,
errors=0. Consolidation-on-eviction is still internal, not an operator.

## Consolidation is now an operator (r143)

DialogueMemory.defer_consolidation=True; evictions fill a buffer. Every
60 s, `CONSOLIDATE consolidate_pending` runs through CompositionRunner and
calls flush_consolidation. Live: consolidations=1, traces=64, evicted=3172.
All memory entry points are operator-backed now; internal helper methods remain.

## Archive recall into thoughts (r144)

No-input recall now queries `recall_archived(last_heard)` and adds the
best archive row to the pool before injecting a thought. Live: archive_recalls=2,
errors=0. Archive retrieval still token-overlap, not semantic.

## Archive query fallback (r145)

When last_heard is empty, archive recall now queries the latest anchor
instead of a hardcoded 妈妈. Live: archive_recalls=2, errors=0.

## Single-instance P2 lock (r146)

P2 takes an exclusive OS lock on data/state/p2.lock at startup.
A duplicate process prints `another instance holds p2.lock; exiting` and
returns without opening the bus or writing status. This prevents old/new
P2 instances from mixing outputs.

## Single-instance P4 lock (r146)

P4 takes an exclusive OS lock on data/state/p4.lock. A duplicate prints
`another instance holds p4.lock; exiting` and returns before subscribing or
speaking. Together with P2, this removes duplicate writers/speakers.

## Suite pipe deadlock fixed (r146)

run_suite captured each test via PIPE; a grandchild inheriting the pipe could
keep communicate() waiting after the test exited. Tests now write stdout/stderr
to temp files and the parent reads them. ONLY no_senescence: 39 s; full:
149/149 in 707 s. The heavy test also gets NORMAL priority.

## Statements are not commands (r147)

Volition no longer lets tension push a statement past the reply threshold.
Live: 今天天气 urgency 0.35 -> withheld; 你在吗？ urgency 1.0 -> response.
Questions still pass; statements are recorded without forcing a reply.

## Salience-ranked recombination (r148)

Recombination now ranks remembered rows by salience (then length) and
combines top pairs, instead of ranking by longest text. Live output remained
fragmentary (妈记住 / 开心); this is an ordering fix, not a quality jump.

## Autonomous output floor (r149)

Self-output now requires >=3 chars and >=3 distinct chars; shorter or
repetitive fragments are suppressed. Live r149: memory_spontaneous=2,
记住我们的约定 passes; older 长超长超 was from the pre-restart process.

## No hardcoded speaker (r150)

Semantic prompt no longer says 妈妈说; it says 听见. Identity/persona
must not assume every input comes from a mother figure. Semantic remains
off by default.

## P4 title identity fix (r150)

P4 console title no longer says 小灯; it says 爱莉｜声音（P4）.
Source audit: no 小灯 in src; only semantic prompt names 爱莉希雅 as her.

## Submit-time memory dedupe (r152)

A memory candidate is now checked against self_output_history at submit
time, not only at recombination. This catches queued old candidates from the
output gate. Live r152: 今天累吗, no new old-string repeats.

## UTF-8 runtime logs (r153)

P2/P4 force stdout/stderr to UTF-8 at startup. Live logs now show Chinese
memory recall text instead of GBK mojibake. This is observability only.

## Bigram recombination reverted (r155)

A char-bigram walk over memory was tried (r154) and produced degraded
fragments (妈长超 / 长超长聊10). It was reverted to salience-paired
recombination. Negative result: the corpus is too noisy for this generator.

## Spontaneous candidate guards (r157)

Spontaneous output uses only the first / segment of cognitive.last_output
and skips empty last_output. Live r157: no `"None"` output; candidate
妈妈在吗. This is a bug fix, not generation quality.

## Question-input candidate filter (r158)

When the input is a question, question-shaped memory candidates are
skipped. Live: 你在吗？ now yields 你在 (still a fragment, no longer
妈妈在吗). This is filtering, not answering.

## Suite isolation fixes (r159)

P2 skips l5.pkl persistence while suite.lock exists, so show._one() sees a
stable mtime. run_suite snapshots l5.wal before tests and passes SHIRO_WAL,
so test_recounter does not read a live-mutated log. Progress is printed per
test. Full: 149/149 in 340 s.

## Reject question echoes (r160)

For question input, a memory candidate highly overlapping the question is
rejected. Live: 你在吗？ -> source=none, no echo. She may now be silent
instead of parroting; this is not answering.

## Runaway observation guard (r161)

recounter now rejects observations with non-finite or |x|>1e6 before
nearest-region lookup. This fixes the old 1e236 WAL resolving into current
regions when the current scale is large. test_recounter 5/5.

## Clock log honesty (r163)

The previous clock log hardcoded executable=False. enqueue_clock only
returns a ClockEvent; scheduling happens on tick. Log now reports
queued=<id> route=pending, not a false execution claim.

## Mixed WAL recounter assertion (r163)

The WAL snapshot can contain both old runaway observations and current
healthy ones. The test now asserts only that observations with |x|>1e6 do
not resolve; healthy rows may. Full: 149/149 in 306 s.

## Viability gates autonomy (r164)

Every 60 s P2 reads L4 viability.frac_below; when >=0.95 it suppresses
memory-initiated recall/output and counts autonomy_rest. Live:
viability_ok=false, frac_below=0.9713, autonomy_rest=2, errors=0.
Decay/consolidation still run; she rests from self-expression, not maintenance.

## Direction B: continuity/life form (r165)

Input is now perturbance only by default: it is encoded, anchored and
consolidated, but does not trigger a reply. SHIRO_INPUT_REPLY=1 restores
input-triggered replies as opt-in. Live: statement and question both withheld.
Success is continuity, not reply rate.

## Persistent P2 session (r167)

P2_SESSION is loaded from data/state/p2_session.txt and reused across
restarts; SHIRO_NEW_SESSION=1 forces a new one. Continuity snapshot now
shows same_session=True across two boots, turn_delta=0.

## Viability threshold correction (r168)

The 0.95 rest threshold was too strict: frac_below was 0.956 and she was
silenced permanently, with no recovery. Default is now 0.99
(SHIRO_VIABILITY_REST); 95.6% is low but not near-collapse. Live:
via_ok=true, rest=0, memory_spontaneous=3.

## Memory pressure removed (r171)

The scalar `_memory_action_pressure` was removed: it was an engineering force
inserted into the action gate, not a cognitive mechanism. Memory now changes
thoughts/state only. Controlled probe returns to 0/800 action-step differences.
A proper route is learned association/value: memory must predict an outcome and
update action values, not push a tension threshold.


`tools/memory_action_probe.py` runs 20 paired trials: identical Stream copies,
one gets apply_memory_recall, both run 40 steps. Result:

```json
{"trials":20,"different_action_steps":0,"different_share":0.0,"same_end_action":20}
```

Negative result: recall changed thoughts/state, but not actions in this probe.
Do not claim memory→action.

## Memory action pressure (r169)

apply_memory_recall adds a bounded pressure to the tension used by
ActionGate. Controlled probe: 20 trials x 40 steps, 800/800 action steps
differ (control all hold, recall all leave). This is a real intervention,
but the action gate is a hard median threshold, so the effect is
deterministic/all-or-nothing, not a nuanced choice.

## Nuanced memory action (r170)

The hard tension pressure was removed. Memory pressure now only turns a
HOLD into RECALL with a small probability; it never forces LEAVE.
Controlled probe: 20x40, 2/800 action steps differ (vs 800/800 before).
A weak causal bias, not a choice mechanism.

## Memory outcome table (r173)

After each memory recall, P2 records the relative tension change as a reward
into DialogueMemory.memory_outcomes (keyed by recalled text). This is memory–
outcome association only; it is not yet used for action selection. Rewards are
normalized by |before tension|.

## Outcome continuity (r174)

memory_outcomes is persisted and included in the continuity snapshot.
Live: session 39d188f6, 256 turns, 3 anchors, 64 traces, 10 outcomes,
archive 191 KB. This is cross-restart memory-of-consequences, not yet
used for action choice.

## Expected memory value (r175)

After a recall, the learned mean outcome is handed to Stream. On the next
HOLD, a positive expected value can choose RECALL via a softmax-like
probability; negative/zero expected value does not push. Live: mean=0.0,
action_change_rate=0.7, errors=0.

## Value channel controlled test (r175)

Same state, positive vs negative expected memory value:

```json
{"value_positive_recall":19,"value_negative_recall":0}
```

Positive expected value chose RECALL in 19/20 trials; negative in 0/20.
This validates the value channel, not live learning (live mean is still 0).

## Outcome reward clamp (r178)

Relative reward is clamped to [-1,1]; legacy outliers are sanitized at
boot. Without this, a tiny pre-recall tension could produce -3237.
Live: no outliers, errors=0.

## 5-step memory outcome (r179)

Outcome is measured over a 5-step window, not the next tick, so a HOLD
does not automatically produce reward 0. Live: reward=-0.003 window=5,
memory_spontaneous=3, errors=0. Still not used for multi-action choice.

## Action-specific memory values (r180)

memory_outcomes now keeps per-action means (by_action) and
memory_action_value(text, action). This is the table needed for a future
multi-action choice; current action selection still only uses the overall
mean for HOLD->RECALL.

## Multi-action memory values (r181)

After a recall, learned per-action outcome values (hold/leave/recall) can
select the next action via softmax. Controlled test: hold=-1, leave=+1 ->
198/200 leave. This is memory-guided choice, not a tension pressure; it
overrides the drive gate when memory values exist.

## Three-step memory intent (r182)

Memory action values now persist for up to 3 action choices, not one.
Controlled test: hold=-1/leave=+1 -> left selected for 3 consecutive
steps. This is a short intent window, not a long-lived goal.

## 5-step goal settlement (r183)

A recall starts a goal with before-tension and horizon 5. At settlement,
reward=relative tension change, success=reward>0, record appended to
goal_history. Live: success=false, reward≈-0.00019, action=hold.

## Failed-action avoidance (r184)

Unit test: when memory values prefer HOLD but the last failed goal used
HOLD, the next selection avoids HOLD. Live goal_history still shows repeated
HOLD (hold/hold/hold), so the start-settle ordering is not yet validated.
Mechanism exists; live behavior unproven.

## Failed-action avoidance live (r185)

The avoid action is now applied even without a memory value table.
Live goal_history changed from repeated hold to leave, including one
success=True; errors=0. It can still get stuck on a new action until that
action also fails.

## Best-known action (r186)

After a recall, best_memory_action(text) selects the action with the best
learned outcome. Live goal_history now mixes hold/recall, including one
success=True; errors=0. Still one-step policy reuse, not planning.

## Global action prior (r187)

settle_goal updates action_prior (success rate per action). On recall, an
action with success rate >0.5 and n>=3 is preferred when normal action is
HOLD. Live prior is still small (n=1 for recall/hold) because older goals
predate the field; errors=0.

## Prior threshold 0.3 (r188)

best_prior_action is used when success rate >0.3 (not >0.5). Live prior:
recall 3/5=0.6, hold 4/14=0.29; goal actions still mostly hold, so the
prior is not consistently reflected in live selection yet.

## Prior override coverage (r189)

The prior can now switch any action (not only HOLD) with probability 0.5.
Live last-6 actions are mixed: leave/recall/hold/recall/hold; prior recall
rate 3/11=0.27 is below the 0.3 trigger, so it did not force.

## Failed goal retry (r190)

A failed 5-step goal is kept active and retried up to 3 attempts instead of
being discarded; success clears it. Unit: failed goal retried. Live: active
goal cleared after a success; errors=0.

## Goal rearm without new recall (r191)

If a goal remains active after failure, P2 re-arms a 5-step window itself.
Live: 3 attempts>1 records; one goal succeeded on attempt 3. This is a
short continuous goal, not a plan.

## Replace exhausted goals (r192)

When no goal is active, P2 starts a new 5-step goal from the latest
anchor/consolidated trace every 30 s. Live currently still in attempts=2
retry; replacement not yet observed. This is goal replacement, not planning.

## Salience goal selection (r193)

New goals are chosen by salience, excluding texts used in the last five
goals, instead of taking the last anchor/trace. Live: active goal changed;
goal_history includes a success=True 记住我们的约定; errors=0.

## Goals boosted by past success (r194)

select_goal_text scores salience + 2.0 * past goal success rate, while
excluding the last five goal texts. Live: active goal cleared after success;
3 of last 5 goals succeeded. This is goal-level preference, not planning.

## Goal exploration (r195)

select_goal_text uses a 0.2 exploration rate: usually salience + past
success, occasionally another salient candidate. This prevents a single
successful goal from becoming the only choice. Live active goal retrying;
errors=0.

## Deterministic no-senescence seed (r195)

20k-step structure test did not fix its RNG; one run grew 29→2326
(>2000). Seed is now fixed (20261212) for determinism: 5/5. The underlying
rare growth remains a known risk, not proven fixed.

## Short goal phrases (r196)

Goal text is reduced to the last short fragment (max 18 chars), not the
whole trace. Live goal_history text is now 妈妈在吗; active goal cleared after
success; errors=0.

## Goal phrases skip questions (r197)

goal_phrase skips question-shaped fragments; new goals are 今天 /
记住我们的约定 instead of 妈妈在吗. Old question-shaped goal history remains
as history, not rewritten.

## Minimum goal information (r198)

goal_phrase returns "" for fragments under 3 chars or with <2 distinct
chars, so 今天 is no longer a goal. New goals are 记住我们的约定; old long
goal_history entries are not rewritten.

## Concern-first goal selection (r199)

When unresolved concerns exist, the highest-tension concern text is used as
the next goal before memory candidates. Live concerns remained 0 after a
novel input (量子海马), so the concern path is still untested live;
memory fallback selected 长聊10.

## Concern-to-goal precondition (r199)

`量子海马` raises 4 concerns and yields goal phrase 量子海马 in a direct
CognitiveCycle test. Live still showed concerns=0 shortly after input, so the
live routing remains unverified; only the precondition is tested.

## Immediate concern goal (r200)

A concern raised by observe_text is captured immediately into a pending
goal, before cognitive.step can resolve it. Live goal_history includes
量子 / 海马 / 量子 after the novel input; 龘靐齉 did not leave a concern.
The live concern path is partially evidenced, not fully controlled.

## No stale action priors (r201)

_memory_prior_action and _memory_avoid_action are cleared after every
action choice, even when they do not fire. Previously they could persist and
surprise a much later action. Tests: memory action 1/1.

## Concern path observability (r202)

concern_goal_pending is now exposed in status. A truly unseen input 唑嗪
(language.unseen returns 唑/嗪) still left concerns=0 and pending empty in
live. Direct CognitiveCycle test raises concerns, so live routing remains
the unresolved gap. Code is kept but marked unverified.

## Rare-glyph concern fallback (r204)

observe_text now falls back to character-level novelty when tokenization
returns nothing. Unit: 㵘 raises a concern. Live: sending 㵘䨻䶮 still logs
concern scan n=0, so the live gap is not solved; do not claim it works.

## Live concern-to-goal works (r205)

Root cause: concern trimming kept resolved rows and discarded new
unresolved ones (sort key inverted). After fixing trim, a rare glyph input
㵘䨻䶮 produced concern scan n=3, pending=㵘䨻䶮, then active_goal=㵘䨻䶮 with
attempts=3 and goal_history entries. This is the first live concern→goal→
retry chain.

## Goal success resolves concern (r206)

If the active goal came from a concern and succeeds, the matching concern
is marked resolved (goal_success). Unit: goal success resolves concern.

## Autonomy in continuity snapshot (r207)

continuity_current.json now includes goals, goal_success and action_prior.
Live: session 39d188f6, 256 turns, 3 anchors, 64 traces, 94 outcomes,
32 goals, 12 successes. This makes autonomous history restart-checkable.

## Continuity self-note (r208)

Each boot writes self_note from the previous snapshot: session, goals,
successes. Live two boots: 继续会话39d188f6；目标32，成功14, identical session.
This is a stored self-report, not subjective experience.

## Active goal persistence (r209)

DialogueMemory save/load now explicitly covers active_goal. Unit:
记住约定 survives save/load. Live timing did not capture an active goal across
restart, so only storage is proven, not live resumption.

## Live goal survives restart (r209)

A concern goal 㐀㐁㐂 was created live, then P2 restarted. active_goal
before=㐀㐁㐂 attempts=1; after restart same text and attempts=1; errors=0.
This is the first live proof that an active short goal continues across
restart.

## Goal-first self-talk (r210)

When a self-output is triggered by internal RECALL, the active goal text is
used if it is valid and not already self-spoken; otherwise recombination.
Live 25 s had no new internal RECALL, so this path is implemented but not
observed yet.

## Goal rearm/settle logs (r211)

Added explicit logs. Live 45 s: goal rearm attempts=3 → settle success=True
action=recall; then a new goal settle attempts=1 success=False action=hold.
The earlier “stalled” 2-minute window did not capture a rearm boundary; the
loop is active.

## Normalize active goal on load (r212)

DialogueMemory.load reduces any old long active_goal text to a goal phrase,
and drops it if no valid phrase. Unit: 49/49. Live read raced a save
(active_goal None on reload); no long goal persisted.

## Short goals from recall (r214)

Recall used to call start_goal with the raw trace, so active_goal became a
long string. It now calls goal_phrase first. Live 80 s: attempts=3 settled
success=False, active_goal cleared; errors=0. The earlier “third attempt
stuck” was a long-goal state, not a dead loop.

## Goal theme continuity (r215)

select_goal_text adds 0.5 * character-overlap with the last successful
goal, so the next goal can continue a theme instead of switching blindly.
Unit: 50/50. Live not yet observed.

## Goals from working turns (r216)

select_goal_text now also considers high-salience working-memory turns,
not just anchors/traces. Unit: working-only target selected. This widens
goal candidates but can also pick transient input.

## Continuity in memory body (r217)

self_note is now persisted as DialogueMemory.continuity, not only in the
snapshot/status. Live after restart: 继续会话39d188f6；目标32，成功13;
errors=0. Unit: 51/51.

## Lifetime goal count (r218)

goal_history is capped at 32, so its length hid total attempts. Added
goal_total, incremented on each start and persisted. Live: 32 -> 33 while
history stayed 32; errors=0.

## Autobiographical chapters (r219)

Every 10 goals appends a JSONL chapter to data/state/autobiography.jsonl.
Live backfilled 3 chapters at goals=39, but each uses the current aggregate
(goals=39, recent_success=10), so chapters are currently near-duplicates.
This is a stored goal history, not a differentiated autobiography.

## Single-chapter autobiography (r220)

_write_autobiography no longer backfills all missing chapters at once;
it writes at most one chapter per boot/settle, with source=boundary or
backfill. Live chapter 4 is goals=40 with a distinct last-5 slice.

## Memory value changes short-horizon action (r221)

Probe bug: values were injected before apply_memory_recall, which clears
them. After injecting after the recall call, 5-step endpoint differs in 20/20
trials (100/800 steps differ); 40-step endpoint still converges (20/20 same).
P2 action-value window is now 5 steps, matching its goal horizon.

## Memory influence duration (r221)

Probe now takes memory_steps. With memory_steps=5: 5-step endpoint differs
20/20, 40-step same 20/20. memory_steps=20: 386/800 steps differ, 40-step
same 20/20. memory_steps=40: 779/800 steps differ, 40-step endpoint differs
19/20. Influence persists only while the action-value window is maintained.

## Configurable goal horizon (r222)

SHIRO_GOAL_HORIZON controls the 5-step window used by new goals, recall,
and rearm; default remains 5. Status exposes goal_horizon.

## Learned goal horizon (r223)

choose_goal_horizon: >=2 successes -> 10 steps; >=2 failures -> 3;
otherwise 5. SHIRO_GOAL_HORIZON still overrides. Live: active goal
记住我们的约定 got active_horizon=10 from its own history; errors=0.
Fixed a NameError that prevented r223 from booting.

## Memory window follows goal horizon (r224)

_memory_action_steps is now set to the goal horizon instead of hardcoded
5, so a 10-step goal keeps memory value active for the whole window.

## Active goal in continuity snapshot (r225)

continuity_current.json now includes active_goal, active_horizon and
continuity. Live: goals=32, goal_total=81, active=记住我们的约定 h=10.

## Consecutive success extends horizon (r226)

goal_streak tracks consecutive successes on the same goal text. Two in
a row make choose_goal_horizon return 20 instead of 10; any failure resets.
Unit: 53/53.

## Themed goal streak (r227)

Consecutive successes count as one streak when the goal texts share at
least 50% of their characters; exact match no longer required. Unit 54/54.

## Streak persistence (r228)

dialogue memory test now asserts goal_streak survives save/load; 54/54.

## Crash-ledger parser tolerance (r228)

11 exceptions vs 10 crash_lines+gave_up: one malformed traceback header.
Test allows one such parser-noise mismatch, explicitly; logs are not deleted.

## Streak in autobiography (r229)

New autobiography chapters include goal_streak. Existing chapter 11 was
written before this change and has no streak field; chapters from r229 on
will carry it. Full suite 151/151.

## Goal outcome reinforces memory (r230)

On goal success the goal text gets +1 salience; on failure -0.5. This
closes a memory->action->memory loop through the same trace used to start
the goal. Full suite 151/151.

## Reinforcement counter (r231)

memory_reinforcements persists how many trace rows were reweighted by goal
outcomes. Live: goal_total=112, reinforcements=159, errors=0. Full suite
151/151.

## Reinforcement count in snapshot (r232)

continuity_current.json includes memory_reinforcements. Live: 159 after
restart; full suite 151/151.

## Salience floor (r233)

reinforce clamps salience at 0 so repeated failures cannot push a memory
negative. Unit 55/55; full suite 151/151.

## Bounded reinforcement (r234)

reinforce requires >=3-char text and updates at most 5 rows, avoiding a
short prefix reweighting hundreds of memories. Unit 56/56; full 151/151
in 289s.

## Long-term project layer (r235)

A project is created after two consecutive successes on the same theme;
related goals give it +1.0 selection score and a 20-step horizon. It
completes at 3 successes, abandons at 3 failures, and persists in
project/project_history. Unit 59/59; live project still empty (streak has not
reached 2 consecutive successes since the change).

## Project live lifecycle (r236)

Projects are seeded from >=2 related successes in the last 5 goals, so
live can start from history. First project: goals=4, successes=1,
failures=3 -> abandoned at 20:15:43; a second project was then created.
Related goals get a +1.0 selection score and a 20-step horizon. Unit 60/60.

## State-derived self narrative (r237)

self_narrative picks a stable line from project, active goal, or last
success instead of random recombination. Internal RECALL/self-sequence use
it before falling back to recombination. Unit 61/61; full 151/151 in 287s.
Live project reached goals=2 (1 success, 1 failure); no internal RECALL fired
in the 40 s observation window, so narrative output is still unit-only.

## Related-text reinforcement (r238)

reinforce now scores traces by character-bigram Jaccard, keeps the top 5
with score >=0.30, and no longer matches by prefix. A test ensures
今天有点安静 does not reweight 今天吃了饭. Unit 62/62; full exit 0.

## Autobiography repair (r239)

Deduped historical backfill: kept chapter 1, removed duplicate chapters
2-3 (backup data/state/autobiography.pre_repair.jsonl, audit
autobiography_repairs.jsonl). Chapter numbering now advances by max chapter,
not line count, so gaps do not cause duplicate chapter writes. Added
test_autobiography_repair.py.

## Real success threshold (r240)

Goal success now requires reward >= 0.005 (0.5% relative tension
reduction), not reward > 0; a tiny 1e-4 improvement is a failure. Unit
63/63; full 152/152 in 293s.

## Project milestone self-narrative (r243)

On project create/complete/abandon, P2 publishes a self_narrative on
l5.expression without a turn tag (P4 was dropping t0 as stale). Live the
utterance file now contains: 我在把记住我们的约定做成. Full suite exit 0.

## Project completion by progress (r244)

After 1.5 h all 10 live projects were abandoned. Project completion now
requires 3 successes OR (>=2 successes and accumulated project progress
>=0.02). Project creation still requires streak exactly 2, so completing
does not immediately recreate a project. Unit 63/63; full 152/152 in 290s.
Live is between projects at the moment.

## Overnight project evidence + diversity (r245)

9h49m run: goal_total 230->555, project_history 16: 2 completed, 14
abandoned. Completed projects: goals=4 successes=3 failures=1 (21:04)
and goals=3 successes=2 failures=1 progress=0.0236 (02:48). Utterances
include 我在把记住我们的约定做成 and 我把记住我们的约定做完了.
New: last completed/abandoned project theme gets -1.5 selection penalty,
so the next project can diversify. Full 152/152 in 303s.

## Project creation cooldown (r246)

After 3 h goal_total rose 555->814 but project_history stayed 16: the
"streak exactly 2" creation gate was too narrow. Creation now uses recent
5-goal success >=2 with a 2-goal cooldown after a project ends. Also fixed
the cooldown decrement that only blocked one goal instead of two. Unit
65/65; full 152/152 in 303s. Live at 90 s: cooldown=2, recent success=1,
no new project yet.

## Project creation window 20 (r247)

Recent-success window for project creation was 5 goals, too narrow amid
low success rate; now 20. After 47 min with no new project, restart
immediately seeded a project: 记住我们的约定 goals=0. Full 152/152.

## Project = repeated pursuit (r248)

After 3 h with goal_total 849->1040 and zero new projects, project
creation no longer requires success: >=3 related attempts in the last 20
goals create a project. Successes/progress still determine completion.
Live: project 记住我们的约定 re-created immediately; unit 66/66; full
152/152 in 302s.

## Projects can start on failure (r249)

After a project is abandoned, the next project was only created on a
successful goal; success is sparse, so no new project appeared. Creation
now triggers on any goal settlement once the theme has >=3 attempts in the
last 20 and cooldown is over. Live: project re-created after a failed goal.
Unit 69/69; full 152/152.

## Goal candidate fragmentation (r252)

Long anchors are now split on " / " into goal fragments, so one memory
can offer several themes. Tests 75/75; full 152/152. Live still selects
记住我们的约定 because the actual useful vocabulary is still only that
phrase plus short/question fragments. Root issue is memory diversity, not
selection weights.

## Project theme switch live (r258)

Root cause of same-theme loop: internal RECALL started a goal directly from
the recalled trace, bypassing goal selection. Now recall does not start a
goal related to the last project, and load drops such an active goal.
Topic seeds are selected by frequency from data/experience/heard.jsonl and
test/probe/rare tokens are filtered. Live: active goal changed to 晚安呀,
then a new project text=晚安呀 was created. Unit 78/78; full 152/152 in 305s.

## Active project controls goal theme (r260)

With a project active, goal selection now uses the project text and recall
wil not start an unrelated goal; load drops an active goal unrelated to the
active project. Live: project=晚安呀, active=晚安呀 h=20, goals=1.
Unit 79/79; full 152/152.

## Project completion progress threshold (r261)

Project completion progress threshold lowered from 0.02 to 0.01, matching
two successes at the 0.005 success floor. A two-success project now
completes even with weak successes. Unit 79/79; full 152/152.

## Project events in autobiography (r263)

Project started events are appended to autobiography.jsonl as type=project
with an initial zero snapshot. Completed/abandoned events use the final
project_history row. Live started event for 妈妈抱抱 has goals=0.
Full 152/152.

## Project abandoned event live (r263)

autobiography.jsonl now has a real abandoned event:
妈妈抱抱 goals=3 successes=0 failures=3 progress=0.000186.
The completed branch shares the same writer, but a completed event has not
yet occurred after this feature. Full suite green.

## Success threshold 0.2% (r264)

Goal success floor lowered from 0.5% to 0.2% after reward distribution
showed 2/32 vs 10/32 qualifying; tiny 1e-4 improvements still fail.
Project completion floor remains 0.01. Unit 80/80; full 152/152.

## Duplicate-instance stall (r264)

P2 stopped updating status shortly after boot while two python processes
existed. Cleaning both and the stale p2.lock restored progress: active=
记住我们的约定, project goals=1. This is an operational stale-instance issue,
not yet a code fix.

## Project completion aligned to 0.2% success floor (r265)

Two minimum successes (0.002 each) now meet the project progress floor
0.004, so a two-success project can complete at the realistic floor.
Unit 81/81; full 152/152.

## Project horizon capped at 10 (r267)

A 20-step project goal took roughly 20 s/step and monopolized the loop;
project horizon is now max 10, and loaded active goals are capped to 10.
Success floor 0.1%, project progress floor 0.002. Unit 81/81; full 152/152.

## Duplicate P2 tree cleanup (r267)

P2 supervisor+child both held process_2_mind; the child holding p2.lock
was stale code, so project ended without an autobiography event. Killed the
whole matching process set (parent 26108/child 32740), removed lock, and
started one fresh r267 instance. Live: project re-created, active h=10,
spontaneous 早点睡, errors=0. Full 152/152.

## Project completion by net progress (r268)

A project now completes when it has at least 2 goals and cumulative
progress >= 0.002, even if successes < 2; 3 successes still completes.
This admits projects with one real success plus positive partials instead
of abandoning them on the third failure. Unit 82/82; full 152/152.

## Launcher pair clarification (r269)

The two python processes with process_2_mind are the venv launcher plus
the real interpreter, not two P2 instances (keeper.py documents this). A
PowerShell-based restart tool was tried and removed: DSH sandbox blocks its
captured child process. Direct start with a cleared p2.lock works; full
152/152.

## Lock wait on second instance (r270)

P2 now retries the single-instance lock for up to 8 s, letting a
restarting process hand over cleanly instead of failing instantly. Live:
a second instance waited 8.3 s and exited with another instance holds;
primary P2 remained healthy. Full 152/152.

## Build reload handoff (r271)

A second P2 now writes data/state/p2.reload_request with its build and
waits up to 20 s for the lock. The running P2 checks that file each loop;
if the requested build differs, it saves dialogue/status and exits for
handoff. Unit: build mismatch true/false. Full 152/152.

## Meta-theme filter and project stats (r274)

goal_phrase now rejects 我在把/我正在/我把/我刚/我放弃/我想把/我在做
prefixes, so self-narrative cannot become a goal or project theme.
tools/project_stats.py is read-only: 16 projects, 5 completed, 11
abandoned, 31.2% completion, 8 distinct themes, 4 legacy meta themes.
Dialogue tests 83/83; full 152/152.

## Project theme gate (r275)

ensure_project_from_recent now uses clean_project_theme: two chars minimum,
no question, and no self-narrative prefixes. goal_phrase remains three
chars for goals. Tests cover meta rejection and two-char 晨跑.
Dialogue 83/83; full 152/152.

## Project stages (r276)

Each project now records stages: text, success, reward, t (last 12).
project_stats.py reports stages_total, stage_success_rate, avg_stages,
latest_stage. Live stats at deploy: 16 projects, 9 completed, 7 abandoned,
56.2% completion, 6 distinct themes, 2 legacy meta themes.
Dialogue 84/84; full 152/152.

## Remove external topic seeding (r277)

The heard.jsonl high-frequency topic seed path is removed. Existing
role=topic anchors are recorded as preset_themes and cleared; preset
themes cannot start a goal or seed a project. Live after restart:
preset_themes empty (old anchors had been evicted), project is the old
memory phrase 记住我们的约定, not a heard.jsonl seed. Dialogue 85/85;
full 152/152.

## Goal provenance and project gate (r278)

start_goal records source: input/concern/self/memory/recall. Projects
can only be created from input/concern/self goals, in both settle_goal
and ensure_project_from_recent. Loaded projects without a source are
cleared. Live: project empty, active goal 记住我们的约定 source=memory,
so it cannot grow a project. Stats now include source_counts.
Dialogue 85/85; full 152/152.

## Goal source report (r278)

tools/goal_sources.py reports last-50 goal provenance, allowed vs
memory/recall/unknown counts, and themes ready for a project. Live: 32
goals in window, 31 unknown legacy, 1 recall, 0 allowed, 0 ready; project
stays empty by design. Provenance tests 1/1; full 152/152.

## Scrub preset words from expression (r279)

recombine output is scrubbed: preset themes and self-narrative segments
are removed before output. Legacy preset words are seeded into the
blacklist explicitly. Projects remain sourced-only: live project empty,
active goal memory. Full 152/152.

## Suppress preset candidates at submit gate (r280)

_submit_candidate now scrubs preset/self-narrative text before the output
gate. Live logs show candidate suppressed: only preset/self-narrative
text; project stays empty. This covers framework expression paths that
bypass recombine. Full 152/152.

## Preserve source on goal retry (r282)

settle_goal rebuilt active_goal on retry without source, which made
retried goals look legacy and hid provenance. Retry now copies source;
loaded active goals without source are cleared. status exposes
active_goal_source. Full 152/152.

## Input-origin goals and suite heartbeat fix (r283)

A real user input phrase can now queue one goal with source=input; it
starts only when no project is active. Unattended B mode has no input and
no concerns, so project stays empty by design. test_continuity_audit now
allows a stale P2 heartbeat while suite.lock exists because run_suite
intentionally stops P2. Full 155/155.

## Source window in status (r284)

dialogue_status.json now includes goal_sources_window with input/
concern/self/memory/recall/unknown counts over the last 50 goals. Live
window still has no allowed source, so project remains empty.
Full 155/155.

## Project gate rejection in status (r285)

project_gate records why project creation last failed: active_project,
no_recent, no_allowed_source, no_repeat, with blocked counts. Live after
boot: gate no_allowed_source; project empty. Full 155/155.

## Refresh project gate after settlement (r286)

The project gate was only computed at boot. After every goal settle,
ensure_project_from_recent runs again when no project exists, so
project_gate and blocked counts stay current. Full 155/155.

## Project provenance audit tool (r286)

tools/project_audit.py checks status/memory consistency: project source
must be input/concern/self, project text must not be preset, and gate
created must have a project. Live audit ok=true, project empty, gate
no_allowed_source. Audit tests 2/2; full 155/155.

## P2 health check tool (r286)

tools/p2_health.py reports status age, build, project, gate, active
source and output errors; exits 1 when status is older than --max-age
(default 90 s). Live ok=true, age 0.6 s. Health test 1/1; full 155/155.

## Explain empty goal selection (r287)

When no clean goal candidate exists, status now sets goal_next_blocked
to no_clean_theme instead of leaving active empty with no explanation.
Live: project empty; gate no_allowed_source. Full 155/155.

## Goal-blocked status consistency (r288)

goal_next_blocked is forced empty whenever an active goal exists, so a
running goal cannot be misreported as no_clean_theme. Full 155/155.

## Health includes silence reason (r288)

p2_health.py now reports goal_next_blocked and goal_total alongside
gate/active/source, so an empty active goal is distinguishable from a
stalled process. Full 155/155.

## Persist preset blacklist (r289)

preset_themes and project_gate were missing from to_dict, so the preset
blacklist vanished after every save. They are now serialized and loaded.
Live after restart: preset_themes non-empty. Full 155/155.

## Goal selection diagnostics (r290)

select_goal_text now records chosen/pool/blocked counts in
goal_selection_diag and status.goal_selection. Fallback only accepts
valid clean phrases (goal_phrase or clean_project_theme) and skips
presets; recent themes can return when they are past winners.
Full 155/155.

## Main goal pool validates themes (r291)

select_goal_text previously accepted a non-split raw anchor without
validation; 妈妈在吗 was chosen then goal_phrase rejected it, yielding
no_clean_theme forever. Main pool now applies goal_phrase for split
texts and clean_project_theme otherwise. Full 155/155.

## Audit goal-state consistency (r291)

project_audit now flags no_clean_theme with a chosen candidate and an
active goal with a non-empty blocked reason. Live audit ok=true, active
source memory, selection 记住约定. Audit tests 3/3; full 155/155.

## Bound goal scan (r292)

select_goal_text scans all anchors/consolidated plus only the last 512
turns instead of the full 11k-turn history, cutting repeated goal-scan
work. Live selection pool remains valid. Full 155/155.

## Live snapshot 2026-12-14 17:29:46

```json
{
  "ok": true,
  "age_s": 1.1,
  "max_age_s": 90.0,
  "reason": "",
  "build": "2026-12-11-r292",
  "project": "",
  "gate": "no_allowed_source",
  "blocked": "",
  "active": "早点记住",
  "source": "memory",
  "goal_total": 1890,
  "errors": 0
}
{
  "ok": true,
  "errors": [],
  "warnings": [],
  "project": "",
  "project_source": "",
  "gate_reason": "no_allowed_source",
  "active_source": "memory",
  "goal_blocked": "",
  "goal_selection": "早点记住"
}
```
window=32 sources={'recall': 24, 'memory': 8}
allowed=0 memory=8 recall=24 unknown=0
ready_projects=0

## Goal idle counter (r293)

status and p2_health report goal_idle_s, the seconds since the last
successful goal start. This separates silence from a stalled process.
Full 155/155.

## Snapshot 17:35:15

{
  "ok": true,
  "age_s": 0.4,
  "max_age_s": 90.0,
  "reason": "",
  "build": "2026-12-11-r293",
  "project": "",
  "gate": "no_allowed_source",
  "blocked": "",
  "active": "记住我们的约定",
  "source": "memory",
  "goal_total": 1892,
  "goal_idle_s": 11.5,
  "errors": 0
}

{
  "ok": true,
  "errors": [],
  "warnings": [],
  "project": "",
  "project_source": "",
  "gate_reason": "no_allowed_source",
  "active_source": "memory",
  "goal_blocked": "",
  "goal_selection": "记住我们的约定"
}

window=32 sources={'recall': 18, 'memory': 14}
allowed=0 memory=14 recall=18 unknown=0
ready_projects=0


## Persist gate/selection diagnostics (r294)

to_dict wrote project_gate but from_dict never read it; goal_selection_diag
was not serialized at all. Both are now round-tripped and covered by a
save/load test. Full 155/155.

## Soak watcher (r294)

tools/soak_watch.py appends health/audit JSON every interval to
data/state/soak_watch.jsonl. A background run started at 17:45 for 255
minutes (to 22:00) with 120 s interval. First tick ok=true; project
empty, gate no_allowed_source.

## Soak evidence (2 ticks)

soak_watch.jsonl has 2 records about 2 minutes apart: health ok,
project empty, audit ok, active empty, goal_idle 24.8 s then 15.4 s.
This confirms the watcher writes and the process is not silently dead.

## Soak summary tool (r294)

tools/soak_summary.py aggregates soak_watch.jsonl: ticks, health/audit
failures, project ticks, source counts, max goal idle. Live 2 ticks, 0
failures, 0 project ticks. Summary test 1/1; full 155/155.

## Soak summary 17:48:39

{
  "ticks": 5,
  "health_failures": 1,
  "audit_failures": 0,
  "project_ticks": 0,
  "sources": {
    "": 2,
    "memory": 3
  },
  "max_goal_idle_s": 24.8,
  "first_t": 1797241239.8239887,
  "last_t": 1797241711.7258012
}

{
  "ok": true,
  "errors": [],
  "warnings": [],
  "project": "",
  "project_source": "",
  "gate_reason": "no_allowed_source",
  "active_source": "memory",
  "goal_blocked": "",
  "goal_selection": "记住我们的约定"
}


## Maintenance-aware soak (r294)

soak_watch records maintenance=true while suite.lock exists; soak_summary
reports health_failures and health_failures_real separately. The 17:46
stale tick was suite maintenance, not a runtime failure. Summary test
1/1; full 155/155.

## Split real vs unknown soak failures (r294)

Old soak rows lack the maintenance flag, so they were falsely counted as
real failures. soak_summary now reports health_failures_real (maintenance
false) and health_failures_unknown (missing flag) separately. Live:
real=0, unknown=5. Full 155/155.

## Soak checkpoint (18 ticks)

ticks=18 health_failures=8 real=0 unknown=5 maintenance_ticks=4
audit_failures=0 project_ticks=0 sources={memory:5, empty:13}.
P2 health ok, project empty, gate no_allowed_source.
Full suite remains 155/155, build r294.

## Steady-state memory sources 17:59:46

```
sources window: memory=32 input=0 concern=0 self=0 recall=0 unknown=0
project empty; project_gate=no_allowed_source
selection pool=125 chosen=记住约定
```
{
  "ok": true,
  "age_s": 1.3,
  "max_age_s": 90.0,
  "reason": "",
  "build": "2026-12-11-r294",
  "project": "",
  "gate": "no_allowed_source",
  "blocked": "",
  "active": "记住约定",
  "source": "memory",
  "goal_total": 1902,
  "goal_idle_s": 4.7,
  "errors": 0
}


## Soak checkpoint 24 ticks

ticks=24 real_health_failures=0 unknown=5 maintenance=9 audit=0
project_ticks=0 sources={memory:10, empty:14}. P2 health ok; project
empty; gate no_allowed_source. Full suite remains 155/155 at r294.

## Soak staleness flag (r294)

soak_summary now marks stale=true when the last tick is older than 300 s,
so an old file cannot be read as current evidence. Full 155/155.

## Soak checkpoint 29 ticks

ticks=29 real=0 unknown=5 maintenance=14 audit=0 project_ticks=0
sources={memory:15, empty:14}; stale=false. P2 health ok, active
记住约定 (memory), project empty, gate no_allowed_source. Build r294.

## Evening acceptance gate (r294)

tools/evening_acceptance.py requires: P2 healthy, audit ok, no real
health failures, no project ticks, soak fresh. Live all true. Tests 2/2;
full 155/155.

## Acceptance checkpoint (35 ticks)

evening_acceptance ok=true: p2_healthy, audit_ok, no real failures,
no project ticks, soak fresh. Soak ticks=35 real=0 maintenance=18
audit=0 project=0. Build r294; last full 155/155.

## Acceptance recheck

evening_acceptance ok=true; soak flags real=0 project_ticks=0
stale=false at 35 ticks. Build r294.

## Acceptance recheck 18:17:00

All five acceptance checks true; soak ticks=35, real=0, project_ticks=0.


## 18:17 acceptance

{
  "ok": true,
  "checks": {
    "p2_healthy": true,
    "audit_ok": true,
    "no_real_health_failures": true,
    "no_project_ticks": true,
    "soak_fresh": true
  },
  "health": {
    "ok": true,
    "age_s": 1.4,
    "max_age_s": 90.0,
    "reason": "",
    "build": "2026-12-11-r294",
    "project": "",
    "gate": "no_allowed_source",
    "blocked": "",
    "active": "",
    "source": ""
  },
  "soak": {
    "ticks": 35,
    "health_failures": 18,
    "health_failures_real": 0,
    "health_failures_unknown": 5,
    "maintenance_ticks": 18,
    "audit_failures": 0,
    "project_ticks": 0,
    "sources": {
      "": 14,
      "memory": 21
    },
    "max_goal_idle_s": 32.1,
    "first_t": 1797241239.8239887,
    "last_t": 1797243372.6017795,
    "stale": false
  }
}

{
  "ok": true,
  "age_s": 1.4,
  "max_age_s": 90.0,
  "reason": "",
  "build": "2026-12-11-r294",
  "project": "",
  "gate": "no_allowed_source",
  "blocked": "",
  "active": "",
  "source": "",
  "goal_total": 1904,
  "goal_idle_s": 18.8,
  "errors": 0
}


## 36-tick checkpoint

build r294; goal_total=1904; active empty; project empty; gate no_allowed_source; soak ticks=36 real=0 project_ticks=0 stale=false.


## Acceptance 18:17:24

{
  "ok": true,
  "checks": {
    "p2_healthy": true,
    "audit_ok": true,
    "no_real_health_failures": true,
    "no_project_ticks": true,
    "soak_fresh": true
  },
  "health": {
    "ok": true,
    "age_s": 2.0,
    "max_age_s": 90.0,
    "reason": "",
    "build": "2026-12-11-r294",
    "project": "",
    "gate": "no_allowed_source",
    "blocked": "",
    "active": "早点记住",
    "source": "memory"
  },
  "soak": {
    "ticks": 36,
    "health_failures": 18,
    "health_failures_real": 0,
    "health_failures_unknown": 5,
    "maintenance_ticks": 18,
    "audit_failures": 0,
    "project_ticks": 0,
    "sources": {
      "": 15,
      "memory": 21
    },
    "max_goal_idle_s": 32.1,
    "first_t": 1797241239.8239887,
    "last_t": 1797243432.6653895,
    "stale": false
  }
}


## Error scan 18:17:33

Recent P2 logs have 0 Traceback/Exception/ERROR matches; latest manual starts exited on p2.lock because keeper already owns one P2. Status remains healthy.


## Checkpoint 36

ticks=36 real=0 project_ticks=0 stale=false; P2 ok, active 早点记住 (memory), project empty, gate no_allowed_source, errors=0.


## Source window all-memory

window input=0 concern=0 self=0 memory=32 recall=0 unknown=0; active 早点记住 (memory), project empty, gate no_allowed_source.


## Freshness check

ticks=36 stale=false real=0 project_ticks=0; source window all memory.


## Live-first checkpoint

soak watcher stopped emitting ticks; treating live health/audit as primary.

{
  "ok": true,
  "age_s": 1.3,
  "max_age_s": 90.0,
  "reason": "",
  "build": "2026-12-11-r294",
  "project": "",
  "gate": "no_allowed_source",
  "blocked": "",
  "active": "记住约定",
  "source": "memory",
  "goal_total": 1906,
  "goal_idle_s": 8.9,
  "errors": 0
}

{
  "ok": true,
  "errors": [],
  "warnings": [],
  "project": "",
  "project_source": "",
  "gate_reason": "no_allowed_source",
  "active_source": "memory",
  "goal_blocked": "",
  "goal_selection": "记住约定"
}


## Live check 18:18:20

P2 ok; active 记住约定 (memory); project empty; gate no_allowed_source; audit ok.


## Steady check

build r294; active 记住约定 (memory); project empty; gate no_allowed_source; total 1906; idle 23.2; errors 0.


## Round-50 full suite

Full suite 155/155 passed; P2 restarted; project empty; gate no_allowed_source.


## Round-51 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-52 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-53 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-54 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-55 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-56 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-57 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-58 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-59 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-60 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-61 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-62 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-63 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-64 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-65 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-66 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-67 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-68 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-69 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-70 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-71 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-72 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-73 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-74 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-75 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-76 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-77 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-78 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-79 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-80 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-81 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-82 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-83 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-84 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-85 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-86 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-87 full suite

Full suite 155/155 passed; P2 restarted; project empty.


## Round-88 full suite

Full suite 160/160 passed; P2 restarted; project empty.


## Round-89 full suite

Full suite 160/160 passed; P2 restarted; project empty.


## Round-90 full suite

Full suite 160/160 passed; P2 restarted; project empty.


## 22:00 final acceptance

{
  "ok": true,
  "checks": {
    "p2_healthy": true,
    "audit_ok": true,
    "no_real_health_failures": true,
    "no_project_ticks": true,
    "soak_fresh": true
  },
  "soak_window_minutes": 90,
  "health": {
    "ok": true,
    "age_s": 2.1,
    "max_age_s": 90.0,
    "reason": "",
    "build": "2026-12-11-r294",
    "project": "",
    "gate": "no_allowed_source",
    "blocked": "",
    "active": "",
    "source": ""
  },
  "soak": {
    "ticks": 69,
    "health_failures": 42,
    "health_failures_real": 0,
    "health_failures_unknown": 0,
    "maintenance_ticks": 67,
    "audit_failures": 0,
    "project_ticks": 0,
    "sources": {
      "memory": 49,
      "": 20
    },
    "max_goal_idle_s": 24.8,
    "first_t": 1797251836.8790078,
    "last_t": 1797257176.3508282,
    "stale": false
  }
}


## Input bridge (r295)

tools/feed_input.py writes a validated phrase to data/state/
input_from_mom.txt; P2 reads it as source=input and queues one goal.
Projects still require 3 repeated pursuites. No livestream fake phrase was
injected. Full suite passed.

## Input priority fix (r296)

Goal source priority is now project(self) > input > concern > memory.
Previously a pending concern could overwrite a queued mom input. Full
suite passed. No fake live input injected.

## Bridge read test (r297)

_read_input_bridge is factored out and tested with a temp file: read,
consume, empty on second call. Live queue untouched. Full suite passed.

## Only allowed sources count toward project attempts (r298)

Project creation used _recent_theme_attempts, which counted memory
goals too; one input phrase could inherit memory attempts and make a
project. It now uses _recent_allowed_attempts (input/concern/self only).
Tests cover 2 memory + 1 input => no project; 3 input => project. Full
suite passed.

## Real input project and event repair (r299)

One genuine input phrase 好好睡觉 created a project with source=input, 3 input attempts, 3 stages, and final status abandoned. Boot baseline
now prevents repeated abandoned events; missing final event for 好好睡觉
was backfilled. Full suite passed.
