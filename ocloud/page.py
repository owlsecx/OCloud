from __future__ import annotations

import datetime

from .htmlkit import html_page, html_search, html_table, html_tiles
from .identity import __author__, __version__, __website__

_TITLES = {"location_points": "Places", "search_history": "Searches", "youtube_watched": "YouTube", "chrome_history": "Chrome",
           "drive_files": "Drive files", "call_log": "Calls", "safari_urls": "Safari", "images": "Pictures", "devices": "Device identifiers",
           "not_covered": "Not covered by this result", "files_found": "Files in the archive"}

def _table(rows: list) -> str:
    if rows and isinstance(rows[0], dict):
        heads = list(rows[0])
        return html_table([h.replace("_", " ") for h in heads], [["" if r.get(h) is None else r[h] for h in heads] for r in rows], True)
    return html_table(["Entry"], [[r] for r in rows], True)

def _part(d: dict) -> str:
    body = html_tiles([(k.replace("_", " "), str(v), "") for k, v in (d.get("summary") or {}).items() if not isinstance(v, dict)])
    facts = [[k.replace("_", " "), v] for k, v in d.items() if v not in ("", None) and not isinstance(v, (dict, list))]
    for key in ("backup_info", "date_range"):
        facts += [[k.replace("_", " "), v] for k, v in (d.get(key) or {}).items() if v]
    body += "<h2>Facts</h2>" + html_table(["Name", "Value"], facts)
    if d.get("devices"):
        d = {**d, "devices": [{"kind": k, "value": v} for k, values in d["devices"].items() for v in values]}
    for key in sorted((k for k, v in d.items() if isinstance(v, list) and v), key=lambda k: (k != "not_covered", k == "files_found")):
        body += f"<h2>{_TITLES.get(key, key.replace('_', ' ').title())} ({len(d[key])})</h2>" + _table(d[key])
    return body

def report_page(data) -> str:
    """Any result as a self-contained page; every text is escaped."""
    if isinstance(data, list):
        data = {"type": "Timeline", "events": data}
    parts = data["results"] if "results" in data else [data]
    body = html_search("Filter all tables…")
    for d in parts:
        body += (f"<h2>{d['type']}</h2>" if len(parts) > 1 else "") + _part(d)
    if data.get("timeline"):
        body += f"<h2>Timeline ({len(data['timeline'])})</h2>" + _table(data["timeline"])
    return html_page("OCloud", __version__, f"{__author__} · {__website__}", data["type"], [("Time", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))], body)
