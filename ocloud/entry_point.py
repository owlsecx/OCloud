from __future__ import annotations

import argparse
import json
import os
import sys

from .cloud_export_auto_detect import detect_cloud_export
from .identity import __version__, __website__
from .interrupt import single_interrupt
from .main_menu import main_menu
from .module_photo_evidence import photo_result
from .module_whatsapp_kml_autodetect import _wa_parser
from .report_export import _device_profiler, _google_analyser, _icloud_analyser, write_report

def _devices(path: str) -> dict:
    if not os.path.exists(path):
        return {"type": "Device Profile", "path": path, "error": "Path does not exist"}
    found = _device_profiler.scan_folder(path) if os.path.isdir(path) else _device_profiler.scan_zip(path)
    result = {"type": "Device Profile", "path": path, "devices": found, "not_covered": list(_device_profiler.problems),
              "summary": {k: len(v) for k, v in found.items() if v}}
    if os.path.isfile(path) and len(result["not_covered"]) == 1 and not result["summary"]:
        result["error"] = result["not_covered"][0]
    return result

def _photos(path: str) -> dict:
    if not os.path.isdir(path):
        return {"type": "Photo Evidence", "path": path, "error": "Not a folder"}
    return photo_result(path)

def main():
    p = argparse.ArgumentParser(
        prog="OCloud",
        description=f"OCloud — Cloud Evidence Collector v{__version__} — {__website__}",
        epilog="The result is printed as JSON. Exit code: 0 done, 2 not readable or not saved.",
    )
    what = p.add_mutually_exclusive_group()
    what.add_argument("-g", "--google", metavar="ZIP", help="Analyse Google Takeout ZIP")
    what.add_argument("-i", "--icloud", metavar="DIR", help="Analyse iCloud / iTunes backup folder")
    what.add_argument("-p", "--photos", metavar="DIR", help="Extract EXIF from image folder")
    what.add_argument("-w", "--whatsapp", metavar="TXT", help="Parse WhatsApp chat export .txt")
    what.add_argument("-d", "--devices", metavar="PATH", help="Extract device identifiers from a ZIP or folder")
    what.add_argument("--detect", metavar="PATH", help="Auto-detect cloud export type for path")
    p.add_argument("-o", "--output", metavar="FILE", help="Also save the JSON report to this file")
    p.add_argument("--html", metavar="FILE", help="Also save the result as one self-contained page")
    p.add_argument("--version", action="version", version=f"OCloud {__version__}")
    args = p.parse_args()
    single_interrupt()

    if args.detect:
        if not os.path.exists(args.detect):
            p.error(f"path not found: {args.detect}")
        print(detect_cloud_export(args.detect))
        return
    jobs = ((args.google, _google_analyser.analyse), (args.icloud, _icloud_analyser.analyse), (args.photos, _photos),
            (args.whatsapp, _wa_parser.parse_file), (args.devices, _devices))
    try:
        for path, job in jobs:
            if path is not None:
                sys.exit(_run(job(path), args.output, args.html))
        if args.output or args.html:
            p.error("--output and --html need something to analyse")
        main_menu()
    except EOFError:
        # Ctrl-D / closed input: leave cleanly, no traceback
        print(f"\n\n  [✔] Goodbye! — {__website__}\n")
    except KeyboardInterrupt:
        print("\n\n  [!] Interrupted.\n", file=sys.stderr)
        sys.exit(130)

def _run(result: dict, output, html) -> int:
    if "error" in result:
        print(f"OCloud: {result['path']}: {result['error']}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str).encode("utf-8", "replace").decode("utf-8"))
    for line in result.get("not_covered", []):
        print(f"OCloud: not covered: {line}", file=sys.stderr)
    saved = not output or write_report(result, output, "J")
    return 0 if (not html or write_report(result, html, "H")) and saved else 2
