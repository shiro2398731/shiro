"""Candidate-only index-persistence fix for S2-68 hotspot (NOT wired into live DialogueMemory/P2).

Research subclass:
- does NOT write the whole archive_index JSON on every eviction;
- marks dirty + flushes at most every `flush_every` evictions, explicit flush_index(), or save();
- truncates index row texts to `index_text_max_chars` (512 default) to prevent giant old
  repeated strings from bloating the index; archive keeps the original evicted row.
No LLM; requires review/authorization/backup before live use.
"""
from __future__ import annotations

import json
from pathlib import Path

from .framework.dialogue import DialogueMemory, tokens


class ThrottledArchiveIndexMemory(DialogueMemory):
    def __init__(self, *args, flush_every: int = 5, index_text_max_chars: int = 512, **kwargs):
        super().__init__(*args, **kwargs)
        self.flush_every = max(1, int(flush_every))
        self.index_text_max_chars = max(1, int(index_text_max_chars))
        self._index_dirty = False
        self._evictions_since_flush = 0
        self.index_write_count = 0

    def _index_archive_text(self, text: str) -> None:
        raw = str(text or "")
        stored = raw[: self.index_text_max_chars]
        for token in set(tokens(raw)):
            rows = self.archive_index.setdefault(token, [])
            if stored not in rows:
                rows.append(stored)
                if len(rows) > 8:
                    del rows[:-8]
        self._index_dirty = True
        self._evictions_since_flush += 1
        if self._evictions_since_flush >= self.flush_every:
            self.flush_index()

    def flush_index(self, force: bool = False) -> bool:
        """Write full index only if dirty and (force or enough evictions). Returns wrote?"""
        if not self.archive_index_path or not self._index_dirty:
            return False
        if not force and self._evictions_since_flush < self.flush_every:
            return False
        try:
            p = Path(self.archive_index_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(self.archive_index, ensure_ascii=False), encoding="utf-8")
            self.index_write_count += 1
            self._index_dirty = False
            self._evictions_since_flush = 0
            return True
        except OSError:
            return False

    def save(self, path) -> None:
        self.flush_index(force=True)
        super().save(path)
