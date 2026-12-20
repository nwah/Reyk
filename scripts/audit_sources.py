#!/usr/bin/env python3
"""Read-only source inventory and consistency audit for the Reyk project."""
from pathlib import Path
import plistlib
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "sources"
findings = []

def report(level, message):
    findings.append((level, message))
    print(f"{level}: {message}")

print("Reyk source audit (read-only; does not build or modify fonts)\n")
files = sorted(p for p in SOURCES.iterdir()) if SOURCES.exists() else []
for suffix in (".glyphs", ".ufo", ".designspace"):
    matching = [
        p for p in files
        if p.name.endswith(suffix)
        and not (suffix == ".glyphs" and "(Autosaved)" in p.name)
    ]
    print(f"{suffix}: {len(matching)}")

# Report potential competing source-of-truth files.
glyphs_files = [
    p for p in files
    if p.suffix == ".glyphs" and "(Autosaved)" not in p.name
]
if len(glyphs_files) > 1:
    report("BLOCKER", "Multiple Glyphs sources are present; confirm the authoritative file and whether the other is a variant or historical snapshot.")

# Check UFO structure and metadata consistency without requiring font tooling.
ufo_names = [p for p in files if p.name.endswith(".ufo")]
families = {}
for ufo in ufo_names:
    info_file = ufo / "fontinfo.plist"
    glyph_contents = ufo / "glyphs" / "contents.plist"
    if not info_file.exists() or not glyph_contents.exists():
        report("ERROR", f"{ufo.name} is missing fontinfo.plist or glyphs/contents.plist")
        continue
    try:
        info = plistlib.loads(info_file.read_bytes())
        glyph_map = plistlib.loads(glyph_contents.read_bytes())
    except Exception as exc:
        report("ERROR", f"Could not parse {ufo.name}: {exc}")
        continue
    family = info.get("familyName", "")
    families.setdefault(family, []).append(ufo.name)
    missing = [key for key in ("familyName", "styleName", "unitsPerEm", "ascender", "descender") if key not in info]
    if missing:
        report("ERROR", f"{ufo.name} lacks UFO metadata: {', '.join(missing)}")
    if len(glyph_map) < 200:
        report("WARN", f"{ufo.name} has only {len(glyph_map)} glyph records; verify expected coverage.")
    if not info.get("openTypeNameLicense") or not info.get("openTypeNameLicenseURL"):
        report("BLOCKER", f"{ufo.name} lacks license description and/or license URL metadata.")
    copyright_text = str(info.get("copyright", ""))
    if "All rights reserved" in copyright_text:
        report("BLOCKER", f"{ufo.name} retains an 'All rights reserved' copyright string; confirm open license and update metadata before distribution.")
    if family and re.search(r"\d", family):
        report("WARN", f"{ufo.name} family name is '{family}', which looks like an internal/project-coded name; confirm final Google Fonts naming.")
print("\nUFO family names:")
for family, names in sorted(families.items()):
    print(f"  {family or '(missing)'}: {len(names)} masters")
if len(families) > 1:
    report("BLOCKER", "UFO masters contain multiple family names; define intended families and ensure the source/build setup matches them.")

# Validate designspace source paths and summarize its scope.
for designspace in (p for p in files if p.suffix == ".designspace"):
    try:
        tree = ET.parse(designspace)
        source_nodes = tree.findall(".//sources/source")
        source_names = [Path(n.attrib.get("filename", "")).name for n in source_nodes]
        missing = [name for name in source_names if not (SOURCES / name).exists()]
        if missing:
            report("ERROR", f"{designspace.name} references missing sources: {', '.join(missing)}")
        print(f"\n{designspace.name}: {len(source_nodes)} masters: {', '.join(source_names)}")
        referenced = set(source_names)
        unreferenced = [p.name for p in ufo_names if p.name not in referenced]
        if unreferenced:
            report("BLOCKER", f"{designspace.name} omits {len(unreferenced)} copied UFO(s); confirm intended family/style scope and build source.")
    except Exception as exc:
        report("ERROR", f"Could not parse {designspace.name}: {exc}")

if not (ROOT / "OFL.txt").exists() or "TODO" in (ROOT / "OFL.txt").read_text(errors="replace"):
    report("BLOCKER", "OFL.txt is still a placeholder; no valid license grant is present.")
if not any((ROOT / "build.sh").exists() for _ in [0]) and not (ROOT / "config.yaml").exists():
    report("BLOCKER", "No reproducible one-command font build is configured.")
if not any((ROOT / "fonts").rglob("*.ttf")):
    report("INFO", "No candidate TTF binaries are present, so FontBakery compiled-font QA cannot run yet.")
else:
    variable_dir = ROOT / "fonts" / "variable"
    static_ttfs = sorted((ROOT / "fonts" / "ttf").glob("*.ttf"))
    static_otfs = sorted((ROOT / "fonts" / "otf").glob("*.otf"))
    ttf_names = {p.stem for p in static_ttfs} | {p.stem for p in variable_dir.glob("*.ttf")}
    expected = ("Reyk[wght].ttf", "Reyk-Italic[wght].ttf")
    missing = [name for name in expected if not (variable_dir / name).is_file()]
    slant_fonts = [p for p in variable_dir.glob("*.ttf") if p.name not in expected]
    print(
        f"\nBuilt fonts: {len(static_ttfs)} static TTF, {len(static_otfs)} static OTF, "
        f"{len(expected) - len(missing)} of {len(expected)} Google Fonts variable, "
        f"{len(slant_fonts)} variable with slant axis"
    )
    if missing:
        report("BLOCKER", f"Google Fonts variable TTFs are missing: {', '.join(missing)}; run ./build.sh and check for build errors.")
    if not static_ttfs:
        report("BLOCKER", "Static TTFs are missing from fonts/ttf; run ./build.sh and check for build errors.")
    if not static_otfs:
        report("BLOCKER", "Static OTFs are missing from fonts/otf; run ./build.sh and check for build errors.")
    for flavor in ("woff", "woff2"):
        web_names = {p.stem for p in (ROOT / "fonts" / flavor).glob(f"*.{flavor}")}
        print(f"Web fonts: {len(web_names)} {flavor.upper()}")
        if ttf_names - web_names:
            report("BLOCKER", f"fonts/{flavor} lacks: {', '.join(sorted(ttf_names - web_names))}; run ./build.sh and check for build errors.")

print("\nSummary:")
for level in ("BLOCKER", "ERROR", "WARN", "INFO"):
    count = sum(1 for item, _ in findings if item == level)
    if count:
        print(f"  {level}: {count}")
print("\nSource audit is diagnostic only. Resolve blockers, build candidate fonts, then run FontBakery as documented in README.md.")
sys.exit(1 if any(level in ("BLOCKER", "ERROR") for level, _ in findings) else 0)
