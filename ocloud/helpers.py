from __future__ import annotations

import os

from .colors import C, color

def clear():
    os.system("cls" if os.name == "nt" else "clear")


def pause():
    input(color("\n  [↩] Press Enter to return to main menu...", C.YELLOW))


def print_header(title):
    print()
    print(color("─" * 62, C.CYAN))
    print(color("  " + title, C.BOLD + C.CYAN))
    print(color("─" * 62, C.CYAN))


def section(title):
    print()
    print(color("  ┌─ " + title, C.YELLOW + C.BOLD))


def row(key, val, key_width=18):
    pad = max(key_width - len(str(key)), 1)
    print("  " + color("│", C.YELLOW) + "  " +
          color(str(key) + ":" + " " * pad, C.CYAN) + " " +
          color(str(val), C.WHITE))
