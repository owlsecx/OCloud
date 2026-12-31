from __future__ import annotations

import os
import sys

class C:
    RED     = "\033[91m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    CYAN    = "\033[96m"
    WHITE   = "\033[97m"
    BOLD    = "\033[1m"
    RESET   = "\033[0m"
    MAGENTA = "\033[95m"
    BLUE    = "\033[94m"
    DIM     = "\033[2m"
    ORANGE  = "\033[38;5;214m"


_ON = sys.stdout.isatty() and not os.environ.get("NO_COLOR")

def color(text, clr):
    return clr + str(text) + C.RESET if _ON else str(text)

def plain(text) -> str:
    """Text out of the evidence may hold characters that change the terminal."""
    return "".join(ch if ch.isprintable() else " " for ch in str(text))
