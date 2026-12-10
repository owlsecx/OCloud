from __future__ import annotations

import os
import re
from pathlib import Path

from .safe_zip import timeline_add

class WhatsAppParser:
    """Parse WhatsApp exported .txt chat logs (Android/iOS formats)."""

    # 12/31/25, 10:15 PM - Alice: Hello
    # [31/12/2025, 22:15:01] Alice: Hello
    PATTERNS = [
        re.compile(
            r"^(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?(?:\s*[APMapm]{2})?)\s*-\s*([^:]+):\s*(.*)$"
        ),
        re.compile(
            r"^\[(\d{1,2}/\d{1,2}/\d{2,4}),\s*(\d{1,2}:\d{2}(?::\d{2})?)\]\s*([^:]+):\s*(.*)$"
        ),
    ]

    def parse_file(self, path: str, limit: int = 5000) -> dict:
        result = {
            "path": path, "type": "WhatsApp Chat",
            "messages": [], "participants": set(),
            "media_omitted": 0, "summary": {},
        }
        if not os.path.isfile(path):
            result["error"] = "File not found"
            return result
        try:
            text = Path(path).read_text(encoding="utf-8", errors="ignore")
        except OSError as e:
            result["error"] = str(e)
            return result
        current = None
        for line in text.splitlines():
            matched = None
            for pat in self.PATTERNS:
                m = pat.match(line)
                if m:
                    matched = m
                    break
            if matched:
                date, time_, sender, body = matched.groups()
                sender = sender.strip()
                result["participants"].add(sender)
                if "<Media omitted>" in body or body.strip() in ("<attached>",):
                    result["media_omitted"] += 1
                msg = {
                    "date": date, "time": time_, "sender": sender,
                    "body": body[:200],
                }
                result["messages"].append(msg)
                timeline_add(f"{date} {time_}", "WhatsApp",
                             f"{sender}: {body[:60]}")
                if len(result["messages"]) >= limit:
                    break
                current = msg
            elif current is not None and line.strip():
                # continuation line
                current["body"] = (current["body"] + " " + line.strip())[:200]
        result["participants"] = sorted(result["participants"])
        result["summary"] = {
            "messages": len(result["messages"]),
            "participants": len(result["participants"]),
            "media_omitted": result["media_omitted"],
        }
        return result
