from __future__ import annotations

from .colors import C, color

def banner():
    print(color(r"""
   ██████╗ ██╗   ██╗ █████╗ ██╗   ██╗██╗  ████████╗
  ██╔═══██╗██║   ██║██╔══██╗██║   ██║██║  ╚══██╔══╝
  ██║   ██║██║   ██║███████║██║   ██║██║     ██║
  ██║   ██║╚██╗ ██╔╝██╔══██║██║   ██║██║     ██║
  ╚██████╔╝ ╚████╔╝ ██║  ██║╚██████╔╝███████╗██║
   ╚═════╝   ╚═══╝  ╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝
""", C.CYAN))
    print(color("        Cloud Evidence Collector  v2.0.0", C.MAGENTA))
    print(color("   Google Takeout | iCloud | EXIF | Timeline", C.WHITE))
    print()
    print(color("  Author  : ", C.DIM + C.WHITE) + color("khaled.s.haddad", C.CYAN) +
          color("   |   Website : ", C.DIM + C.WHITE) + color("owlsec.org", C.CYAN))
    print(color("─" * 62, C.CYAN))
    print()
