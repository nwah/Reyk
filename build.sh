#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
uv sync --locked --python 3.12
uv run --locked python scripts/build_fonts.py
