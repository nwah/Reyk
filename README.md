# Reyk

![Reyk specimen showing the family name and city names in nine weights, Thin to Black](documentation/specimen.png)

> **Preparation status:** This is a Google Fonts contribution scaffold. It is not ready to submit. Source scope, build process, supported styles, and technical QA still need review.

Reyk is a typeface family by Noah Burney. Large x-height makes it suitable for use at small sizes, but with enough character to be interesting at display sizes.

## Minisite

For an interactive demo and to see the full set of glyphs, visit the [Reyk minisite](https://noahburney.xyz/reyk).

## Repository layout

- `sources/` currently contains one editable Glyphs source (`Reyk.glyphs`) and kerning notes. The other source files have been removed from this contribution folder.
- `fonts/ttf/` and `fonts/otf/` contain the static fonts, `fonts/variable/` the variable fonts, and `fonts/woff/` and `fonts/woff2/` web versions of all the TTFs.
- `scripts/audit_sources.py` performs a read-only inventory and consistency audit.
- `documentation/` is reserved for specimens, process notes, and asset credits.
- `minisite/` contains the demo site. Its `Reyk-VF.woff2` is a copy of `fonts/woff2/Reyk[slnt,wght].woff2`; update it after rebuilding the fonts.

## Source selection and build

There is one Glyphs source, `Reyk.glyphs`, with family name `Reyk`. Confirm the intended style set and export configuration before building release binaries.

Build the named static TTFs and OTFs and the variable TTFs with:

```sh
./build.sh
```

The build uses `uv.lock` with Python 3.12 and pinned Fontmake dependencies. It writes the Google Fonts variable pair (`Reyk[wght].ttf` and `Reyk-Italic[wght].ttf`) and a single variable font with weight and slant axes (`Reyk[slnt,wght].ttf`, not part of the Google Fonts submission) to `fonts/variable/`, and static instances to `fonts/ttf/` and `fonts/otf/`. WOFF and WOFF2 versions of every static and variable TTF go to `fonts/woff/` and `fonts/woff2/`. `uv sync --locked` installs exactly the locked dependency graph; update the lock intentionally when changing build tools.

## Release zip

After building the fonts, package them with the license as `dist/Reyk-<version>.zip` with:

```sh
./scripts/build_release.sh
```

It stops if the built fonts do not match the version in `sources/Reyk.glyphs`.

## Specimen image

After building the fonts, render `documentation/specimen.typ` to `documentation/specimen.png` (2048 × 1024) with:

```sh
uv run --locked python scripts/build_specimen.py
```

## Technical evaluation

Run the source audit from this repository:

```sh
python3 scripts/audit_sources.py
```

It is read-only and exits nonzero when it finds blockers. After building, run the current Google Fonts profile checks with Fontspector on the two variable fonts to be submitted:

```sh
fontspector --profile googlefonts 'fonts/variable/Reyk[wght].ttf' 'fonts/variable/Reyk-Italic[wght].ttf'
```

Review every FAIL and WARN. Run a fresh build after fixing issues and retain the resulting report in `qa/`. Fontspector checks compiled-font technical criteria; it does not establish legal permission or design quality.

Coverage must be checked against the current Google Fonts glyph sets, including Latin Core if the family targets Latin languages. Also review variable/static family naming, vertical metrics, OpenType features, and specimen proofing against the Google Fonts guide.

## Current build status

The build currently produces 18 static TTFs, 18 static OTFs, the Google Fonts variable pair, and one variable TTF with a slant axis. The Google Fonts profile run of 2026-12-19 (Fontspector 1.9.3, network checks skipped) on the Google Fonts pair reports no FAILs, 27 WARNs, no FATALs, and no tool errors.

## Remaining readiness work

- Review the Fontspector WARNs, beginning with glyph coverage and outline issues.
- Review Google Fonts naming, metadata, glyph coverage, vertical metrics, and outlines.
- Add a project description, specimen image, build instructions, and release/version history.

## AI Disclosure

AI usage has been limited to setting up post-production scripts and quality checks. No AI was used in the design or drawing of this typeface.

## Credits

- Noah Burney — designer. Contact: noah.burney@gmail.com

## License

The font software is licensed under the SIL Open Font License 1.1. No Reserved Font Name is declared. The matching license and metadata are in `OFL.txt` and `sources/Reyk.glyphs`.
