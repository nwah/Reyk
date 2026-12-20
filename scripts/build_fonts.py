#!/usr/bin/env python3
"""Build Reyk variable TTFs and named static TTFs and OTFs from the Glyphs source,
plus WOFF and WOFF2 versions of every TTF.

fonts/ttf/       named static TTF instances
fonts/otf/       named static OTF instances
fonts/variable/  Google Fonts pair (Reyk[wght].ttf, Reyk-Italic[wght].ttf)
                 and Reyk[slnt,wght].ttf, with both axes
fonts/woff/      WOFF versions of the static and variable TTFs
fonts/woff2/     WOFF2 versions of the static and variable TTFs
"""
from pathlib import Path
import subprocess
import sys
import pyclipper
from fontTools.otlLib.builder import buildStatTable
from fontTools.pens.basePen import BasePen
from fontTools.ttLib.tables import _g_l_y_f as glyf
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sources" / "Reyk.glyphs"
VARIABLE_DIR = ROOT / "fonts" / "variable"
TTF_DIR = ROOT / "fonts" / "ttf"
OTF_DIR = ROOT / "fonts" / "otf"
WEB_DIRS = {flavor: ROOT / "fonts" / flavor for flavor in ("woff", "woff2")}
VARIABLE_PATH = VARIABLE_DIR / "Reyk[slnt,wght].ttf"
ROMAN_PATH = VARIABLE_DIR / "Reyk[wght].ttf"
ITALIC_PATH = VARIABLE_DIR / "Reyk-Italic[wght].ttf"
ITALIC_SLANT = -9
# Square units; larger than the rounding error in polygon areas.
OVERLAP_TOLERANCE = 5
MASTER_LOCATIONS = [{"wght": w, "slnt": s} for w in (100, 400, 900) for s in (0, ITALIC_SLANT)]

WEIGHTS = {
    100: "Thin", 200: "ExtraLight", 300: "Light", 400: "Regular", 500: "Medium",
    600: "SemiBold", 700: "Bold", 800: "ExtraBold", 900: "Black",
}


def set_name(font, name_id, value):
    """Replace every record of a name ID with one Windows English record."""
    font["name"].removeNames(nameID=name_id)
    font["name"].setName(value, name_id, 3, 1, 0x409)


class PolygonPen(BasePen):
    """Collect contours as polygons, approximating curves with short lines."""

    def __init__(self, glyph_set):
        super().__init__(glyph_set)
        self.polygons = []

    def _moveTo(self, point):
        self.polygons.append([point])

    def _lineTo(self, point):
        self.polygons[-1].append(point)

    def _qCurveToOne(self, control, end):
        start = self._getCurrentPoint()
        for step in range(1, 9):
            t = step / 8
            self.polygons[-1].append(tuple(
                (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t ** 2 * c
                for a, b, c in zip(start, control, end)
            ))


def has_overlaps(glyph_set, name):
    """Return whether contours overlap: their union is then smaller than their sum."""
    pen = PolygonPen(glyph_set)
    glyph_set[name].draw(pen)
    polygons = [[(round(x * 64), round(y * 64)) for x, y in p] for p in pen.polygons]
    polygons = [p for p in polygons if len(p) > 2 and pyclipper.Area(p)]
    if not polygons:
        return False
    clipper = pyclipper.Pyclipper()
    clipper.AddPaths(polygons, pyclipper.PT_SUBJECT, True)
    union = clipper.Execute(pyclipper.CT_UNION, pyclipper.PFT_NONZERO, pyclipper.PFT_NONZERO)
    total_area = abs(sum(map(pyclipper.Area, polygons)))
    union_area = abs(sum(map(pyclipper.Area, union)))
    return abs(total_area - union_area) / 64 ** 2 > OVERLAP_TOLERANCE


def set_overlap_flags(font, names):
    """Flag overlapping glyphs so that renderers fill them correctly."""
    for name in names:
        glyph = font["glyf"][name]
        if glyph.isComposite():
            glyph.components[0].flags |= glyf.OVERLAP_COMPOUND
        else:
            glyph.flags[0] |= glyf.flagOverlapSimple


def split_variable_font(slant, path):
    """Pin the slnt axis to get the wght-only roman or italic variable font."""
    italic = slant != 0
    font = instancer.instantiateVariableFont(TTFont(VARIABLE_PATH), {"slnt": slant})
    style = "Italic" if italic else "Regular"
    set_name(font, 1, "Reyk")
    set_name(font, 2, style)
    set_name(font, 4, f"Reyk {style}")
    set_name(font, 6, f"Reyk-{style}")
    # PostScript name prefix, so the two files cannot generate clashing names.
    set_name(font, 25, "ReykItalic" if italic else "Reyk")
    font["post"].italicAngle = slant
    if italic:
        font["OS/2"].fsSelection = font["OS/2"].fsSelection & ~(1 << 6) | 1
        font["head"].macStyle |= 1 << 1
        static_italic = TTFont(TTF_DIR / "Reyk-Italic.ttf")
        for field in ("caretSlopeRise", "caretSlopeRun", "caretOffset"):
            setattr(font["hhea"], field, getattr(static_italic["hhea"], field))
        static_italic.close()
    weights = [
        {"value": value, "name": name, "flags": 2 if value == 400 else 0}
        for value, name in WEIGHTS.items()
    ]
    weights[3]["linkedValue"] = 700
    ital = (
        {"value": 1, "name": "Italic"} if italic
        else {"value": 0, "name": "Roman", "flags": 2, "linkedValue": 1}
    )
    buildStatTable(font, [
        {"tag": "wght", "name": "Weight", "values": weights},
        {"tag": "ital", "name": "Italic", "values": [ital]},
    ], macNames=False)
    font["name"].removeUnusedNames(font)
    font.save(path)
    font.close()

if not SOURCE.is_file():
    sys.exit(f"Missing Glyphs source: {SOURCE}")

VARIABLE_DIR.mkdir(parents=True, exist_ok=True)
TTF_DIR.mkdir(parents=True, exist_ok=True)
OTF_DIR.mkdir(parents=True, exist_ok=True)

commands = [
    [
        "fontmake", "-g", str(SOURCE), "-o", "ttf", "-i",
        "--output-dir", str(TTF_DIR),
    ],
    [
        "fontmake", "-g", str(SOURCE), "-o", "otf", "-i",
        "--output-dir", str(OTF_DIR),
    ],
    [
        "fontmake", "-g", str(SOURCE), "-o", "variable",
        "--output-path", str(VARIABLE_PATH),
    ],
]

for command in commands:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)

split_variable_font(0, ROMAN_PATH)
split_variable_font(ITALIC_SLANT, ITALIC_PATH)

# The Win metrics are set in the Glyphs source. Stop if any outline in the family
# extends beyond them, since Windows would clip it.
variable_paths = [ROMAN_PATH, ITALIC_PATH, VARIABLE_PATH]
ttf_paths = sorted(TTF_DIR.glob("*.ttf"))
otf_paths = sorted(OTF_DIR.glob("*.otf"))
font_paths = ttf_paths + otf_paths + variable_paths
if not ttf_paths or not otf_paths or not all(path.is_file() for path in variable_paths):
    sys.exit("Expected generated fonts were not found; cannot check family Win metrics.")

# Static fonts have overlaps removed, but variable outlines keep them.
overlapping = set()
font = TTFont(VARIABLE_PATH)
for location in MASTER_LOCATIONS:
    glyph_set = font.getGlyphSet(location=location)
    overlapping.update(name for name in font.getGlyphOrder() if has_overlaps(glyph_set, name))
font.close()

clipped = []
for path in font_paths:
    font = TTFont(path)
    head, os2 = font["head"], font["OS/2"]
    if head.yMax > os2.usWinAscent or -head.yMin > os2.usWinDescent:
        clipped.append(
            f"  {path.name}: outlines {head.yMax}/{-head.yMin}, "
            f"Win metrics {os2.usWinAscent}/{os2.usWinDescent}"
        )
    font.close()
if clipped:
    sys.exit(
        "Outlines exceed the Win metrics; raise winAscent/winDescent in "
        "sources/Reyk.glyphs:\n" + "\n".join(clipped)
    )

for path in font_paths:
    font = TTFont(path)
    # Replace Glyphs' padded unique ID with a compact, deterministic value.
    style = path.stem.removeprefix("Reyk-")
    if path in variable_paths:
        style = {
            VARIABLE_PATH: "Variable", ROMAN_PATH: "VariableRoman", ITALIC_PATH: "VariableItalic",
        }[path]
    version = f"{font['head'].fontRevision:.3f}"
    for record in font["name"].names:
        if record.nameID == 3:
            record.string = f"Reyk;{version};Reyk-{style}".encode(record.getEncoding())
    # Give existing fvar instances stable PostScript names.
    if path in variable_paths:
        set_overlap_flags(font, overlapping)
        name_table = font["name"]
        for instance in font["fvar"].instances:
            subfamily = name_table.getDebugName(instance.subfamilyNameID) or "Instance"
            ps_name = "Reyk-" + "".join(c for c in subfamily if c.isalnum())
            instance.postscriptNameID = name_table.addName(ps_name)
    if path == VARIABLE_PATH:
        # Keep the variable font names canonical.
        for record in list(name_table.names):
            if record.nameID in (4, 6):
                name_table.names.remove(record)
        name_table.setName("Reyk Regular", 4, 3, 1, 0x409)
        name_table.setName("Reyk-Regular", 6, 3, 1, 0x409)
        # Only the default slant is named in STAT; italic styles are represented
        # by their fvar instances and the ital axis.
        stat = font["STAT"].table
        slnt_index = next((i for i, a in enumerate(stat.DesignAxisRecord.Axis) if a.AxisTag == "slnt"), None)
        ital_index = next((i for i, a in enumerate(stat.DesignAxisRecord.Axis) if a.AxisTag == "ital"), None)
        if slnt_index is not None:
            stat.AxisValueArray.AxisValue = [
                value for value in stat.AxisValueArray.AxisValue
                if value.AxisIndex not in {slnt_index, ital_index}
            ]
            stat.AxisValueCount = len(stat.AxisValueArray.AxisValue)
            default_id = name_table.addName("Default")
            from fontTools.ttLib.tables import otTables
            value = otTables.AxisValue()
            value.Format = 1
            value.AxisIndex = slnt_index
            value.Flags = 2
            value.ValueNameID = default_id
            value.Value = 0
            stat.AxisValueArray.AxisValue.append(value)
            stat.AxisValueCount = len(stat.AxisValueArray.AxisValue)
    font.save(path)
    font.close()
    print(f"Updated {path.name}")

for flavor, directory in WEB_DIRS.items():
    directory.mkdir(parents=True, exist_ok=True)
    for path in ttf_paths + variable_paths:
        font = TTFont(path, recalcTimestamp=False)
        font.flavor = flavor
        font.save(directory / f"{path.stem}.{flavor}")
        font.close()
    print(f"Wrote {flavor.upper()} fonts to {directory.relative_to(ROOT)}")

print(f"\nGoogle Fonts variable fonts: {ROMAN_PATH.relative_to(ROOT)}, {ITALIC_PATH.relative_to(ROOT)}")
print(f"Variable font with slant axis: {VARIABLE_PATH.relative_to(ROOT)}")
print(f"Static TTF instances: {TTF_DIR.relative_to(ROOT)}")
print(f"Static OTF instances: {OTF_DIR.relative_to(ROOT)}")
