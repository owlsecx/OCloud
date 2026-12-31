from __future__ import annotations

import json
import plistlib
import shutil
import sqlite3
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

from .safe_zip import timeline_add
from .when import from_apple, to_iso

# what a database holds is told by its tables, whatever its file is called
_KINDS = (("contacts", "ABPerson"), ("calls", "ZCALLRECORD"), ("calls", "call"),
          ("sms", "message"), ("safari", "history_visits"))

class ICloudAnalyser:
    """
    Analyses iPhone / iPad backup folders as Finder and iTunes write them
    (files named by their hash), and folders of files already extracted.
    """

    def analyse(self, path: str) -> dict:
        result = {
            "path":         path,
            "type":         "iCloud Backup",
            "backup_info":  {},
            "encrypted":    False,
            "contacts":     [],
            "call_log":     [],
            "sms_count":    0,
            "safari_urls":  [],
            "apps":         [],
            "not_covered":  [],
            "summary":      {},
        }
        folder = Path(path)
        if not folder.is_dir():
            result["error"] = "Not a folder" if folder.exists() else "Path does not exist"
            return result

        self._read_info(folder, result)
        found = 0
        for db in self._databases(folder, result):
            try:
                found += self._read_database(db, result)
            except (sqlite3.Error, OSError) as e:
                result["not_covered"].append(f"{db.relative_to(folder)}: {e}")
        for jf in sorted(folder.rglob("*.json")):
            if any(word in jf.name.lower() for word in ("contact", "sms", "call")):
                try:
                    found += self._read_json(jf.name.lower(), json.loads(jf.read_text(encoding="utf-8-sig")), result)
                except (OSError, ValueError) as e:
                    result["not_covered"].append(f"{jf.relative_to(folder)}: {e}")

        if result["encrypted"]:
            result["not_covered"].insert(0, "The backup is encrypted: its databases cannot be read without decrypting it first")
        if not found and not result["backup_info"]:
            result["error"] = "No backup and no known database in this folder"
            return result
        result["summary"] = {
            "contacts":    len(result["contacts"]),
            "calls":       len(result["call_log"]),
            "sms":         result["sms_count"],
            "safari_urls": len(result["safari_urls"]),
            "apps":        len(result["apps"]),
        }
        return result

    def _read_info(self, folder: Path, result: dict) -> None:
        plists: Dict[str, dict] = {}
        for name in ("Info.plist", "Manifest.plist"):
            if (folder / name).exists():
                try:
                    with open(folder / name, "rb") as f:
                        data = plistlib.load(f)
                    plists[name] = data if isinstance(data, dict) else {}
                except Exception as e:          # plistlib raises many kinds for damaged files
                    result["not_covered"].append(f"{name}: not readable ({type(e).__name__})")
        info, manifest = plists.get("Info.plist", {}), plists.get("Manifest.plist", {})
        lock = manifest.get("Lockdown") if isinstance(manifest.get("Lockdown"), dict) else {}
        result["encrypted"] = bool(manifest.get("IsEncrypted"))
        last = info.get("Last Backup Date") or manifest.get("Date") or ""
        facts = {
            "device_name":    info.get("Device Name") or lock.get("DeviceName"),
            "product_type":   info.get("Product Type") or lock.get("ProductType"),
            "ios_version":    info.get("Product Version") or lock.get("ProductVersion"),
            "serial_number":  info.get("Serial Number") or lock.get("SerialNumber"),
            "imei":           info.get("IMEI"),
            "phone_number":   info.get("Phone Number"),
            "last_backup":    to_iso(f"{last}Z") if last else "",       # property lists hold UTC
            "itunes_version": info.get("iTunes Version"),
        }
        result["backup_info"] = {k: str(v) for k, v in facts.items() if v}
        apps = info.get("Installed Applications") or list(manifest.get("Applications") or [])
        result["apps"] = sorted(str(a) for a in apps) if isinstance(apps, list) else []
        if result["backup_info"].get("last_backup"):
            timeline_add(facts["last_backup"], "iCloud Backup", f"Backup created — {facts['device_name'] or ''}", facts["product_type"] or "")

    def _databases(self, folder: Path, result: dict) -> List[Path]:
        found = []
        for p in sorted(folder.rglob("*")):
            try:
                if p.is_file() and p.name != "Manifest.db":
                    with open(p, "rb") as f:
                        if f.read(16) == b"SQLite format 3\0":
                            found.append(p)
            except OSError as e:
                result["not_covered"].append(f"{p.relative_to(folder)}: {e.strerror or e}")
        return found

    def _read_database(self, path: Path, result: dict) -> int:
        """Reads a copy: SQLite would write next to the evidence."""
        with tempfile.TemporaryDirectory(prefix="ocloud_") as tmp:
            copy = Path(tmp) / "evidence.db"
            shutil.copyfile(path, copy)
            if Path(f"{path}-wal").is_file():   # what is not merged into the file yet
                shutil.copyfile(f"{path}-wal", f"{copy}-wal")
            con = sqlite3.connect(str(copy))
            con.text_factory = lambda b: b.decode("utf-8", "replace")
            try:
                tables = {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                kinds = [(kind, table) for kind, table in _KINDS if table in tables]
                for kind, table in kinds:
                    getattr(self, f"_{kind}")(con, table, tables, result)
                return len(kinds)
            finally:
                con.close()

    def _contacts(self, con, _table: str, tables: set, result: dict) -> None:
        numbers: Dict[int, List[str]] = {}
        if "ABMultiValue" in tables:            # property 3 is the telephone number
            for owner, value in con.execute("SELECT record_id, value FROM ABMultiValue WHERE property = 3"):
                numbers.setdefault(owner, []).append(str(value))
        for row, first, last, org in con.execute("SELECT ROWID, First, Last, Organization FROM ABPerson"):
            name = f"{first or ''} {last or ''}".strip() or org or ""
            if name or row in numbers:
                result["contacts"].append({"name": str(name), "phone": ", ".join(numbers.get(row, []))})

    def _calls(self, con, table: str, _tables: set, result: dict) -> None:
        apple = table == "ZCALLRECORD"
        query = "SELECT ZADDRESS, ZDURATION, ZDATE FROM ZCALLRECORD" if apple else "SELECT address, duration, date FROM call"
        for number, duration, date in con.execute(query):
            if isinstance(number, bytes):
                number = number.decode("utf-8", "replace")
            self._call(number, duration, from_apple(date) if apple else to_iso(date), result)

    def _call(self, number, duration, time: str, result: dict) -> None:
        length = str(round(duration)) if isinstance(duration, float) else str(duration if duration is not None else "")
        result["call_log"].append({"number": str(number or ""), "duration": length, "time": time})
        timeline_add(time, "iCloud Call", f"Call: {number or 'unknown number'}", f"{length} s" if length else "")

    def _sms(self, con, _table: str, _tables: set, result: dict) -> None:
        result["sms_count"] += con.execute("SELECT COUNT(*) FROM message").fetchone()[0]

    def _safari(self, con, _table: str, tables: set, result: dict) -> None:
        if "history_items" not in tables:
            return
        for url, title, date in con.execute(
                "SELECT i.url, v.title, v.visit_time FROM history_visits v "
                "JOIN history_items i ON v.history_item = i.id ORDER BY v.visit_time DESC"):
            if url:
                time = from_apple(date)
                result["safari_urls"].append({"url": str(url), "title": str(title or ""), "time": time})
                timeline_add(time, "Safari", f"Visited: {title or url}", url)

    def _read_json(self, name: str, data, result: dict) -> int:
        """Lists another extraction tool has written."""
        rows = [x for x in data if isinstance(x, dict)] if isinstance(data, list) else []

        def pick(entry: dict, *keys: str) -> str:
            return next((str(entry[k]) for k in keys if entry.get(k) not in (None, "")), "")

        for entry in rows:
            time = to_iso(pick(entry, "date", "timestamp"))
            if "contact" in name:
                who = pick(entry, "name", "displayName")
                if who:
                    result["contacts"].append({"name": who, "phone": pick(entry, "phone", "phoneNumber")})
            elif "sms" in name:
                result["sms_count"] += 1
                timeline_add(time, "iCloud SMS", pick(entry, "body", "text"))
            else:
                self._call(pick(entry, "address", "number"), pick(entry, "duration"), time, result)
        return 1 if rows else 0
