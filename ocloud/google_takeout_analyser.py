from __future__ import annotations

import datetime
import hashlib
import os
import re
import zipfile

from .safe_zip import Unreadable, safe_zip_namelist, suffix, timeline_add, zip_json
from .when import to_iso

def _dicts(data, *keys) -> list:
    """The entries of an export file: a list, or a list under one of the keys."""
    if isinstance(data, dict):
        data = next((data[k] for k in keys if isinstance(data.get(k), list)), [])
    return [x for x in data if isinstance(x, dict)] if isinstance(data, list) else []

def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}

def _name(entry: dict, *keys) -> str:
    return next((str(entry[k]) for k in keys if entry.get(k)), "")

class GoogleTakeoutAnalyser:
    """
    Analyses a Google Takeout ZIP export.
    Extracts: location history, search activity, YouTube,
    Chrome history, Drive file list, account address.
    """

    def analyse(self, path: str) -> dict:
        result = {
            "path":             path,
            "type":             "Google Takeout",
            "size_mb":          0,
            "sha256":           "",
            "files_found":      [],
            "location_points":  [],
            "search_history":   [],
            "youtube_watched":  [],
            "chrome_history":   [],
            "drive_files":      [],
            "account_email":    "",
            "date_range":       {"earliest": "", "latest": ""},
            "not_covered":      [],
            "summary":          {},
        }

        if not os.path.isfile(path):
            result["error"] = "File not found"
            return result
        try:
            result["size_mb"] = round(os.path.getsize(path) / 1e6, 2)
            result["sha256"]  = self._hash(path)
            with zipfile.ZipFile(path, "r") as zf:
                self._read(zf, result)
        except zipfile.BadZipFile:
            result["error"] = "Not a valid ZIP file"
            return result
        except (OSError, ValueError) as e:
            result["error"] = str(e)
            return result

        times = sorted(t for key in ("location_points", "search_history", "youtube_watched", "chrome_history")
                       for t in (i["time"] for i in result[key]) if t)
        if times:
            result["date_range"] = {"earliest": times[0][:10], "latest": times[-1][:10]}
        result["summary"] = {
            "location_points": len(result["location_points"]),
            "searches":        len(result["search_history"]),
            "youtube_videos":  len(result["youtube_watched"]),
            "chrome_visits":   len(result["chrome_history"]),
            "drive_files":     len(result["drive_files"]),
            "total_files":     len(result["files_found"]),
        }
        return result

    def _read(self, zf: zipfile.ZipFile, result: dict) -> None:
        names = safe_zip_namelist(zf)
        result["files_found"] = names
        low = {n: n.lower() for n in names}

        def each(wanted):
            """(name, content) of every JSON member that is wanted"""
            for n in names:
                if suffix(n) == ".json" and wanted(low[n]):
                    try:
                        yield n, zip_json(zf, n)
                    except Unreadable as e:
                        result["not_covered"].append(str(e))

        def location(n):
            return "location history" in n or "/timeline/" in n or n.endswith("/records.json")

        for _, data in each(location):
            for item in _dicts(data, "locations", "timelineObjects"):
                visit = _dict(item.get("placeVisit"))
                loc   = item if "latitudeE7" in item else _dict(visit.get("location"))
                lat, lon = loc.get("latitudeE7"), loc.get("longitudeE7")
                if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
                    continue
                stay = _dict(visit.get("duration"))
                time = to_iso(_name(item, "timestamp", "timestampMs") or _name(stay, "startTimestamp", "startTimestampMs"))
                place = {"lat": round(lat / 1e7, 6), "lon": round(lon / 1e7, 6), "time": time}
                result["location_points"].append(place)
                timeline_add(time, "Google Location", "Location recorded", f"{place['lat']},{place['lon']}")

        def activity(n):
            return "my activity" in n and "/search/" in n or n.endswith("search-history.json")

        for name, data in each(activity):
            for item in _dicts(data):
                title = _name(item, "title")
                if title:
                    time = to_iso(item.get("time"))
                    result["search_history"].append({"query": title, "time": time})
                    timeline_add(time, "YouTube Search" if "youtube" in name.lower() else "Google Search", title)

        for _, data in each(lambda n: n.endswith("watch-history.json") or "youtube" in n and "watch" in n):
            for item in _dicts(data):
                title = _name(item, "title")
                if title:
                    time  = to_iso(item.get("time"))
                    subs  = _dicts(item.get("subtitles"))
                    result["youtube_watched"].append({"title": title, "channel": _name(subs[0], "name") if subs else "", "time": time})
                    timeline_add(time, "YouTube", title)

        for _, data in each(lambda n: "chrome" in n and "history" in n):
            for item in _dicts(data, "Browser History"):
                url, title = _name(item, "url"), _name(item, "title")
                if url:
                    time = to_iso(item.get("time_usec"))
                    result["chrome_history"].append({"url": url, "title": title, "time": time})
                    timeline_add(time, "Chrome", "Visited: " + (title or url), url)

        # the files of the Drive are members of the archive themselves
        for info in zf.infolist():
            m = re.search(r"(?:^|/)Drive/(.+)", info.filename)
            if m and not info.is_dir() and not info.filename.endswith("-info.json"):
                try:
                    changed = datetime.datetime(*info.date_time).strftime("%Y-%m-%dT%H:%M:%S")
                except ValueError:
                    changed = ""
                result["drive_files"].append({"name": m.group(1), "time": changed, "size": info.file_size})

        for _, data in each(lambda n: n.endswith("profile.json") or n.endswith("subscriber.json")):
            data = _dict(data)
            mails = _dicts(data.get("emails"))
            mail = _name(data, "email", "Gmail Email Address", "formattedEmail") or (_name(mails[0], "value") if mails else "")
            result["account_email"] = result["account_email"] or mail

        for n in names:
            if suffix(n) == ".html" and ("activity" in low[n] or "history" in low[n]):
                result["not_covered"].append(f"{n}: exported as HTML, only JSON is read (choose JSON in Takeout)")

    def _hash(self, path: str) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()
