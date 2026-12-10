from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .safe_zip import timeline_add

class ICloudAnalyser:
    """
    Analyses iCloud backup folders.
    Compatible with OMOBILESCAN extractions and iTunes backups.
    """

    def analyse(self, path: str) -> dict:
        result = {
            "path":         path,
            "type":         "iCloud Backup",
            "backup_info":  {},
            "contacts":     [],
            "call_log":     [],
            "sms_count":    0,
            "safari_urls":  [],
            "locations":    [],
            "apps":         [],
            "device_info":  {},
            "summary":      {},
        }

        folder = Path(path)
        if not folder.exists():
            result["error"] = "Path does not exist"
            return result

        # ── Manifest / Info.plist ─────────────────────────────
        info_plist = folder / "Info.plist"
        manifest   = folder / "Manifest.plist"
        for plist_path in [info_plist, manifest]:
            if plist_path.exists():
                data = self._read_plist(plist_path)
                if data:
                    result["backup_info"].update({
                        "device_name":    data.get("Device Name", ""),
                        "product_type":   data.get("Product Type", ""),
                        "ios_version":    data.get("Product Version", ""),
                        "serial_number":  data.get("Serial Number", ""),
                        "imei":           data.get("IMEI", ""),
                        "last_backup":    str(data.get("Last Backup Date", "")),
                        "itunes_version": data.get("iTunes Version", ""),
                    })
                    dev = result["backup_info"]
                    result["device_info"] = dev
                    timeline_add(
                        dev.get("last_backup", ""),
                        "iCloud Backup",
                        "Backup created — " + dev.get("device_name", ""),
                        dev.get("product_type", "")
                    )

        # ── SQLite databases in backup ────────────────────────
        db_files = list(folder.rglob("*.db")) + list(folder.rglob("*.sqlite"))
        for db_path in db_files[:30]:
            db_name = db_path.name.lower()
            try:
                if "addressbook" in db_name or "contacts" in db_name:
                    contacts = self._read_contacts_db(db_path)
                    result["contacts"].extend(contacts[:200])
                elif "call" in db_name:
                    calls = self._read_call_db(db_path)
                    result["call_log"].extend(calls[:200])
                elif "sms" in db_name or "message" in db_name:
                    count = self._count_sms(db_path)
                    result["sms_count"] += count
                elif "history" in db_name and "safari" in str(db_path).lower():
                    urls = self._read_safari(db_path)
                    result["safari_urls"].extend(urls[:100])
            except Exception:
                pass

        # ── JSON files from OMOBILESCAN extraction ────────────
        json_files = list(folder.rglob("*.json"))
        for jf in json_files[:20]:
            try:
                data = json.loads(jf.read_text(encoding="utf-8", errors="ignore"))
                jname = jf.name.lower()
                if "contact" in jname and isinstance(data, list):
                    for c in data[:100]:
                        name  = c.get("name", c.get("displayName", ""))
                        phone = c.get("phone", c.get("phoneNumber", ""))
                        if name:
                            result["contacts"].append({"name": name, "phone": phone})
                elif "sms" in jname and isinstance(data, list):
                    result["sms_count"] += len(data)
                    for msg in data[:50]:
                        ts   = msg.get("date", msg.get("timestamp", ""))
                        body = msg.get("body", msg.get("text", ""))[:60]
                        timeline_add(str(ts), "iCloud SMS", body)
                elif "call" in jname and isinstance(data, list):
                    for call in data[:100]:
                        ts       = call.get("date", call.get("timestamp", ""))
                        number   = call.get("address", call.get("number", ""))
                        duration = call.get("duration", "")
                        result["call_log"].append({
                            "number": number, "duration": duration, "time": str(ts)
                        })
                        timeline_add(str(ts), "iCloud Call", "Call: " + str(number))
            except Exception:
                pass

        result["summary"] = {
            "contacts":    len(result["contacts"]),
            "calls":       len(result["call_log"]),
            "sms":         result["sms_count"],
            "safari_urls": len(result["safari_urls"]),
        }
        return result

    def _read_plist(self, path: Path) -> dict:
        try:
            import plistlib
            with open(path, "rb") as f:
                return plistlib.load(f)
        except Exception:
            return {}

    def _read_contacts_db(self, path: Path) -> list:
        contacts = []
        try:
            con = sqlite3.connect(str(path))
            cur = con.cursor()
            cur.execute(
                "SELECT First, Last, Organization FROM ABPerson LIMIT 200"
            )
            for row_data in cur.fetchall():
                first = row_data[0] or ""
                last  = row_data[1] or ""
                org   = row_data[2] or ""
                name  = (first + " " + last).strip() or org
                if name:
                    contacts.append({"name": name, "phone": ""})
            con.close()
        except Exception:
            pass
        return contacts

    def _read_call_db(self, path: Path) -> list:
        calls = []
        try:
            con = sqlite3.connect(str(path))
            cur = con.cursor()
            cur.execute(
                "SELECT address, duration, date FROM call LIMIT 200"
            )
            for row_data in cur.fetchall():
                number   = str(row_data[0] or "")
                duration = str(row_data[1] or "")
                ts       = str(row_data[2] or "")
                calls.append({"number": number, "duration": duration, "time": ts})
                timeline_add(ts, "iCloud Call", "Call: " + number)
            con.close()
        except Exception:
            pass
        return calls

    def _count_sms(self, path: Path) -> int:
        try:
            con = sqlite3.connect(str(path))
            cur = con.cursor()
            cur.execute("SELECT COUNT(*) FROM message")
            count = cur.fetchone()[0]
            con.close()
            return count
        except Exception:
            return 0

    def _read_safari(self, path: Path) -> list:
        urls = []
        try:
            con = sqlite3.connect(str(path))
            cur = con.cursor()
            cur.execute(
                "SELECT url, title, visit_time FROM history_visits "
                "JOIN history_items ON history_visits.history_item = history_items.id "
                "ORDER BY visit_time DESC LIMIT 100"
            )
            for row_data in cur.fetchall():
                url   = str(row_data[0] or "")
                title = str(row_data[1] or "")
                ts    = str(row_data[2] or "")
                if url:
                    urls.append({"url": url[:120], "title": title[:80], "time": ts})
                    timeline_add(ts, "Safari", "Visited: " + (title or url)[:60])
            con.close()
        except Exception:
            pass
        return urls
