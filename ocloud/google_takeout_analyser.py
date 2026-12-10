from __future__ import annotations

import hashlib
import json
import os
import zipfile

from .safe_zip import safe_zip_namelist, safe_zip_read, timeline_add

class GoogleTakeoutAnalyser:
    """
    Analyses a Google Takeout ZIP export.
    Extracts: location history, activity, search, YouTube,
    Chrome history, contacts, Drive file list.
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
            "devices":          [],
            "summary":          {},
        }

        if not os.path.isfile(path):
            result["error"] = "File not found"
            return result

        size = os.path.getsize(path)
        result["size_mb"] = round(size / 1e6, 2)
        result["sha256"]  = self._hash(path)

        if not zipfile.is_zipfile(path):
            result["error"] = "Not a valid ZIP file"
            return result

        with zipfile.ZipFile(path, "r") as zf:
            try:
                names = safe_zip_namelist(zf)
            except ValueError as e:
                result["error"] = str(e)
                return result
            result["files_found"] = names

            # ── Location history ──────────────────────────────
            loc_paths = [n for n in names if "location history" in n.lower()
                         and n.endswith(".json")]
            for lp in loc_paths[:1]:
                try:
                    data = json.loads(safe_zip_read(zf, lp).decode("utf-8", "ignore"))
                    locs = data.get("locations", data.get("timelineObjects", []))
                    for item in locs[:5000]:
                        loc = item if "latitudeE7" in item \
                              else item.get("placeVisit", {}).get("location", {})
                        lat_e7 = loc.get("latitudeE7", 0)
                        lon_e7 = loc.get("longitudeE7", 0)
                        lat = lat_e7 / 1e7
                        lon = lon_e7 / 1e7
                        ts  = loc.get("timestamp", item.get("timestampMs", ""))
                        if lat and lon:
                            result["location_points"].append({
                                "lat": round(lat, 6),
                                "lon": round(lon, 6),
                                "ts":  str(ts),
                            })
                            timeline_add(str(ts), "Google Location",
                                         "Location recorded",
                                         str(round(lat, 6)) + "," + str(round(lon, 6)))
                except Exception:
                    pass

            # ── Search history ────────────────────────────────
            search_paths = [n for n in names if "my activity" in n.lower()
                            and "search" in n.lower() and n.endswith(".json")]
            for sp in search_paths[:1]:
                try:
                    data = json.loads(safe_zip_read(zf, sp).decode("utf-8", "ignore"))
                    if isinstance(data, list):
                        for item in data[:200]:
                            title = item.get("title", "")
                            ts    = item.get("time", "")
                            if title:
                                result["search_history"].append(
                                    {"query": title, "time": ts})
                                timeline_add(ts, "Google Search", title[:80])
                except Exception:
                    pass

            # ── YouTube watch history ─────────────────────────
            yt_paths = [n for n in names if "youtube" in n.lower()
                        and "watch" in n.lower() and n.endswith(".json")]
            for yp in yt_paths[:1]:
                try:
                    data = json.loads(safe_zip_read(zf, yp).decode("utf-8", "ignore"))
                    if isinstance(data, list):
                        for item in data[:200]:
                            title   = item.get("title", "")
                            subs    = item.get("subtitles") or []
                            channel = subs[0].get("name", "") if subs else ""
                            ts      = item.get("time", "")
                            if title:
                                result["youtube_watched"].append({
                                    "title": title, "channel": channel, "time": ts
                                })
                                timeline_add(ts, "YouTube", "Watched: " + title[:60])
                except Exception:
                    pass

            # ── Chrome history ────────────────────────────────
            chrome_paths = [n for n in names if "chrome" in n.lower()
                            and "history" in n.lower() and n.endswith(".json")]
            for cp in chrome_paths[:1]:
                try:
                    data = json.loads(safe_zip_read(zf, cp).decode("utf-8", "ignore"))
                    items = data if isinstance(data, list) \
                            else data.get("Browser History", [])
                    for item in items[:300]:
                        url   = item.get("url", "")
                        title = item.get("title", "")
                        ts    = item.get("time_usec", "")
                        if url:
                            result["chrome_history"].append({
                                "url": url[:120], "title": title[:80], "time": str(ts)
                            })
                            timeline_add(str(ts), "Chrome",
                                         "Visited: " + (title or url)[:60])
                except Exception:
                    pass

            # ── Drive file list ───────────────────────────────
            drive_paths = [n for n in names if "drive" in n.lower()
                           and n.endswith(".json")]
            for dp in drive_paths[:1]:
                try:
                    data = json.loads(safe_zip_read(zf, dp).decode("utf-8", "ignore"))
                    files = data if isinstance(data, list) else []
                    for f in files[:100]:
                        name    = f.get("title", f.get("name", ""))
                        created = f.get("createdDate", f.get("createdTime", ""))
                        size    = f.get("fileSize", "")
                        if name:
                            result["drive_files"].append({
                                "name": name, "created": created, "size": size
                            })
                except Exception:
                    pass

            # ── Account email ─────────────────────────────────
            profile_paths = [n for n in names if "profile.json" in n.lower()
                             or "subscriber.json" in n.lower()]
            for pp in profile_paths[:1]:
                try:
                    data = json.loads(safe_zip_read(zf, pp).decode("utf-8", "ignore"))
                    email = (data.get("email") or
                             data.get("Gmail Email Address") or
                             data.get("formattedEmail") or "")
                    if email:
                        result["account_email"] = str(email)
                except Exception:
                    pass

            # ── Date range ────────────────────────────────────
            all_ts = (
                [i["ts"]   for i in result["location_points"] if i.get("ts")] +
                [i["time"] for i in result["search_history"]  if i.get("time")] +
                [i["time"] for i in result["youtube_watched"] if i.get("time")]
            )
            if all_ts:
                sorted_ts = sorted(str(t) for t in all_ts if t)
                result["date_range"]["earliest"] = sorted_ts[0][:10]
                result["date_range"]["latest"]   = sorted_ts[-1][:10]

        result["summary"] = {
            "location_points": len(result["location_points"]),
            "searches":        len(result["search_history"]),
            "youtube_videos":  len(result["youtube_watched"]),
            "chrome_visits":   len(result["chrome_history"]),
            "drive_files":     len(result["drive_files"]),
            "total_files":     len(result["files_found"]),
        }
        return result

    def _hash(self, path: str) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
