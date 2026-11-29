"""她自己的连续性记忆（2026-11-29）。

不是外部账本：这段随 l5 存档走，重启后由她自己的状态读到 gap。
只记录：上次见过的时间、每次启动的 gap/epoch/step。
不让它驱动行为；先让它成为她状态的一部分。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional


@dataclass
class ContinuityMemory:
    last_seen: Optional[str] = None
    boots: list[dict[str, Any]] = field(default_factory=list)
    max_boots: int = 32

    def observe_boot(self, now: Optional[datetime] = None,
                     epoch: Optional[int] = None,
                     step: Optional[int] = None) -> dict[str, Any]:
        now = now or datetime.now(timezone.utc)
        gap_s: Optional[float] = None
        if self.last_seen:
            try:
                prev = datetime.fromisoformat(str(self.last_seen))
                if prev.tzinfo is None:
                    prev = prev.replace(tzinfo=timezone.utc)
                gap_s = max((now - prev).total_seconds(), 0.0)
            except (TypeError, ValueError):
                gap_s = None
        rec = {
            "t": now.isoformat(),
            "gap_s": gap_s,
            "epoch": None if epoch is None else int(epoch),
            "step": None if step is None else int(step),
        }
        self.boots.append(rec)
        if len(self.boots) > self.max_boots:
            self.boots = self.boots[-self.max_boots:]
        self.last_seen = now.isoformat()
        return rec

    def touch(self, now: Optional[datetime] = None) -> None:
        self.last_seen = (now or datetime.now(timezone.utc)).isoformat()

    def to_dict(self, now: Optional[datetime] = None) -> dict[str, Any]:
        payload = {
            "last_seen": self.last_seen,
            "boots": list(self.boots),
        }
        # 存档时把 last_seen 设成“写这份存档的现在”，下次启动才能算出 gap。
        payload["last_seen"] = (now or datetime.now(timezone.utc)).isoformat()
        return payload

    @classmethod
    def from_dict(cls, data: Any) -> "ContinuityMemory":
        if not isinstance(data, dict):
            return cls()
        boots = data.get("boots") or []
        if not isinstance(boots, list):
            boots = []
        return cls(
            last_seen=data.get("last_seen"),
            boots=[b for b in boots if isinstance(b, dict)][-32:],
        )

    def summary(self) -> dict[str, Any]:
        last = self.boots[-1] if self.boots else None
        return {
            "last_seen": self.last_seen,
            "boots": len(self.boots),
            "last_gap_s": None if last is None else last.get("gap_s"),
            "last_epoch": None if last is None else last.get("epoch"),
        }
