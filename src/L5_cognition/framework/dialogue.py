"""Minimal dialogue loops: conversational memory and output gating."""
from __future__ import annotations

import copy
import json
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

from src.L6_expression.learned import LanguageLearner, tokens

PROBE_MARKER = "#probe#"
STOP_TOKENS = set("吗了呀的在我你他她它们是不也就都还又很太这个嘛呢吧啊好")


def clean_candidate(text: str | None, max_repeat: int = 2,
                    min_tokens: int = 0) -> str | None:
    if not text:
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
    evicted: int = 0
    evicted_rows: deque = field(default_factory=lambda: deque(maxlen=64))
    archive_path: str = ""
    respect_suite_lock: bool = False

    def _append(self, row: dict) -> None:
        if len(self.turns) >= self.capacity:
            old = self.turns.popleft()
            self.evicted += 1
            self.evicted_rows.append(dict(old))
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
                except OSError:
                    pass
        self.turns.append(row)

    def heard(self, text: str) -> None:
        self.last_heard = str(text or "").strip()
        if self.last_heard:
            self._append({"role": "heard", "text": self.last_heard})

    def spoke(self, text: str) -> None:
        self.last_output = str(text or "").strip()
        if self.last_output:
            self._append({"role": "said", "text": self.last_output})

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
        path = Path(self.archive_path)
        if not path.exists() or not want:
            return ""
        try:
            lines = path.read_text(encoding="utf-8",
                                   errors="replace").splitlines()[-max_lines:]
        except OSError:
            return ""
        best, score = "", 0
        for line in reversed(lines):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            text = str(row.get("text", ""))
            overlap = len(want & set(tokens(text)))
            if overlap > score:
                best, score = text, overlap
        return best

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
        if not self.archive_path:
            return ""
        want = set(tokens(current)) - STOP_TOKENS
        path = Path(self.archive_path)
        if not path.exists() or not want:
            return ""
        try:
            rows = []
            for line in path.read_text(
                    encoding="utf-8", errors="replace").splitlines()[-max_lines:]:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    continue
        except OSError:
            return ""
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

    def sample_candidate(self, language: LanguageLearner, rng,
                         max_tokens: int = 4) -> str | None:
        # Blend previous and current heard. Prefer a phrase that is neither
        # the current input nor the immediately previous output.
        previous = self.previous_heard()
        prior = self.recall_prior(self.last_heard)
        current_allowed = tokens(self.last_heard)
        prior_allowed = tokens(prior)
        prev_allowed = tokens(previous)
        output_allowed = tokens(self.last_output)
        archive_allowed = tokens(self.recall_archived(self.last_heard))
        self.last_source = "none"
        current_set = set(current_allowed)
        current_supported = current_set & set(language.unigram)

        def acceptable(candidate: str | None) -> bool:
            if not candidate or len(tokens(candidate)) < 2:
                return False
            if candidate == self.last_heard or candidate == self.last_output:
                return False
            if current_supported and not (set(tokens(candidate)) & current_supported):
                return False
            current_content = current_supported - STOP_TOKENS
            if current_content and not (set(tokens(candidate)) & current_content):
                return False
            return True

        # Associative memory: a response seen after a related heard turn.
        associated = clean_candidate(self.associate(self.last_heard))
        if acceptable(associated):
            self.last_source = "associate"
            return associated

        associated_arch = clean_candidate(
            self.associate_archived(self.last_heard))
        if acceptable(associated_arch):
            self.last_source = "associate_archive"
            return associated_arch

        # Prefer a complete earlier phrase over a bare prefix of the current
        # prompt. It must overlap on a content token, not just 吗/了.
        for label, phrase in (
                ("prior_phrase", self.recall_prior(self.last_heard)),
                ("archive_phrase", self.recall_archived(self.last_heard))):
            cleaned_phrase = clean_candidate(phrase)
            overlap = (set(tokens(cleaned_phrase))
                       & set(tokens(self.last_heard))) - STOP_TOKENS
            if (acceptable(cleaned_phrase)
                    and overlap
                    and not self.last_heard.startswith(cleaned_phrase)):
                self.last_source = label
                return cleaned_phrase

        for label, allowed in (
                ("leading", current_allowed),
                ("current", current_allowed),
                ("prior", prior_allowed),
                ("blend", prev_allowed + current_allowed),
                ("previous", prev_allowed),
                ("archive", archive_allowed),
                ("output", output_allowed)):
            if not allowed:
                continue
            if label == "leading":
                leading = clean_candidate(
                    sample_leading(language, rng, self.last_heard, 2),
                    min_tokens=2)
                if acceptable(leading):
                    self.last_source = label
                    return leading
                prefix = clean_candidate(
                    "".join(tokens(self.last_heard)[:2]), min_tokens=2)
                if current_supported and acceptable(prefix):
                    self.last_source = "prefix"
                    return prefix
                continue
            for _ in range(3):
                candidate = clean_candidate(
                    language.sample_tokens(allowed, rng, max_tokens))
                if acceptable(candidate):
                    self.last_source = label
                    return candidate
        for _ in range(3):
            candidate = clean_candidate(language.sample(rng, max_tokens))
            if acceptable(candidate):
                self.last_source = "language_sample"
                return candidate
        return None

    def to_dict(self) -> dict:
        return {"turns": list(self.turns), "last_heard": self.last_heard,
                "last_output": self.last_output,
                "last_source": self.last_source,
                "evicted": int(self.evicted),
                "evicted_rows": list(self.evicted_rows)}

    @classmethod
    def from_dict(cls, data: dict) -> "DialogueMemory":
        obj = cls()
        obj.turns = deque((data.get("turns") or [])[-obj.capacity:],
                          maxlen=obj.capacity)
        obj.last_heard = str(data.get("last_heard", ""))
        obj.last_output = str(data.get("last_output", ""))
        obj.last_source = str(data.get("last_source", ""))
        obj.evicted = int(data.get("evicted", 0))
        obj.evicted_rows = deque(
            (data.get("evicted_rows") or [])[-64:], maxlen=64)
        return obj

    def copy(self) -> "DialogueMemory":
        return copy.deepcopy(self)

    def save(self, path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(
            json.dumps(self.to_dict(), ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path, archive_path: str = "") -> "DialogueMemory":
        p = Path(path)
        if not p.exists():
            return cls(archive_path=archive_path)
        obj = cls.from_dict(json.loads(p.read_text(encoding="utf-8")))
        obj.archive_path = str(archive_path or "")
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
