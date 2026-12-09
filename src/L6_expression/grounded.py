"""Minimal grounded proto-language for shiro_alice (2026-12-08).

Not an LLM and not a prompt-response system. Words are mapped to internal
semantic tags through a small caregiver-provided seed lexicon; hearing updates
associations and leaves a pending, optional expression. Expression is chosen
later by the stream cycle, never by the input callback itself.
"""
from __future__ import annotations

import json
import pathlib
import re
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "data" / "output"
STATE = ROOT / "data" / "state" / "grounded_language.json"

# Caregiver curriculum: a few everyday words, not a chat model.
# Each word maps to internal tags; tags are not responses.
SEED = {
    "在吗": ["presence", "question"],
    "在不在": ["presence", "question"],
    "妈妈": ["caregiver"],
    "我回来了": ["caregiver", "return"],
    "回来了": ["return"],
    "听见": ["hearing"],
    "听到": ["hearing"],
    "名字": ["identity", "question"],
    "你是谁": ["identity", "question"],
    "你好": ["greeting"],
    "再见": ["farewell"],
    "谢谢": ["thanks"],
    "对不起": ["apology"],
    "晚安": ["night"],
    "早安": ["morning"],
    "抱抱": ["caregiver"],
    "困": ["fatigue"],
    "累": ["fatigue"],
    "饿": ["hunger"],
    "吃": ["food"],
    "零食": ["food"],
    "喜欢": ["liking"],
    "不喜欢": ["disliking"],
    "好": ["assent"],
    "不好": ["dissent"],
    "不对": ["dissent"],
    "对": ["assent"],
    "吗": ["question"],
    "？": ["question"],
    "?": ["question"],
}

TAG_WORDS = {
    "presence": ["我在"],
    "greeting": ["你好"],
    "farewell": ["再见"],
    "caregiver": ["妈妈"],
    "return": ["听见了"],
    # No proper name yet: identity questions stay silent.
    "thanks": ["不客气"],
    "apology": ["没关系"],
    "night": ["晚安"],
    "morning": ["早"],
    "fatigue": ["困"],
    "hunger": ["饿"],
    "food": ["吃"],
    "liking": ["喜欢"],
    "disliking": ["不喜欢"],
    "assent": ["好"],
    "dissent": ["不对"],
    "hearing": ["听见了"],
}


class GroundedLanguage:
    def __init__(self, out_dir: pathlib.Path | None = None,
                 state_path: pathlib.Path | None = None):
        self.out_dir = pathlib.Path(out_dir) if out_dir else OUT
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.state_path = pathlib.Path(state_path) if state_path else STATE
        self.assoc: dict[str, dict[str, int]] = {}
        self.pending: dict | None = None
        self.heard = 0
        self.spoken = 0
        self.learned = 0
        for word, tags in SEED.items():
            self.assoc[word] = {t: 1 for t in tags}
        self._load()

    def _load(self) -> None:
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
            assoc = data.get("assoc") or {}
            if assoc:
                self.assoc = {str(k): {str(t): int(c) for t, c in v.items()}
                              for k, v in assoc.items()}
            self.heard = int(data.get("heard", 0))
            self.spoken = int(data.get("spoken", 0))
            self.learned = int(data.get("learned", 0))
            # Seed vocabulary is the caregiver curriculum: persisted
            # associations may add tags, but must not erase a newly added
            # seed meaning.
            for word, tags in SEED.items():
                self.assoc.setdefault(word, {})
                for tag in tags:
                    self.assoc[word][tag] = max(self.assoc[word].get(tag, 0), 1)
        except (OSError, ValueError, TypeError):
            pass

    def _save(self) -> None:
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            self.state_path.write_text(json.dumps({
                "assoc": self.assoc,
                "heard": self.heard,
                "spoken": self.spoken,
                "learned": self.learned,
            }, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    @staticmethod
    def _tokens(text: str) -> list[str]:
        text = (text or "").strip()
        words = sorted([w for w in SEED if w], key=len, reverse=True)
        out = []
        i = 0
        while i < len(text):
            ch = text[i]
            if ch.isspace():
                i += 1
                continue
            hit = None
            for w in words:
                if text.startswith(w, i):
                    hit = w
                    break
            if hit is not None:
                out.append(hit)
                i += len(hit)
            elif ch in "?？!！":
                out.append(ch)
                i += 1
            else:
                out.append(ch)
                i += 1
        return out

    def hear(self, text: str) -> dict:
        """Update word-tag associations; leave an optional pending expression."""
        text = (text or "").strip()
        tags: dict[str, int] = {}
        for tok in self._tokens(text):
            row = self.assoc.get(tok)
            if not row:
                continue
            for tag, count in row.items():
                tags[tag] = tags.get(tag, 0) + int(count)
        self.heard += 1
        self.pending = None
        if tags:
            # Caregiver-guided fast mapping: an unknown token that co-occurs
            # with known meaning gets a provisional association. The next
            # hearing can use it; no reward or forced response.
            for tok in self._tokens(text):
                if tok in "?？!！":
                    continue
                if tok not in self.assoc:
                    self.assoc[tok] = {t: 1 for t in tags}
                    self.learned += 1
            # Learn token/tag co-occurrence within this utterance.
            for tok in self._tokens(text):
                if tok not in self.assoc:
                    continue
                for tag in tags:
                    self.assoc[tok][tag] = self.assoc[tok].get(tag, 0) + 1
            self.pending = {"text": text, "tags": tags}
        self._save()
        return tags

    def express(self, force: bool = False) -> str | None:
        """Consume pending meaning and emit at most one short grounded phrase."""
        if self.pending is None:
            return None
        tags = self.pending["tags"]
        # Caregiver-directed presence/identity questions are the first
        # reliable exchanges; everything else waits for internal state.
        for tag in ("presence", "greeting", "farewell", "return",
                    "caregiver", "thanks", "apology", "night", "morning",
                    "fatigue", "hunger", "liking", "disliking", "assent",
                    "dissent", "hearing"):
            if tag in tags:
                words = TAG_WORDS.get(tag)
                if words:
                    phrase = words[0]
                    self.pending = None
                    self.spoken += 1
                    self._append(text=phrase, tags=tags)
                    self._save()
                    return phrase
        if force:
            self.pending = None
            return None
        return None

    def _append(self, text: str, tags: dict) -> None:
        day = datetime.now(timezone.utc).strftime("%Y%m%d")
        path = self.out_dir / f"utterances-{day}.jsonl"
        row = {
            "t": datetime.now(timezone.utc).isoformat(),
            "text": text,
            "tags": tags,
            "ok": True,
            "note": "grounded-proto",
        }
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
