# Night work board — 2026-12-09

## Mission

Keep building a no-LLM, restart-continuous cognitive system in `shiro_alice`
until the user wakes, the machine stops, or the tasks complete. One verified
task per round; commit; update this board.

## Battery / environment

- 2026-12-09 23:06: `EstimatedChargeRemaining=100`, `BatteryStatus=2` (AC).
- It will not naturally die from battery while plugged in. Do not claim a
  battery-death run.

## Must do (ordered)

- [x] Verify live cognitive persistence: P2 saves, restarts, loads
      `data/state/cognitive_cycle.json`.
- [ ] Run full suite; commit persistence.
- [x] Run a no-input continuous probe (minutes-scale, not fabricated hours):
      internal steps continue, no forced speech, no LLM calls.
- [x] Implement a first `concern` representation from prediction error /
      unresolved input, not from prompts or health thresholds.
- [x] Add tests: concern survives restart; input alone does not force output.
- [x] Connect concern to P2 prediction errors (live `prediction:region`).
- [x] Add `RECONCILE` mental action: accepts observed state, resolves the
      highest-tension concern, does not speak.
- [x] Gate EXPRESS on an unresolved concern: no concern, no expression.
- [x] Live concern-gated check: restored step=998, `prediction:region`
      unresolved, P2 expressed `抱抱抱抱`; no stderr.
- [x] Full suite after persistence/concern changes: 124/124.
- [x] Concern lifecycle: correct prediction auto-resolves; EXPRESS closes
      when the concern resolves.
- [x] Concern capacity/forgetting: pool bounded (default 16; test 8).
- [x] Loaded concern pool also trimmed to capacity.
- [x] Full suite after load-trim: 124/124.
- [!] Live concern observation at 2026-12-10 02:54: step 6456, one
      `prediction:region` still unresolved, hits=1850, tension=1.0; last
      expression step 6454. This is a real finding: a persistent prediction
      error is not auto-resolving, so EXPRESS remains gated by a stale concern.
      Do not call this clean; next work is concern staleness/prediction source.
- [x] Fix: repeated error now updates `expected` (not only `actual`), so a
      later matching prediction can auto-resolve. Tests 9/9.
- [x] Read-only live-state check: concern hits=2001 unresolved; matching
      actual → `resolved=True`, unresolved list empty, EXPRESS still closed.
      No live-state file was modified.
- [x] Habituation: repeated conflict (hits=12) accepts the latest actual as
      expected and resolves, instead of staying permanent.
- [x] Live after restart: step 8246 unresolved 1 → step 8274 unresolved 0,
      resolved 1; no permanent gate.
- [x] Read-only observer: `tools/observe_cognitive.py` (no writes).
- [x] Backup: `data/backup_night_20261210_0254` includes l5/cognitive/grounded.
- [ ] P2/P4 cold restart with the final code (deferred: low battery).
- [ ] Stop honestly when no concrete task remains; do not busy-loop.
- [ ] Connect concern to mental actions; expression remains optional.
- [ ] Update docs with evidence and limits.

## Reference only (read, do not copy code)

- `C:\Users\杨\Documents\digital-life-core-review`: state/gap lifecycle,
  approval/sandbox engineering. It is TypeScript/DSH and LLM-driven; do not
  port its LLM action executor.
- `C:\neolaunchertest\3\bot-3021443116\shiromo\developed\方向_长线总纲.md`:
  continuous spontaneous, brain/body split, 余响. AGPL; reference concepts only.
- `C:\neolaunchertest\3\bot-3021443116\shiromo\plugins\cognitive_core\意识.txt`:
  philosophical reference, not implementation.
- Current shiro_alice docs:
  - `docs/2026-12-09_cognitive_cycle.md`
  - `docs/2026-12-09_cognitive_route.md`
  - `docs/2026-12-09_learned_expression_plan.md`

## Stop rules

- Never introduce an LLM as identity or dependency.
- Never use energy/health thresholds as the success criterion.
- Never call preset phrases "her speech".
- Only modify `shiro_alice`; never `shiro` or `shiromo`.
- If a test fails, record it; do not hide it.
- Keep `keeper.hold` only during controlled tests; remove it afterward.
- If no concrete task remains, stop honestly; do not busy-loop.

## Next on resume

1. Read this file.
2. Check `git status`, battery, P2/P4 processes, `data/state/cognitive_cycle.json`.
3. Continue the first unchecked item.
