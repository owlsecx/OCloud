from __future__ import annotations

import re
import zipfile
from pathlib import Path

from .safe_zip import safe_zip_read

class DeviceProfiler:
    """
    Scans any evidence folder and extracts device identifiers:
    IMEI, serial numbers, MAC addresses, user-agents, account IDs.
    """

    PATTERNS = [
        ("IMEI",          r"\b\d{15}\b"),
        ("Serial Number", r"\b[A-Z0-9]{8,14}\b"),
        ("MAC Address",   r"\b([0-9A-Fa-f]{2}[:\-]){5}[0-9A-Fa-f]{2}\b"),
        ("IPv4 Address",  r"\b(\d{1,3}\.){3}\d{1,3}\b"),
        ("Email",         r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"),
        ("Phone Number",  r"\+?[\d\s\-\(\)]{10,15}"),
        ("Google ID",     r'"id"\s*:\s*"(\d{21})"'),
        ("Apple ID",      r"[a-zA-Z0-9._%+\-]+@(icloud|me|apple)\.com"),
        ("UUID",          r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}"
                          r"-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"),
        ("Android ID",    r'"androidId"\s*:\s*"([0-9a-fA-F]{16})"'),
    ]

    def scan_folder(self, path: str) -> dict:
        result: dict = {label: set() for label, _ in self.PATTERNS}
        for f in Path(path).rglob("*"):
            if not f.is_file():
                continue
            ext = f.suffix.lower()
            if ext not in (".json", ".txt", ".csv", ".xml", ".plist",
                           ".log", ".html", ".js", ""):
                continue
            try:
                text = f.read_text(encoding="utf-8", errors="ignore")
                for label, pattern in self.PATTERNS:
                    for m in re.finditer(pattern, text):
                        val = m.group(0).strip()
                        if len(val) > 4:
                            result[label].add(val)
            except Exception:
                pass
        return {k: sorted(v)[:20] for k, v in result.items()}

    def scan_zip(self, path: str) -> dict:
        result: dict = {label: set() for label, _ in self.PATTERNS}
        try:
            with zipfile.ZipFile(path, "r") as zf:
                for name in zf.namelist():
                    ext = Path(name).suffix.lower()
                    if ext not in (".json", ".txt", ".csv", ".xml", ".html"):
                        continue
                    try:
                        text = safe_zip_read(zf, name, maxsize=2_000_000).decode("utf-8", "ignore")
                        for label, pattern in self.PATTERNS:
                            for m in re.finditer(pattern, text):
                                val = m.group(0).strip()
                                if len(val) > 4:
                                    result[label].add(val)
                    except Exception:
                        pass
        except Exception:
            pass
        return {k: sorted(v)[:20] for k, v in result.items()}
