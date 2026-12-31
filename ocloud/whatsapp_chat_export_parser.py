from __future__ import annotations

import datetime
import re
from pathlib import Path
from typing import List, Optional

from .safe_zip import timeline_add

_DATE = r"(\d{1,4}[/.\-]\d{1,2}[/.\-]\d{1,4})"
_TIME = r"(\d{1,2}[:.]\d{2}(?:[:.]\d{2})?)(?:\s*([AaPp])\.?\s?[Mm]\.?)?"

# invisible direction marks the phones write, and their narrow spaces
_MARKS = dict.fromkeys(map(ord, "\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\ufeff"))
_MARKS.update({0x202f: " ", 0xa0: " "})

_MEDIA = re.compile(r"<Media omitted>|<attached: |\(file attached\)|^(?:image|video|audio|GIF|sticker|document|Contact card) omitted$|^<attached>$", re.I)

class WhatsAppParser:
    """Parse WhatsApp exported .txt chat logs (Android/iOS formats)."""

    # 12/31/25, 10:15 PM - Alice: Hello
    # [31/12/2025, 22:15:01] Alice: Hello
    PATTERNS = [
        re.compile(rf"^{_DATE},?\s+{_TIME}\s+-\s+(.*)$"),
        re.compile(rf"^\[{_DATE},?\s+{_TIME}\]\s*(.*)$"),
    ]

    def parse_file(self, path: str) -> dict:
        result = {
            "path": path, "type": "WhatsApp Chat",
            "messages": [], "participants": [],
            "media_omitted": 0, "system_messages": 0, "date_order": "", "not_covered": [], "summary": {},
        }
        try:
            raw = Path(path).read_bytes()
        except OSError as e:
            result["error"] = e.strerror or str(e)
            return result
        text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "replace")

        rows: List[list] = []                   # date, time, a/p, what follows
        for line in text.split("\n"):
            line = line.rstrip("\r").translate(_MARKS)
            m = next((m for m in (p.match(line) for p in self.PATTERNS) if m), None)
            if m:
                rows.append(list(m.groups()))
            elif rows:                          # a message of several lines
                rows[-1][3] += "\n" + line
        if not rows:
            result["error"] = "Not a WhatsApp chat export: no line of a chat found"
            return result

        order = self._order([r[0] for r in rows])
        result["date_order"] = order
        if order.startswith("not certain"):
            result["not_covered"].append("Day and month cannot be told apart in this chat; day first is assumed")
        for date, clock, half, rest in rows:
            rest = rest.rstrip("\n")
            time = self._time(date, clock, half, order)
            sender, colon, body = rest.partition(": ")
            if not colon and rest.endswith(":") and "\n" not in rest:
                sender, colon = rest[:-1], ":"
            if not colon or "\n" in sender or len(sender) > 80:
                result["system_messages"] += 1  # "Alice added Bob": nobody wrote it
                timeline_add(time, "WhatsApp", rest)
                continue
            sender = sender.strip()
            if _MEDIA.search(body):
                result["media_omitted"] += 1
            result["messages"].append({"date": date, "time": clock + (f" {half.upper()}M" if half else ""), "when": time, "sender": sender, "body": body})
            timeline_add(time, "WhatsApp", f"{sender}: {body}")
        result["participants"] = sorted({m["sender"] for m in result["messages"]})
        result["summary"] = {
            "messages": len(result["messages"]),
            "participants": len(result["participants"]),
            "media_omitted": result["media_omitted"],
            "system_messages": result["system_messages"],
        }
        return result

    @staticmethod
    def _order(dates: List[str]) -> str:
        """Whether day or month comes first: the phone's language decides, and
        only a number above 12 tells."""
        parts = [[int(x) for x in re.split(r"[/.\-]", d)] for d in dates]
        if any(p[0] > 31 for p in parts):
            return "year first"
        if any(p[0] > 12 for p in parts):
            return "day first"
        if any(p[1] > 12 for p in parts):
            return "month first"
        return "day first" if "." in dates[0] else "not certain, day first assumed"

    @staticmethod
    def _time(date: str, clock: str, half: Optional[str], order: str) -> str:
        a, b, c = (int(x) for x in re.split(r"[/.\-]", date))
        year, month, day = (a, b, c) if order == "year first" else (c, a, b) if order == "month first" else (c, b, a)
        h, mi, *s = (int(x) for x in re.split(r"[:.]", clock))
        if half:
            h = h % 12 + (12 if half in "Pp" else 0)
        try:
            return datetime.datetime(year + 2000 if year < 100 else year, month, day, h, mi, s[0] if s else 0).strftime("%Y-%m-%dT%H:%M:%S")
        except ValueError:
            return ""
