"""Minimal dialogue loops: conversational memory and output gating."""
from __future__ import annotations

import copy
import json
import random
import re
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from src.L5_cognition.lexicon import canonicalize
from src.L5_cognition import external_lexicon
from src.L6_expression.learned import LanguageLearner, tokens

PROBE_MARKER = "#probe#"
STOP_TOKENS = set("吗了呀的在我你他她它们是不也就都还又很太这个嘛呢吧啊好")
# Safety bounds against runaway repeated self-output corrupting dialogue memory
# (observed 2026-12-20: 193 identical 3.4M-char turns + last_output froze P2 in
# goal_phrase/select_goal_text). Normal spoken turns are short (~12 chars).
MAX_SPOKEN_TEXT_CHARS = 512
MAX_HEARD_TEXT_CHARS = 4096
MAX_STORED_TURN_TEXT_CHARS = 4096
MAX_GOAL_PHRASE_INPUT_CHARS = 4096


def is_repetitive_text(text: str) -> bool:
    """Detect long runaway repetition (e.g. the same short phrase repeated
    hundreds of times). Normal short utterances are never flagged."""
    s = str(text or "").strip()
    if len(s) < 80:
        return False
    compact = "".join(ch for ch in s if not ch.isspace() and ch not in "/|,，。…、")
    if len(compact) >= 64 and len(set(compact)) <= 24:
        return True
    try:
        import zlib
        raw = s.encode("utf-8")
        if len(raw) >= 160 and len(zlib.compress(raw, 6)) / len(raw) < 0.30:
            return True
    except Exception:  # noqa: BLE001
        pass
    return False


def clean_candidate(text: str | None, max_repeat: int = 2,
                    min_tokens: int = 0) -> str | None:
    if not text:
        return None
    if is_repetitive_text(str(text)):
        return None
    out = []
    repeats = 0
    for ch in str(text):
        if out and ch == out[-1]:
            repeats += 1
        else:
            repeats = 0
        if repeats < max_repeat:
            out.append(ch)
    cleaned = "".join(out) or None
    if cleaned is not None:
        ts = tokens(cleaned)
        if ts and all(t.isdigit() for t in ts):
            return None
    if cleaned is not None and min_tokens and len(tokens(cleaned)) < min_tokens:
        return None
    return cleaned


def self_candidate_ok(text: str | None) -> bool:
    """Autonomous output floor: at least 3 chars and 3 distinct chars."""
    text = str(text or "")
    return len(text) >= 3 and len(set(text)) >= 3


def sample_leading(language: LanguageLearner, rng, text: str,
                   max_tokens: int = 2) -> str | None:
    ts = tokens(text)
    if not ts or ts[0] not in language.unigram:
        return None
    out = [ts[0]]
    cur = ts[0]
    for _ in range(max(0, max_tokens - 1)):
        row = language.bigram.get(cur, {})
        nxt = language._pick(row, rng)
        if nxt is None:
            break
        out.append(nxt)
        cur = nxt
    return "".join(out) if len(out) >= 2 else None


@dataclass
class SpontaneityPolicy:
    min_interval_s: float = 12.0
    input_quiet_s: float = 8.0
    last_spontaneous: float = -1e9
    last_input: float = -1e9

    def note_input(self, now: float) -> None:
        self.last_input = float(now)

    def allow(self, now: float) -> bool:
        now = float(now)
        return (now - self.last_spontaneous >= self.min_interval_s
                and now - self.last_input >= self.input_quiet_s)

    def mark_spoke(self, now: float) -> None:
        self.last_spontaneous = float(now)


@dataclass
class DialogueMemory:
    capacity: int = 256
    turns: deque = field(default_factory=lambda: deque(maxlen=256))
    last_heard: str = ""
    last_output: str = ""
    last_source: str = ""
    continuity: str = ""
    evicted: int = 0
    evicted_rows: deque = field(default_factory=lambda: deque(maxlen=64))
    anchors: deque = field(default_factory=lambda: deque(maxlen=64))
    archive_path: str = ""
    archive_index_path: str = ""
    archive_index: dict = field(default_factory=dict)
    consolidation_buffer: deque = field(default_factory=lambda: deque(maxlen=8))
    consolidated: deque = field(default_factory=lambda: deque(maxlen=64))
    self_output_history: deque = field(default_factory=lambda: deque(maxlen=64))
    memory_outcomes: dict = field(default_factory=dict)
    active_goal: dict = field(default_factory=dict)
    goal_history: deque = field(default_factory=lambda: deque(maxlen=32))
    goal_total: int = 0
    memory_reinforcements: int = 0
    goal_streak: dict = field(default_factory=dict)
    project: dict = field(default_factory=dict)
    project_history: deque = field(default_factory=lambda: deque(maxlen=16))
    project_cooldown: int = 0
    project_gate: dict = field(default_factory=dict)
    goal_selection_diag: dict = field(default_factory=dict)
    preset_themes: list = field(default_factory=list)
    action_prior: dict = field(default_factory=dict)
    semantic_memory: dict = field(default_factory=dict)
    respect_suite_lock: bool = False
    defer_consolidation: bool = False

    def observe_statement(self, text: str) -> None:
        value = str(text or "").strip()
        if value:
            self.semantic_memory["last_statement"] = value

    def apply_correction(self, text: str) -> bool:
        value = str(text or "").strip()
        last = str(self.semantic_memory.get("last_statement", ""))
        match = re.search(
            r"不是(.+?)[，,]\s*(?:是|而是)?(.+?)[。.!！]*$", value)
        if match:
            old, new = match.group(1).strip(), match.group(2).strip()
            if old and old in last:
                self.semantic_memory["last_statement"] = last.replace(
                    old, new, 1)
            elif new:
                self.semantic_memory["last_statement"] = new
            return True
        if value.startswith("不对") or value.startswith("不是"):
            parts = re.split(r"[，,]", value, maxsplit=1)
            if len(parts) == 2 and parts[1].strip():
                self.semantic_memory["last_statement"] = parts[1].strip()
                return True
        return False

    def resolve_reference(self, text: str) -> str:
        value = str(text or "")
        original = value
        agent = theme = ""
        match = re.search(
            r"([\u4e00-\u9fa5A-Za-z]{1,8}?)(?:把|将)"
            r"([^，。！？]{1,8}?)"
            r"(?:放|拿|丢|给|关|开|收|整理|端|搬|送|递|摆|移|推|拉|抱|举)", value)
        if not match:
            match = re.search(
                r"([\u4e00-\u9fa5A-Za-z]{1,8}?)"
                r"(?:看见|看到|有|拿着|带回|买了|吃了|"
                r"拿起|翻开|打开|放下|合上|盖上)"
                r"([^，。！？]{1,8})", value)
        if match:
            agent, theme = match.group(1).strip(), match.group(2).strip()
            self.semantic_memory["agent"] = agent
            self.semantic_memory["theme"] = theme
            frames = list(self.semantic_memory.get("frames") or [])
            frames.append({"text": original, "agent": agent,
                           "theme": theme})
            self.semantic_memory["frames"] = frames[-20:]
        else:
            agent = str(self.semantic_memory.get("agent", ""))
            theme = str(self.semantic_memory.get("theme", ""))
        if agent:
            value = value.replace("她", agent).replace("他", agent)
        if theme:
            value = value.replace("它", theme)
        return value

    def answer_followup(self, query: str) -> str:
        value = str(query or "")
        frames = list(self.semantic_memory.get("frames") or [])
        if any(word in value for word in
               ("刚才", "上一句", "你说什么", "说的是什么")):
            return str(self.semantic_memory.get("last_statement", ""))
        if "谁" in value and frames:
            return str(frames[-1].get("agent", ""))
        if any(name in value for name in
               (str(f.get("agent", "")) for f in frames)):
            for frame in reversed(frames):
                if str(frame.get("agent", "")) in value:
                    return str(frame.get("theme", ""))
        if "什么" in value and frames:
            return str(frames[-1].get("theme", ""))
        return ""

    def _consolidate_evicted(self, row: dict) -> None:
        """Extractive consolidation, not summarization: keep the highest
        salience members of each 8-row eviction batch."""
        self.consolidation_buffer.append(dict(row))
        if not self.defer_consolidation:
            self.flush_consolidation()

    def flush_consolidation(self) -> dict | None:
        if len(self.consolidation_buffer) < 8:
            return None
        batch = list(self.consolidation_buffer)
        selected = sorted(
            batch, key=lambda r: float(r.get("salience", 0) or 0),
            reverse=True)[:3]
        texts = [str(r.get("text", "")) for r in selected if r.get("text")]
        trace = None
        if texts:
            trace = {
                "role": "trace",
                "text": " / ".join(texts),
                "salience": sum(float(r.get("salience", 0) or 0)
                                for r in selected),
                "provenance": "consolidated",
                "members": len(batch),
            }
            self.consolidated.append(trace)
        self.consolidation_buffer.clear()
        return trace

    def _index_archive_text(self, text: str) -> None:
        raw = str(text or "")
        # Maintenance 2026-12-21: keep old repetitive rows bounded, and stop
        # rewriting the whole archive index on every eviction (the 625MB
        # rewrite caused multi-GB memory spikes). Flush every 10 evictions.
        stored = raw[:512]
        for token in set(tokens(raw)):
            rows = self.archive_index.setdefault(token, [])
            if stored not in rows:
                rows.append(stored)
                if len(rows) > 8:
                    del rows[:-8]
        if self.archive_index_path and int(self.evicted) % 10 == 0:
            try:
                p = Path(self.archive_index_path)
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(json.dumps(self.archive_index, ensure_ascii=False),
                             encoding="utf-8")
            except OSError:
                pass

    def anchor(self, text: str, role: str = "heard") -> None:
        text = str(text or "").strip()
        if not text:
            return
        if any(str(r.get("text", "")) == text for r in self.anchors):
            return
        self.anchors.append({"role": str(role), "text": text})

    @staticmethod
    def _text_similarity(a: str, b: str) -> float:
        x = str(a or "").strip()
        y = str(b or "").strip()
        if not x or not y:
            return 0.0
        if x == y:
            return 1.0
        if len(x) < 2 or len(y) < 2:
            return 0.0
        bx = {x[i:i + 2] for i in range(len(x) - 1)}
        by = {y[i:i + 2] for i in range(len(y) - 1)}
        return len(bx & by) / max(1, len(bx | by))

    def reinforce(self, text: str, delta: float = 1.0) -> int:
        """Reweight the most textually related traces, bounded to five."""
        text = str(text or "")
        if len(text) < 3:
            return 0
        scored = []
        for rows in (self.anchors, self.consolidated, self.turns):
            for row in rows:
                score = self._text_similarity(text, str(row.get("text", "")))
                if score >= 0.30:
                    scored.append((score, row))
        scored.sort(key=lambda item: item[0], reverse=True)
        count = 0
        for _score, row in scored[:5]:
            row["salience"] = max(
                0.0, float(row.get("salience", 0) or 0) + delta)
            count += 1
        self.memory_reinforcements = int(
            self.memory_reinforcements) + int(count)
        return count

    def record_memory_outcome(self, text: str, reward: float,
                              action: str = "",
                              prediction_error: float | None = None) -> None:
        """Learn what a recalled memory was followed by."""
        key = str(text or "")[:80]
        if not key:
            return
        row = self.memory_outcomes.setdefault(
            key, {"n": 0, "mean": 0.0, "last_action": ""})
        row["n"] = int(row.get("n", 0)) + 1
        row["mean"] = float(row.get("mean", 0.0)) + (
            float(reward) - float(row.get("mean", 0.0))) / row["n"]
        row["last_action"] = str(action)
        if prediction_error is not None:
            row["error_sum"] = float(row.get("error_sum", 0.0)) + float(
                prediction_error)
            row["mean_error"] = row["error_sum"] / row["n"]
        by_action = row.setdefault("by_action", {})
        arow = by_action.setdefault(str(action), {"n": 0, "mean": 0.0})
        arow["n"] = int(arow.get("n", 0)) + 1
        arow["mean"] = float(arow.get("mean", 0.0)) + (
            float(reward) - float(arow.get("mean", 0.0))) / arow["n"]
        if prediction_error is not None:
            arow["error_sum"] = float(arow.get("error_sum", 0.0)) + float(
                prediction_error)
            arow["mean_error"] = arow["error_sum"] / arow["n"]

    def memory_action_value(self, text: str, action: str) -> float | None:
        row = self.memory_outcomes.get(str(text or "")[:80])
        if not row:
            return None
        arow = (row.get("by_action") or {}).get(str(action))
        if not arow or int(arow.get("n", 0)) <= 0:
            return None
        return float(arow.get("mean", 0.0))

    def memory_error_value(self, text: str, action: str) -> float | None:
        row = self.memory_outcomes.get(str(text or "")[:80])
        if not row:
            return None
        arow = (row.get("by_action") or {}).get(str(action))
        if not arow or int(arow.get("n", 0)) <= 0 or "mean_error" not in arow:
            return None
        return float(arow["mean_error"])

    def best_memory_error_action(self, text: str) -> tuple[str, float] | None:
        row = self.memory_outcomes.get(str(text or "")[:80])
        if not row:
            return None
        items = [(str(a), float(v["mean_error"]))
                 for a, v in (row.get("by_action") or {}).items()
                 if int(v.get("n", 0)) > 0 and "mean_error" in v]
        return min(items, key=lambda kv: kv[1]) if items else None

    def best_memory_action(self, text: str) -> tuple[str, float] | None:
        row = self.memory_outcomes.get(str(text or "")[:80])
        if not row:
            return None
        items = [(str(a), float(v.get("mean", 0.0)))
                 for a, v in (row.get("by_action") or {}).items()
                 if int(v.get("n", 0)) > 0]
        if not items:
            return None
        return max(items, key=lambda kv: kv[1])

    def sanitize_outcomes(self, max_abs: float = 1.0) -> int:
        """Drop legacy/unbounded rewards; relative rewards live in [-1,1]."""
        bad = [k for k, v in self.memory_outcomes.items()
               if not isinstance(v, dict)
               or abs(float(v.get("mean", 0.0))) > max_abs]
        for k in bad:
            self.memory_outcomes.pop(k, None)
        return len(bad)

    def expected_memory_outcome(self, text: str) -> float | None:
        row = self.memory_outcomes.get(str(text or "")[:80])
        if not row or int(row.get("n", 0)) <= 0:
            return None
        return float(row.get("mean", 0.0))

    def _need_noise_tolerance(self, window: int = 20) -> float:
        vals = []
        for g in list(self.goal_history)[-int(window):]:
            if g.get("need_scale") != "median":
                continue
            d = g.get("need_delta")
            if d is not None:
                vals.append(abs(float(d)))
        if not vals:
            return 0.0
        vals.sort()
        return float(vals[len(vals) // 2]) * 0.5

    def start_goal(self, text: str, before_tension: float,
                   horizon: int = 5, source: str = "memory",
                   need_before: float | None = None) -> dict:
        if self.active_goal:
            return self.active_goal
        goal = {"text": str(text or "")[:80],
                "before": float(before_tension),
                "need_before": float(
                    before_tension if need_before is None else need_before),
                "need_tolerance": self._need_noise_tolerance(),
                "need_scale": "median",
                "horizon": int(horizon),
                "attempts": 1,
                "source": str(source or "memory"),
                "created": datetime.now(timezone.utc).isoformat()}
        self.active_goal = goal
        self.goal_total = int(self.goal_total) + 1
        return goal

    @staticmethod
    def _negated(text: str) -> bool:
        return any(ch in str(text or "")
                   for ch in ("不", "别", "未", "没", "无", "勿", "莫"))

    @staticmethod
    def _related_text(a: str, b: str) -> bool:
        x = str(a or "")
        y = str(b or "")
        if not x or not y:
            return False
        if DialogueMemory._negated(x) != DialogueMemory._negated(y):
            return False
        x = canonicalize(x)
        y = canonicalize(y)
        if x == y:
            return True
        if external_lexicon.related(x, y):
            return True
        sx, sy = set(x), set(y)
        return len(sx & sy) / max(1, len(sx | sy)) >= 0.5

    def _recent_theme_success(self, text: str, window: int = 20) -> int:
        count = 0
        for g in list(self.goal_history)[-int(window):]:
            if (g.get("success")
                    and self._related_text(str(g.get("text", "")), text)):
                count += 1
        return count

    def _recent_theme_attempts(self, text: str, window: int = 20) -> int:
        count = 0
        for g in list(self.goal_history)[-int(window):]:
            if self._related_text(str(g.get("text", "")), text):
                count += 1
        return count

    @staticmethod
    def clean_project_theme(text: str) -> bool:
        phrase = str(text or "").strip()
        meta = ("我在把", "我正在", "我把", "我刚", "我放弃",
                "我想把", "我在做")
        return bool(
            2 <= len(phrase) <= 18
            and len(set(phrase)) >= 2
            and not phrase.startswith(meta)
            and not any(q in phrase for q in
                        ("吗", "?", "？", "什么", "怎么", "哪")))

    def ensure_project_from_recent(self) -> bool:
        """Create a project from repeated pursuit, avoiding the last theme.

        Successes are not required: a project is something she keeps doing.
        """
        if self.project:
            self.project_gate = {"reason": "active_project"}
            return False
        recent = list(self.goal_history)[-20:]
        if not recent:
            self.project_gate = {"reason": "no_recent"}
            return False
        last_project = ""
        if self.project_history:
            last_project = str(self.project_history[-1].get("text", ""))
        chosen = ""
        blocked = {"source": 0, "meta": 0, "preset": 0,
                   "repeat": 0, "last": 0}
        for g in reversed(recent):
            text = str(g.get("text", ""))
            if g.get("source") not in ("input", "concern", "self"):
                blocked["source"] += 1
                continue
            if not self.clean_project_theme(text):
                blocked["meta"] += 1
                continue
            if text in self.preset_themes:
                blocked["preset"] += 1
                continue
            if not self._project_has_evidence(text):
                blocked["repeat"] += 1
                continue
            if self.project_history and any(
                    self._related_text(text, str(p.get("text", "")))
                    for p in list(self.project_history)[-16:]):
                blocked["last"] += 1
                continue
            chosen = text
            chosen_source = str(g.get("source", "memory"))
            break
        if not chosen:
            self.project_gate = {
                "reason": ("no_allowed_source"
                           if blocked["source"] == len(recent)
                           else "no_repeat"),
                "blocked": blocked,
            }
            return False
        self.project_gate = {
            "reason": "created",
            "text": chosen,
            "source": chosen_source,
        }
        self.project = {
            "text": chosen,
            "source": chosen_source,
            "created": datetime.now(timezone.utc).isoformat(),
            "goals": 0,
            "successes": 0,
            "failures": 0,
            "closures": 0,
            "unresolved": 0,
            "progress": 0.0,
            "stages": [],
        }
        return True

    def _recent_allowed_attempts(self, text: str, window: int = 20) -> int:
        count = 0
        for g in list(self.goal_history)[-int(window):]:
            if str(g.get("source", "")) not in (
                    "input", "concern", "self"):
                continue
            if self._related_text(str(g.get("text", "")), text):
                count += 1
        return count

    def _recent_allowed_success(self, text: str, window: int = 20) -> int:
        count = 0
        for g in list(self.goal_history)[-int(window):]:
            if str(g.get("source", "")) not in (
                    "input", "concern", "self"):
                continue
            if (g.get("success")
                    and self._related_text(str(g.get("text", "")), text)):
                count += 1
        return count

    def _goal_need_resolved(self, goal: dict) -> bool:
        value = goal.get("need_resolved")
        return bool(goal.get("success")) if value is None else bool(value)

    def _recent_allowed_closures(self, text: str,
                                 window: int = 20) -> int:
        count = 0
        for g in list(self.goal_history)[-int(window):]:
            if str(g.get("source", "")) not in (
                    "input", "concern", "self"):
                continue
            if (self._goal_need_resolved(g)
                    and self._related_text(str(g.get("text", "")), text)):
                count += 1
        return count

    def _project_has_evidence(self, text: str) -> bool:
        attempts = self._recent_allowed_attempts(text)
        return attempts >= 3 or (
            attempts >= 2 and self._recent_allowed_closures(text) >= 1)

    def _note_project(self, goal: dict) -> bool:
        if not self.project:
            return False
        if not self._related_text(self.project.get("text", ""),
                                  goal.get("text", "")):
            return False
        self.project["goals"] = int(self.project.get("goals", 0)) + 1
        self.project["progress"] = float(
            self.project.get("progress", 0.0)) + float(
                goal.get("reward", 0.0) or 0.0)
        if goal.get("success"):
            self.project["successes"] = int(
                self.project.get("successes", 0)) + 1
        else:
            self.project["failures"] = int(
                self.project.get("failures", 0)) + 1
        stages = list(self.project.get("stages") or [])
        _need_resolved = goal.get("need_resolved")
        if _need_resolved is None:
            _need_resolved = bool(goal.get("success", False))
        stages.append({
            "text": str(goal.get("text", "")),
            "success": bool(goal.get("success", False)),
            "reward": round(float(goal.get("reward", 0.0) or 0.0), 6),
            "need_before": goal.get("need_before"),
            "need_after": goal.get("need_after"),
            "need_delta": goal.get("need_delta"),
            "prediction_error": goal.get("prediction_error"),
            "need_resolved": bool(_need_resolved),
            "t": datetime.now(timezone.utc).isoformat(),
        })
        self.project["stages"] = stages[-12:]
        closures = sum(1 for s in self.project["stages"]
                       if s.get("need_resolved"))
        unresolved = len(self.project["stages"]) - closures
        self.project["closures"] = closures
        self.project["unresolved"] = unresolved
        if closures >= 2:
            done = dict(self.project)
            done["status"] = "completed"
            done["ended"] = datetime.now(timezone.utc).isoformat()
            self.project_history.append(done)
            self.project = {}
            self.project_cooldown = 2
            return True
        if unresolved >= 3:
            done = dict(self.project)
            done["status"] = "abandoned"
            done["ended"] = datetime.now(timezone.utc).isoformat()
            self.project_history.append(done)
            self.project = {}
            self.project_cooldown = 2
            return True
        return False

    def settle_goal(self, after_tension: float, action: str,
                    need_after: float | None = None) -> dict:
        goal = dict(self.active_goal or {})
        if not goal:
            return {}
        before = float(goal.get("before", 0.0))
        reward = ((before - float(after_tension))
                  / max(1.0, abs(before)))
        goal["reward"] = max(-1.0, min(1.0, reward))
        _need_after = float(after_tension if need_after is None else need_after)
        _need_before = float(goal.get("need_before", before))
        goal["need_before"] = _need_before
        goal["need_after"] = _need_after
        goal["need_delta"] = _need_before - _need_after
        goal["prediction_error"] = float(after_tension) - float(before)
        _tol = float(goal.get("need_tolerance") or 0.0)
        goal["need_resolved"] = (
            _need_before - _need_after) > _tol
        goal["success"] = goal["reward"] >= 0.001
        goal["action"] = str(action)
        arow = self.action_prior.setdefault(
            str(action), {"n": 0, "success": 0.0})
        arow["n"] = int(arow.get("n", 0)) + 1
        arow["success"] = float(arow.get("success", 0.0)) + (
            1.0 if goal["success"] else 0.0)
        arow["error_sum"] = float(arow.get("error_sum", 0.0)) + float(
            goal.get("prediction_error", 0.0) or 0.0)
        arow["mean_error"] = arow["error_sum"] / max(1, arow["n"])
        self.goal_history.append(goal)
        if goal["success"]:
            _prev = str(self.goal_streak.get("text", ""))
            _cur = str(goal["text"])
            _same = False
            if _prev:
                _a = set(_prev)
                _b = set(_cur)
                _same = (_prev == _cur
                         or len(_a & _b) / max(1, len(_a | _b)) >= 0.5)
            if _same:
                self.goal_streak["count"] = int(
                    self.goal_streak.get("count", 0)) + 1
                self.goal_streak["text"] = _cur
            else:
                self.goal_streak = {"text": _cur, "count": 1}
        else:
            self.goal_streak = {}
        _project_ended = self._note_project(goal)
        if (not self.project and not _project_ended
                and int(self.project_cooldown) <= 0
                and str(goal.get("source", "")) in (
                    "input", "concern", "self")
                and not (self.project_history and self._related_text(
                    str(self.project_history[-1].get("text", "")),
                    str(goal["text"])))
                and (self._recent_allowed_closures(
                    str(goal["text"])) >= 2
                     or self._project_has_evidence(
                         str(goal["text"])))):
            self.project = {
                "text": str(goal["text"]),
                "source": str(goal.get("source", "memory")),
                "created": datetime.now(timezone.utc).isoformat(),
                "goals": 0,
                "successes": 0,
                "failures": 0,
                "closures": 0,
                "unresolved": 0,
                "progress": 0.0,
                "stages": [],
            }
        if not _project_ended and self.project_cooldown > 0:
            self.project_cooldown = int(self.project_cooldown) - 1
        if goal.get("need_resolved") or int(goal.get("attempts", 1)) >= 3:
            self.active_goal = {}
        else:
            self.active_goal = {
                "text": goal["text"],
                "before": float(after_tension),
                "need_before": _need_after,
                "need_tolerance": goal.get("need_tolerance", 0.0),
                "need_scale": goal.get("need_scale", "median"),
                "horizon": int(goal.get("horizon", 5)),
                "attempts": int(goal.get("attempts", 1)) + 1,
                "source": goal.get("source", "memory"),
                "created": goal.get("created"),
            }
        return goal

    def action_prior_value(self, action: str) -> float | None:
        row = self.action_prior.get(str(action))
        if not row or int(row.get("n", 0)) <= 0:
            return None
        return float(row.get("success", 0.0)) / int(row["n"])

    def best_prior_action(self, min_n: int = 3) -> tuple[str, float] | None:
        items = []
        for a, row in self.action_prior.items():
            if int(row.get("n", 0)) >= min_n:
                items.append((str(a), float(row["success"]) / int(row["n"])))
        return max(items, key=lambda kv: kv[1]) if items else None

    def best_error_action(self, min_n: int = 3) -> tuple[str, float] | None:
        items = []
        for a, row in self.action_prior.items():
            if (int(row.get("n", 0)) >= min_n
                    and "mean_error" in row):
                items.append((str(a), float(row["mean_error"])))
        return min(items, key=lambda kv: kv[1]) if items else None

    def self_narrative(self) -> str:
        """A stable, state-derived self line, not a random recombination."""
        if self.project:
            text = str(self.project.get("text", ""))
            if len(text) >= 3:
                return f"我在把{text}做成"
        active = str((self.active_goal or {}).get("text", ""))
        if len(active) >= 3:
            return f"我正在做{active}"
        for g in reversed(self.goal_history):
            if g.get("success") and g.get("text"):
                text = str(g.get("text"))
                if len(text) >= 3:
                    return f"我刚做成了{text}"
                break
        return ""

    def choose_goal_horizon(self, text: str,
                            default: int = 5) -> int:
        """How long to pursue a goal, learned from its own past outcomes."""
        key = str(text or "")[:80]
        if self.project and self._related_text(
                self.project.get("text", ""), key):
            return max(10, int(default))
        n = 0
        wins = 0
        for g in self.goal_history:
            if str(g.get("text", ""))[:80] == key:
                n += 1
                if g.get("success"):
                    wins += 1
        if wins >= 2:
            return 20 if (str(self.goal_streak.get("text", "")) == key
                          and int(self.goal_streak.get("count", 0)) >= 2) else 10
        if n >= 2 and wins == 0:
            return 3
        return int(default)

    @staticmethod
    def _goal_fragments(text: str) -> list[str]:
        raw = str(text or "")
        parts = [p.strip() for p in raw.split(" / ") if p.strip()]
        return parts or ([raw.strip()] if raw.strip() else [])

    def should_start_goal(self, text: str) -> bool:
        if self.project:
            return self._related_text(
                str(self.project.get("text", "")), text)
        if not self.project_history:
            return True
        last = str(self.project_history[-1].get("text", ""))
        return not self._related_text(last, text)

    def add_topic(self, text: str) -> bool:
        """Add one short non-question phrase as a goal/theme seed."""
        phrase = self.goal_phrase(str(text or ""))
        if not phrase:
            return False
        if phrase not in self.preset_themes:
            self.preset_themes.append(phrase)
        return False

    def _goal_source_rows(self) -> list[dict]:
        turns = list(self.turns)[-512:]
        return list(self.anchors) + list(self.consolidated) + turns

    def select_goal_text(self, explore: float = 0.2) -> str:
        """Pick a salient anchor/trace, boosted by past goal success.

        `explore` occasionally samples another salient candidate so a single
        successful goal does not become the only goal she can choose.
        """
        recent = {str(g.get("text", "")) for g in list(self.goal_history)[-5:]}
        outcomes = {}
        for g in self.goal_history:
            text = str(g.get("text", ""))
            if not text:
                continue
            row = outcomes.setdefault(text, [0, 0])
            row[0] += 1
            if g.get("success"):
                row[1] += 1
        last_success = ""
        for g in reversed(self.goal_history):
            if g.get("success") and g.get("text"):
                last_success = str(g.get("text"))
                break
        pool = []
        blocked = {"invalid": 0, "recent": 0, "preset": 0}
        for row in self._goal_source_rows():
            _raw = str(row.get("text", ""))
            _split = " / " in _raw
            for text in self._goal_fragments(_raw):
                if _split:
                    text = self.goal_phrase(text)
                elif not self.clean_project_theme(text):
                    text = ""
                if not text:
                    blocked["invalid"] += 1
                    continue
                if text in recent:
                    blocked["recent"] += 1
                    continue
                if text in self.preset_themes:
                    blocked["preset"] += 1
                    continue
                n, wins = outcomes.get(text, [0, 0])
                rate = (wins / n) if n else 0.5
                related = 0.0
                if last_success:
                    a = set(last_success)
                    b = set(text)
                    related = len(a & b) / max(1, len(a | b))
                project_bonus = 0.0
                if self.project and self._related_text(
                        self.project.get("text", ""), text):
                    project_bonus = 1.0
                stale_penalty = 0.0
                if self.project_history:
                    _last_project = str(
                        self.project_history[-1].get("text", ""))
                    if self._related_text(_last_project, text):
                        stale_penalty = 1.5
                score = (float(row.get("salience", 0) or 0)
                         + 2.0 * rate + 0.5 * related
                         + project_bonus - stale_penalty)
                pool.append((score, text))
        if not pool:
            for row in (list(self.anchors) + list(self.consolidated)
                        + list(self.turns)):
                text = str(row.get("text", "")).strip()
                text = self.goal_phrase(text) or (
                    text if self.clean_project_theme(text) else "")
                if (not text or text in self.preset_themes):
                    continue
                n, wins = outcomes.get(text, [0, 0])
                rate = (wins / n) if n else 0.5
                pool.append((float(row.get("salience", 0) or 0)
                             + 2.0 * rate, text))
        if not pool:
            self.goal_selection_diag = {
                "chosen": "", "pool": 0, "blocked": blocked}
            return ""
        if self.project_history:
            _last = str(self.project_history[-1].get("text", ""))
            _fresh = [item for item in pool
                      if not self._related_text(_last, item[1])]
            if _fresh:
                pool = _fresh
        rng = random.Random(len(self.goal_history) + len(pool))
        if len(pool) > 1 and rng.random() < max(0.0, min(1.0, explore)):
            chosen = rng.choice(pool)[1]
        else:
            chosen = max(pool, key=lambda item: item[0])[1]
        self.goal_selection_diag = {
            "chosen": chosen, "pool": len(pool), "blocked": blocked}
        return chosen

    @staticmethod
    @staticmethod
    def goal_phrase(text: str, max_chars: int = 18) -> str:
        raw = str(text or "")
        if len(raw) > MAX_GOAL_PHRASE_INPUT_CHARS:
            raw = raw[:MAX_GOAL_PHRASE_INPUT_CHARS]
        parts = [p.strip() for p in raw.split(" / ") if p.strip()]
        meta = ("我在把", "我正在", "我把", "我刚", "我放弃",
                "我想把", "我在做")
        for phrase in reversed(parts):
            if phrase.startswith(meta):
                continue
            if (len(phrase) >= 3 and len(set(phrase)) >= 2
                    and not any(q in phrase for q in
                                ("吗", "?", "？", "什么", "怎么", "哪"))):
                return phrase[:max_chars]
        return ""

    def decay(self, factor: float = 0.98) -> int:
        """Explicit decay operator: lower salience of ordinary turns."""
        factor = max(0.0, min(1.0, float(factor)))
        count = 0
        for row in self.turns:
            row["salience"] = float(row.get("salience", 0) or 0) * factor
            count += 1
        return count

    def scrub_presets(self, text: str) -> str:
        parts = [p.strip() for p in str(text or "").split(" / ") if p.strip()]
        kept = [p for p in parts
                if p not in self.preset_themes
                and not p.startswith(("我在把", "我正在", "我把", "我刚"))]
        return " / ".join(kept)

    def recombine(self, avoid: str | tuple = "") -> str:
        """Recombine fragments from two remembered texts (no LLM).

        `avoid` prevents recent self-outputs from repeating forever.
        """
        banned = {avoid} if isinstance(avoid, str) else set(avoid or ())
        banned.update(str(t) for t in self.self_output_history if t)
        for row in self.turns:
            if (row.get("role") == "said"
                    and str(row.get("provenance", "")).endswith(":memory")):
                text = str(row.get("text", ""))
                if text:
                    banned.add(text)
        merged_rows = {}
        for source in (self.anchors, self.consolidated, self.turns):
            for row in source:
                text = str(row.get("text", ""))
                if len(text) >= 2:
                    sal = float(row.get("salience", 0) or 0)
                    merged_rows[text] = max(merged_rows.get(text, -1.0), sal)
        rows = sorted(merged_rows.items(),
                      key=lambda item: (item[1], len(item[0])),
                      reverse=True)[:8]
        if len(rows) < 2:
            return ""
        pairs = []
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                pairs.append((i, j))
        pairs.sort(key=lambda ij: (
            -(rows[ij[0]][1] + rows[ij[1]][1])))
        for i, j in pairs:
            left = tokens(rows[i][0])[:2]
            right = tokens(rows[j][0])[:2]
            merged = []
            for token in left + right:
                if token not in merged:
                    merged.append(token)
            candidate = clean_candidate("".join(merged), min_tokens=2) or ""
            candidate = self.scrub_presets(candidate)
            if candidate and not any(
                    b and (b in candidate or candidate in b)
                    for b in banned):
                return candidate
        return ""

    def _append(self, row: dict) -> None:
        row = dict(row)
        row.setdefault("t", datetime.now(timezone.utc).isoformat())
        if isinstance(row.get("text"), str) and len(row["text"]) > MAX_STORED_TURN_TEXT_CHARS:
            row["text"] = row["text"][:MAX_STORED_TURN_TEXT_CHARS]
        if len(self.turns) >= self.capacity:
            rows = list(self.turns)
            # Salience-first eviction; keep high-salience early turns.
            victim = min(
                range(len(rows)),
                key=lambda i: (float(rows[i].get("salience", 0) or 0), i))
            old = rows[victim]
            del self.turns[victim]
            self.evicted += 1
            self.evicted_rows.append(dict(old))
            self._consolidate_evicted(old)
            if self.archive_path:
                try:
                    # The suite holds this lock while read-only tests inspect
                    # the archive; don't append from the live process then.
                    if (not self.respect_suite_lock
                            or not Path("data/state/suite.lock").exists()):
                        path = Path(self.archive_path)
                        path.parent.mkdir(parents=True, exist_ok=True)
                        with path.open("a", encoding="utf-8") as fh:
                            fh.write(json.dumps(old, ensure_ascii=False) + "\n")
                        self._index_archive_text(str(old.get("text", "")))
                except OSError:
                    pass
        self.turns.append(row)

    def heard(self, text: str, context: dict | None = None) -> None:
        self.last_heard = str(text or "").strip()
        if len(self.last_heard) > MAX_HEARD_TEXT_CHARS:
            self.last_heard = self.last_heard[:MAX_HEARD_TEXT_CHARS]
        if self.last_heard:
            row = {"role": "heard", "text": self.last_heard}
            row.update(context or {})
            self._append(row)

    def spoke(self, text: str, context: dict | None = None) -> None:
        candidate = str(text or "").strip()
        if is_repetitive_text(candidate):
            return
        # Maintenance 2026-12-21: output-gate short-fragment stacks and
        # low-diversity cross-turn loops before they enter memory.
        try:
            from ..short_loop_research import should_hold_reply
            recent = [str(r.get("text", "")) for r in list(self.turns)[-10:]
                      if r.get("role") == "said"]
            if should_hold_reply(candidate, recent_texts=recent).get("hold"):
                return
        except Exception:
            pass
        self.last_output = candidate
        if len(self.last_output) > MAX_SPOKEN_TEXT_CHARS:
            self.last_output = self.last_output[:MAX_SPOKEN_TEXT_CHARS]
        if self.last_output:
            row = {"role": "said", "text": self.last_output}
            row.update(context or {})
            if str(row.get("provenance", "")).endswith(":memory"):
                self.self_output_history.append(self.last_output)
                return
            self._append(row)

    def previous_heard(self) -> str:
        rows = [str(r.get("text", "")) for r in self.turns
                if r.get("role") == "heard"]
        return rows[-2] if len(rows) >= 2 else ""

    def recall_prior(self, current: str) -> str:
        """Return an earlier heard turn sharing a token, latest wins."""
        want = set(tokens(current))
        if not want:
            return ""
        heard = [str(r.get("text", "")) for r in self.turns
                 if r.get("role") == "heard"]
        # Exclude the current heard turn itself.
        prior = heard[:-1] if heard else []
        best, score = "", 0
        for text in reversed(prior):
            overlap = len(want & set(tokens(text)))
            if overlap > score:
                best, score = text, overlap
        return best

    def recall_archived(self, current: str, max_lines: int = 200) -> str:
        """Best token-overlap turn from the eviction archive, latest wins."""
        if not self.archive_path:
            return ""
        want = set(tokens(current))
        if not want:
            return ""
        def _allowed(text: str) -> bool:
            t = str(text or "").strip()
            if not t:
                return False
            try:
                from ..short_loop_research import is_short_fragment_loop
                from ..goal_guard_research import goal_text_reasons
                return (not is_short_fragment_loop(t)
                        and not goal_text_reasons(t).get("degenerate"))
            except Exception:
                return True
        if self.archive_index:
            candidates = []
            for token in want:
                candidates.extend(self.archive_index.get(token, []))
            best, score = "", 0
            for text in reversed(candidates):
                if not _allowed(text):
                    continue
                overlap = len(want & set(tokens(text)))
                if overlap > score:
                    best, score = text, overlap
            if best:
                return best
            # A loaded index is authoritative; never fall back to scanning the
            # (multi-GB) archive tail when no allowed entry matched.
            return ""
        # Maintenance 2026-12-21: never scan the multi-GB archive file as a
        # fallback; without a bounded loaded index archive recall is skipped.
        return ""

    def associate(self, current: str) -> str:
        """Learn heard->said pairs and return a response seen after a
        heard turn that shares a content token with `current`."""
        want = set(tokens(current)) - STOP_TOKENS
        if not want:
            return ""
        rows = list(self.turns)
        best, score = "", 0
        for i, row in enumerate(rows):
            if row.get("role") != "heard":
                continue
            overlap = want & (set(tokens(row.get("text", ""))) - STOP_TOKENS)
            if not overlap:
                continue
            for nxt in rows[i + 1:i + 4]:
                if nxt.get("role") == "said":
                    text = str(nxt.get("text", ""))
                    if (text and text != current
                            and not current.startswith(text)):
                        if len(overlap) > score:
                            best, score = text, len(overlap)
                    break
        return best

    def associate_archived(self, current: str, max_lines: int = 400) -> str:
        """Same as associate(), but over evicted heard->said pairs."""
        # Maintenance 2026-12-21 (py-spy finding): this function used to
        # Path.read_text() the entire 5.3GB archive on every spontaneous
        # candidate, pushing P2 private memory to ~16GB in an 8s sawtooth.
        # Now read only a bounded tail (256KB) and skip degenerate rows.
        if not self.archive_path:
            return ""
        want = set(tokens(current)) - STOP_TOKENS
        path = Path(self.archive_path)
        if not path.exists() or not want:
            return ""
        try:
            size = path.stat().st_size
            max_bytes = 262144
            with path.open("rb") as fh:
                if size > max_bytes:
                    fh.seek(size - max_bytes)
                raw = fh.read(max_bytes)
            lines = raw.decode("utf-8", errors="replace").splitlines()
            if size > max_bytes and lines:
                lines = lines[1:]  # discard partial first line
        except OSError:
            return ""
        try:
            from ..short_loop_research import is_short_fragment_loop
            from ..goal_guard_research import goal_text_reasons
        except Exception:
            is_short_fragment_loop = lambda t: False  # noqa: E731
            goal_text_reasons = lambda t: {"degenerate": False}  # noqa: E731
        rows = []
        for line in lines[-max_lines:]:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            t = str(row.get("text", "")).strip()
            if (not t or is_short_fragment_loop(t)
                    or goal_text_reasons(t).get("degenerate")):
                continue
            rows.append(row)
        best, score = "", 0
        for i, row in enumerate(rows):
            if row.get("role") != "heard":
                continue
            overlap = want & (set(tokens(row.get("text", ""))) - STOP_TOKENS)
            if not overlap:
                continue
            for nxt in rows[i + 1:i + 4]:
                if nxt.get("role") == "said":
                    text = str(nxt.get("text", ""))
                    if (text and text != current
                            and not current.startswith(text)):
                        if len(overlap) > score:
                            best, score = text, len(overlap)
                    break
        return best

    def seed_heard(self, texts) -> int:
        rows = [str(t).strip() for t in texts if str(t).strip()]
        for text in rows:
            self.heard(text)
        return len(rows)

    def accept_candidate(self, candidate: str | None,
                         language: LanguageLearner) -> bool:
        if not candidate or len(tokens(candidate)) < 2:
            return False
        if candidate == self.last_heard or candidate == self.last_output:
            return False
        current = set(tokens(self.last_heard)) & set(language.unigram)
        return not current or bool(set(tokens(candidate)) & current)

    def _acceptable(self, candidate: str | None, current: str,
                    language: LanguageLearner) -> bool:
        if not candidate or len(tokens(candidate)) < 2:
            return False
        if candidate == self.last_heard or candidate == self.last_output:
            return False
        supported = set(tokens(current)) & set(language.unigram)
        if supported and not (set(tokens(candidate)) & supported):
            return False
        content = supported - STOP_TOKENS
        if content and not (set(tokens(candidate)) & content):
            return False
        return True

    def build_hot_pool(self, language: LanguageLearner, rng,
                       max_tokens: int = 4) -> dict:
        """CONSOLIDATE retrieve_hot: hot-memory proposals only."""
        current = self.last_heard
        previous = self.previous_heard()
        prior = self.recall_prior(current)
        current_allowed = tokens(current)
        prior_allowed = tokens(prior)
        prev_allowed = tokens(previous)
        output_allowed = tokens(self.last_output)
        supported = set(current_allowed) & set(language.unigram)
        pool = []

        def add(source, text):
            text = clean_candidate(text)
            if text:
                pool.append({"source": source, "text": text})

        for row in self.anchors:
            add("anchor", row.get("text", ""))
        for row in self.consolidated:
            add("trace", row.get("text", ""))
        add("associate", self.associate(current))
        cleaned = clean_candidate(prior)
        overlap = (set(tokens(cleaned)) & set(tokens(current))) - STOP_TOKENS
        if cleaned and overlap and not current.startswith(cleaned):
            pool.append({"source": "prior_phrase", "text": cleaned})
        add("leading", sample_leading(language, rng, current, 2))
        if supported:
            add("prefix", "".join(tokens(current)[:2]))
        for label, allowed in (
                ("current", current_allowed),
                ("prior", prior_allowed),
                ("blend", prev_allowed + current_allowed),
                ("previous", prev_allowed),
                ("output", output_allowed)):
            if not allowed:
                continue
            for _ in range(3):
                add(label, language.sample_tokens(allowed, rng, max_tokens))
        for _ in range(3):
            add("language_sample", language.sample(rng, max_tokens))
        return {"current": current, "pool": pool}

    def merge_archive_pool(self, data: dict, language: LanguageLearner,
                           rng, max_tokens: int = 4) -> dict:
        """CONSOLIDATE retrieve_archive: add archive proposals."""
        current = str(data.get("current", ""))
        pool = list(data.get("pool") or [])
        archive_text = self.recall_archived(current)
        add = lambda source, text: pool.append(
            {"source": source, "text": clean_candidate(text)}
        ) if clean_candidate(text) else None
        add("associate_archive", self.associate_archived(current))
        cleaned = clean_candidate(archive_text)
        overlap = (set(tokens(cleaned)) & set(tokens(current))) - STOP_TOKENS
        if cleaned and overlap and not current.startswith(cleaned):
            pool.append({"source": "archive_phrase", "text": cleaned})
        archive_allowed = tokens(archive_text)
        if archive_allowed:
            for _ in range(3):
                add("archive",
                    language.sample_tokens(archive_allowed, rng, max_tokens))
        return {"current": current, "pool": pool}

    def build_candidate_pool(self, language: LanguageLearner, rng,
                             max_tokens: int = 4) -> dict:
        hot = self.build_hot_pool(language, rng, max_tokens)
        return self.merge_archive_pool(hot, language, rng, max_tokens)

    def select_candidate_pool(self, data: dict,
                              language: LanguageLearner,
                              avoid_question: bool = False) -> str | None:
        """ASSOCIATE/GENERATE match: choose the first acceptable proposal."""
        self.last_source = "none"
        current = str(data.get("current", ""))
        priority = {
            "anchor": -2,
            "trace": -1,
            "associate": 0,
            "associate_archive": 1,
            "prior_phrase": 2,
            "archive_phrase": 3,
            "leading": 4,
            "prefix": 5,
            "current": 6,
            "prior": 7,
            "blend": 8,
            "previous": 9,
            "archive": 10,
            "output": 11,
            "language_sample": 12,
        }
        rows = sorted(
            (r for r in (data.get("pool") or []) if isinstance(r, dict)),
            key=lambda r: priority.get(str(r.get("source", "")), 99))
        for row in rows:
            source = str(row.get("source", ""))
            text = clean_candidate(str(row.get("text", "")))
            if not text:
                continue
            if avoid_question and any(
                    q in text for q in ("吗", "?", "？", "什么", "怎么", "哪")):
                continue
            if avoid_question and current:
                ct = set(tokens(text))
                cur = set(tokens(current))
                if (text in current or current in text
                        or (ct & cur and
                            len(ct & cur) / max(1, len(ct)) >= 0.5)):
                    continue
            if not self._acceptable(text, current, language):
                continue
            if source in ("prior_phrase", "archive_phrase"):
                overlap = (set(tokens(text)) & set(tokens(current))) - STOP_TOKENS
                if not overlap or current.startswith(text):
                    continue
            self.last_source = source
            return text
        return None

    def sample_candidate(self, language: LanguageLearner, rng,
                         max_tokens: int = 4) -> str | None:
        data = self.build_candidate_pool(language, rng, max_tokens)
        return self.select_candidate_pool(data, language)

    def to_dict(self) -> dict:
        return {"turns": list(self.turns), "last_heard": self.last_heard,
                "last_output": self.last_output,
                "last_source": self.last_source,
                "continuity": self.continuity,
                "evicted": int(self.evicted),
                "evicted_rows": list(self.evicted_rows),
                "anchors": list(self.anchors),
                "consolidated": list(self.consolidated),
                "self_output_history": list(self.self_output_history),
                "memory_outcomes": dict(self.memory_outcomes),
                "active_goal": dict(self.active_goal),
                "goal_history": list(self.goal_history),
                "goal_total": int(self.goal_total),
                "memory_reinforcements": int(self.memory_reinforcements),
                "goal_streak": dict(self.goal_streak),
                "project": dict(self.project),
                "project_history": list(self.project_history),
                "project_cooldown": int(self.project_cooldown),
                "project_gate": dict(self.project_gate),
                "goal_selection_diag": dict(self.goal_selection_diag),
                "preset_themes": list(self.preset_themes),
                "action_prior": dict(self.action_prior),
                "semantic_memory": dict(self.semantic_memory)}

    @classmethod
    def from_dict(cls, data: dict) -> "DialogueMemory":
        obj = cls()
        safe_turns = []
        for row in (data.get("turns") or [])[-obj.capacity:]:
            r = dict(row) if isinstance(row, dict) else row
            if isinstance(r, dict) and isinstance(r.get("text"), str) and len(r["text"]) > MAX_STORED_TURN_TEXT_CHARS:
                r["text"] = r["text"][:MAX_STORED_TURN_TEXT_CHARS]
            safe_turns.append(r)
        obj.turns = deque(safe_turns,
                          maxlen=obj.capacity)
        obj.last_heard = str(data.get("last_heard", ""))
        obj.last_output = str(data.get("last_output", ""))[:MAX_SPOKEN_TEXT_CHARS]
        obj.last_source = str(data.get("last_source", ""))
        obj.continuity = str(data.get("continuity", ""))
        obj.evicted = int(data.get("evicted", 0))
        obj.evicted_rows = deque(
            (data.get("evicted_rows") or [])[-64:], maxlen=64)
        obj.anchors = deque(
            (data.get("anchors") or [])[-64:], maxlen=64)
        obj.consolidated = deque(
            (data.get("consolidated") or [])[-64:], maxlen=64)
        obj.self_output_history = deque(
            (data.get("self_output_history") or [])[-64:], maxlen=64)
        obj.memory_outcomes = dict(data.get("memory_outcomes") or {})
        obj.active_goal = dict(data.get("active_goal") or {})
        if obj.active_goal:
            _text = obj.goal_phrase(str(obj.active_goal.get("text", "")))
            if _text:
                obj.active_goal["text"] = _text
                obj.active_goal["horizon"] = min(
                    10, int(obj.active_goal.get("horizon", 5) or 5))
            else:
                obj.active_goal = {}
        obj.goal_history = deque(
            (data.get("goal_history") or [])[-32:], maxlen=32)
        obj.goal_total = int(data.get("goal_total") or len(obj.goal_history))
        obj.memory_reinforcements = int(
            data.get("memory_reinforcements") or 0)
        obj.goal_streak = dict(data.get("goal_streak") or {})
        obj.project = dict(data.get("project") or {})
        obj.project_history = deque(
            (data.get("project_history") or [])[-16:], maxlen=16)
        obj.project_cooldown = int(data.get("project_cooldown") or 0)
        obj.preset_themes = list(data.get("preset_themes") or [])
        obj.project_gate = dict(data.get("project_gate") or {})
        obj.goal_selection_diag = dict(
            data.get("goal_selection_diag") or {})
        if (obj.active_goal and not obj.active_goal.get("source")):
            obj.active_goal = {}
        if (obj.project and not obj.project.get("source")):
            obj.project = {}
        if (obj.project
                and str(obj.project.get("text", "")) in obj.preset_themes):
            obj.project = {}
        if (obj.active_goal
                and str(obj.active_goal.get("text", "")) in obj.preset_themes):
            obj.active_goal = {}
        if (obj.active_goal and obj.project
                and not obj._related_text(
                    str(obj.project.get("text", "")),
                    str(obj.active_goal.get("text", "")))):
            obj.active_goal = {}
        if (obj.active_goal and obj.project_history
                and obj._related_text(
                    str(obj.project_history[-1].get("text", "")),
                    str(obj.active_goal.get("text", "")))):
            obj.active_goal = {}
        obj.action_prior = dict(data.get("action_prior") or {})
        obj.semantic_memory = dict(data.get("semantic_memory") or {})
        return obj

    def copy(self) -> "DialogueMemory":
        return copy.deepcopy(self)

    def save(self, path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(
            json.dumps(self.to_dict(), ensure_ascii=False), encoding="utf-8")

    def rebuild_archive_index(self) -> None:
        if not self.archive_path:
            return
        path = Path(self.archive_path)
        if not path.exists():
            return
        # Maintenance 2026-12-21: refuse a full read/rebuild of a huge archive
        # (5.3GB archive -> GB-scale strings/memory). Keep a small non-empty
        # marker so DialogueMemory.load does not retry reindexing every boot.
        try:
            if path.stat().st_size > 64 * 1024 * 1024:
                self.archive_index = {"__archive_index_too_large_rebuild_skipped__": []}
                if self.archive_index_path:
                    try:
                        Path(self.archive_index_path).write_text(
                            json.dumps(self.archive_index, ensure_ascii=False),
                            encoding="utf-8")
                    except OSError:
                        pass
                return
        except OSError:
            return
        index = {}
        try:
            for line in path.read_text(
                    encoding="utf-8", errors="replace").splitlines():
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                text = str(row.get("text", ""))
                stored = text[:512]
                for token in set(tokens(text)):
                    rows = index.setdefault(token, [])
                    if stored not in rows:
                        rows.append(stored)
                        if len(rows) > 8:
                            del rows[:-8]
        except OSError:
            return
        self.archive_index = index
        if self.archive_index_path:
            try:
                Path(self.archive_index_path).write_text(
                    json.dumps(index, ensure_ascii=False), encoding="utf-8")
            except OSError:
                pass

    @classmethod
    def load(cls, path, archive_path: str = "",
             archive_index_path: str = "") -> "DialogueMemory":
        p = Path(path)
        if not p.exists():
            obj = cls(archive_path=archive_path,
                      archive_index_path=archive_index_path)
        else:
            obj = cls.from_dict(json.loads(p.read_text(encoding="utf-8")))
            obj.archive_path = str(archive_path or "")
            obj.archive_index_path = str(archive_index_path or "")
        if archive_index_path:
            try:
                obj.archive_index = json.loads(
                    Path(archive_index_path).read_text(encoding="utf-8"))
            except (OSError, ValueError):
                obj.archive_index = {}
        if not obj.archive_index:
            obj.rebuild_archive_index()
        return obj


@dataclass
class OutputGate:
    min_interval_s: float = 2.0
    last_emit: float = -1e9
    pending: str | None = None

    def offer(self, candidate: str | None, now: float,
              priority: bool = False) -> str | None:
        if not candidate:
            return None
        if priority:
            self.last_emit = float(now)
            self.pending = None
            return str(candidate)
        if float(now) - self.last_emit < self.min_interval_s:
            self.pending = str(candidate)
            return None
        self.last_emit = float(now)
        self.pending = None
        return str(candidate)

    def tick(self, now: float) -> str | None:
        if self.pending is None:
            return None
        if float(now) - self.last_emit < self.min_interval_s:
            return None
        out = self.pending
        self.pending = None
        self.last_emit = float(now)
        return out

    def silence(self) -> None:
        self.pending = None

    def cancel_pending(self) -> None:
        self.pending = None

    def to_dict(self) -> dict:
        return {"min_interval_s": self.min_interval_s,
                "last_emit": self.last_emit, "pending": self.pending}
