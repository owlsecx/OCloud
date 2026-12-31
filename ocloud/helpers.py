from __future__ import annotations

import sys

from .colors import C, color, plain

def clear():
    if sys.stdout.isatty():
        print("\033[H\033[2J\033[3J", end="", flush=True)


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
          color(plain(val), C.WHITE))

def count(label, number):
    """A line of a summary; nothing found is not an error."""
    print("  " + color("│", C.YELLOW) + "  " + color(str(label).replace("_", " ").title().ljust(22), C.CYAN) + " " +
          color(str(number), C.GREEN if number else C.DIM))

def notes(lines):
    """What the result does not cover."""
    if lines:
        section("Not covered by this result")
        for line in lines[:15]:
            print("  " + color("│", C.YELLOW) + "  " + color("[!] " + plain(line), C.YELLOW))
        if len(lines) > 15:
            print("  " + color("│", C.YELLOW) + "  " + color(f"... {len(lines) - 15} more in the report", C.DIM))
