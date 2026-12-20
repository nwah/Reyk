#!/usr/bin/env bash
# Package the built fonts and the license as dist/Reyk-<version>.zip.
# Run ./build.sh first: this script packages the fonts in fonts/ as they are.
set -euo pipefail

cd "$(dirname "$0")/.."

# Take the version from the fonts, and stop if they disagree with each other
# or with the source, which means fonts/ needs a rebuild.
version="$(uv run --locked --python 3.12 python - <<'PY'
import re
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

source = Path("sources/Reyk.glyphs").read_text(encoding="utf-8")
major = re.search(r"^versionMajor = (\d+);", source, re.M)
minor = re.search(r"^versionMinor = (\d+);", source, re.M)
if not major or not minor:
    sys.exit("error: no version found in sources/Reyk.glyphs")
expected = f"{int(major[1])}.{int(minor[1]):03d}"

for folder in ("ttf", "otf", "variable", "woff", "woff2"):
    fonts = sorted(Path("fonts", folder).glob("Reyk*." + ("ttf" if folder == "variable" else folder)))
    if not fonts:
        sys.exit(f"error: no fonts in fonts/{folder}; run ./build.sh")
    for path in fonts:
        name = TTFont(path)["name"].getDebugName(5) or ""
        match = re.match(r"Version (\d+\.\d+)", name)
        if not match or match[1] != expected:
            sys.exit(f"error: {path} has {name!r}, but the source is {expected}; run ./build.sh")
print(expected)
PY
)"

release="Reyk-$version"
staging="$(mktemp -d)"
trap 'rm -rf "$staging"' EXIT

mkdir -p "$staging/$release" dist
cp OFL.txt "$staging/$release/"
for folder in ttf otf variable woff woff2; do
  extension="$folder"
  if [ "$folder" = variable ]; then extension=ttf; fi
  mkdir "$staging/$release/$folder"
  cp fonts/"$folder"/Reyk*."$extension" "$staging/$release/$folder/"
done

# Build the zip in the staging folder so a failure leaves any old zip alone.
(cd "$staging" && zip -qrX "$release.zip" "$release")
mv -f "$staging/$release.zip" "dist/$release.zip"
echo "Wrote dist/$release.zip"
