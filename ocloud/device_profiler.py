from __future__ import annotations

import ipaddress
import plistlib
import re
import zipfile
from pathlib import Path
from typing import Dict, List

from .safe_zip import Unreadable, safe_zip_namelist, safe_zip_read, suffix

_TEXT = {".json", ".txt", ".csv", ".xml", ".plist", ".log", ".html", ".js", ".vcf", ""}

_LIMIT = 64 * 1024 * 1024                       # of one file

def _imei(text: str) -> bool:
    """The last digit is a check digit; any 15 digits would match otherwise."""
    total = 0
    for i, ch in enumerate(text):
        n = int(ch) * (2 if i % 2 else 1)
        total += n // 10 + n % 10
    return total % 10 == 0 and len(set(text)) > 2

def _ipv4(text: str) -> bool:
    try:
        return not ipaddress.IPv4Address(text).is_unspecified
    except ValueError:
        return False

def _phone(text: str) -> bool:
    return 8 <= sum(c.isdigit() for c in text) <= 15

class DeviceProfiler:
    """
    Scans any evidence folder and extracts device identifiers:
    IMEI, serial numbers, MAC addresses, phone numbers, account IDs.
    """

    # a value without a shape of its own only counts behind its name
    PATTERNS = [
        ("IMEI",          r"(?<![\d.])(\d{15})(?![\d.])", _imei),
        ("Serial Number", r"(?i:serial[ _-]?(?:number|no)?)[\"']?\s*(?:</key>\s*<string>|[:=,]\s*[\"']?)([A-Za-z0-9]{8,14})\b", None),
        ("MAC Address",   r"(?<![0-9A-Fa-f:-])((?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}|(?:[0-9A-Fa-f]{2}-){5}[0-9A-Fa-f]{2})(?![0-9A-Fa-f:-])", None),
        ("IPv4 Address",  r"(?<![\d.])((?:\d{1,3}\.){3}\d{1,3})(?![\d.])", _ipv4),
        ("Email",         r"([a-zA-Z0-9._%+\-]{1,64}@[a-zA-Z0-9.\-]{1,200}\.[a-zA-Z]{2,})", None),
        ("Phone Number",  r"(?<![\w+])(\+\d[\d \-()]{6,18}\d)(?!\d)", _phone),
        ("Phone Number",  r"(?i:phone|tel|mobile|msisdn)\w*[\"']?\s*[:=]\s*[\"']?(\(?\d[\d \-()]{6,16}\d)(?!\d)", _phone),
        ("Google ID",     r'"(?:id|gaiaId|obfuscatedGaiaId)"\s*:\s*"(\d{21})"', None),
        ("Apple ID",      r"([a-zA-Z0-9._%+\-]{1,64}@(?:icloud|me|mac)\.com)\b", None),
        ("UUID",          r"(?<![0-9a-fA-F-])([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}"
                          r"-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})(?![0-9a-fA-F-])", None),
        ("Android ID",    r'"androidId"\s*:\s*"([0-9a-fA-F]{16})"', None),
    ]

    def __init__(self):
        self.compiled = [(label, re.compile(pattern), check) for label, pattern, check in self.PATTERNS]
        self.problems: List[str] = []           # of the last scan

    def _collect(self, name: str, data: bytes, found: Dict[str, set]) -> None:
        if data[:8] == b"bplist00":
            try:
                data = plistlib.dumps(plistlib.loads(data))
            except Exception:                   # plistlib raises many kinds for damaged files
                self.problems.append(f"{name}: damaged property list")
                return
        text = data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "replace")
        for label, pattern, check in self.compiled:
            for m in pattern.finditer(text):
                value = m.group(1).strip()
                if check is None or check(value):
                    found[label].add(value)

    def _empty(self) -> Dict[str, set]:
        self.problems = []
        return {label: set() for label, _, _ in self.PATTERNS}

    def scan_folder(self, path: str) -> dict:
        found = self._empty()
        for f in sorted(Path(path).rglob("*")):
            try:
                if f.suffix.lower() not in _TEXT or not f.is_file():
                    continue
                with open(f, "rb") as fh:
                    data = fh.read(_LIMIT + 1)
                if len(data) > _LIMIT:
                    self.problems.append(f"{f}: only the first {_LIMIT >> 20} MB searched")
                self._collect(str(f), data[:_LIMIT], found)
            except OSError as e:
                self.problems.append(f"{f}: {e.strerror or e}")
        return {k: sorted(v) for k, v in found.items()}

    def scan_zip(self, path: str) -> dict:
        found = self._empty()
        try:
            with zipfile.ZipFile(path, "r") as zf:
                for name in safe_zip_namelist(zf):
                    if suffix(name) in _TEXT:
                        try:
                            self._collect(name, safe_zip_read(zf, name, _LIMIT), found)
                        except Unreadable as e:
                            self.problems.append(str(e))
        except (OSError, ValueError, zipfile.BadZipFile) as e:
            self.problems.append(f"{path}: {e}")
        return {k: sorted(v) for k, v in found.items()}
