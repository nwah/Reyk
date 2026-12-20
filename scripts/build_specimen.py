#!/usr/bin/env python3
"""Render documentation/specimen.typ to a 2048 × 1024 PNG using the built TTFs."""
from pathlib import Path

import typst

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "documentation" / "specimen.typ"
OUTPUT = SOURCE.with_suffix(".png")

typst.compile(
    SOURCE,
    output=OUTPUT,
    font_paths=[ROOT / "fonts" / "ttf"],
    ignore_system_fonts=True,
    ppi=72,
)
print(f"Wrote {OUTPUT.relative_to(ROOT)}")
