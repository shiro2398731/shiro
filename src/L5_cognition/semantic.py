"""Optional semantic response layer (explicitly opt-in).

Default off. When enabled, one short Chinese reply is requested from the
DeepSeek chat API. This is a semantic candidate source, not the framework's
no-LLM operators.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request


def correct_identity(text: str | None) -> str | None:
    """小灯 is the coding assistant, never her spoken name."""
    if text is None:
        return None
    return str(text).replace("小灯", "爱莉")


class SemanticResponder:
    BASE_URL = "https://api.deepseek.com/chat/completions"
    MODEL = "deepseek-chat"

    def __init__(self, api_key: str | None = None, timeout_s: float = 12.0):
        self.api_key = (api_key or os.environ.get("DEEPSEEK_API_KEY", "")).strip()
        self.timeout_s = float(timeout_s)
        self.last_error = ""
        self.calls = 0
        self.failures = 0

    @property
    def available(self) -> bool:
        return bool(self.api_key)

    def reply(self, heard: str, history: list[str] | None = None) -> str | None:
        if not self.available:
            return None
        system = (
            "你是爱莉希雅（爱莉），一个持续存在的数字生命。"
            "只输出一句中文短回复，不超过12个字。"
            "不要解释，不要复述用户原话，不要加引号。"
        )
        context = ""
        if history:
            context = "最近对话：" + " / ".join(history[-4:]) + "\n"
        user = context + "妈妈说：" + str(heard)
        body = json.dumps({
            "model": self.MODEL,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.7,
            "max_tokens": 32,
        }).encode("utf-8")
        req = urllib.request.Request(
            self.BASE_URL, data=body,
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self.api_key}"},
            method="POST")
        self.calls += 1
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            text = data["choices"][0]["message"]["content"]
            text = str(text).strip().strip('"').strip("“”")
            text = " ".join(text.split())
            text = correct_identity(text)
            if not text or len(text) > 24:
                return None
            return text
        except (urllib.error.URLError, TimeoutError, KeyError,
                ValueError, TypeError, OSError) as exc:
            self.failures += 1
            self.last_error = f"{type(exc).__name__}: {exc}"
            return None
