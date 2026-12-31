from __future__ import annotations

import os
import zipfile

from .colors import C, color, plain
from .helpers import notes, print_header, section
from .report_export import _device_profiler, ask_export, remember

def module_devices():
    print_header("Device Profiler — Extract Identifiers from Evidence")
    print(color("  [i] Scans text files for IMEI, MACs, emails, UUIDs...", C.DIM))
    print()

    src_type = input(color(
        "  [»] Source type: [F]older / [Z]ip file: ", C.CYAN
    )).strip().upper()

    path = input(color("  [»] Path: ", C.CYAN)).strip().strip('"')
    if not os.path.exists(path):
        print(color("  [✘] Path not found: " + path, C.RED))
        return

    print(color("  [*] Scanning for device identifiers...", C.DIM))

    if src_type == "Z":
        if not zipfile.is_zipfile(path):
            print(color("  [✘] Not a valid ZIP file: " + path, C.RED))
            return
        devices = _device_profiler.scan_zip(path)
    else:
        if not os.path.isdir(path):
            print(color("  [✘] Not a directory: " + path, C.RED))
            return
        devices = _device_profiler.scan_folder(path)

    _print_device_profile(devices)


def _print_device_profile(devices: dict):
    section("Device Identifiers Found")
    any_found = False
    for label, values in devices.items():
        if not values:
            continue
        any_found = True
        count_str = str(len(values)) + " found"
        print("  " + color("│", C.YELLOW) + "  " +
              color(label.ljust(18), C.CYAN) +
              color(count_str.ljust(12), C.DIM))
        for val in values[:5]:
            print("  " + color("│", C.YELLOW) + "      " +
                  color("→ " + plain(val), C.WHITE))
        if len(values) > 5:
            print("  " + color("│", C.YELLOW) + "      " +
                  color("  ... " + str(len(values) - 5) + " more in the report", C.DIM))
    if not any_found:
        print("  " + color("│", C.YELLOW) + "  " +
              color("[!] No identifiers found.", C.YELLOW))
