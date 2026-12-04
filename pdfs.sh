#!/usr/bin/env bash
set -euo pipefail
set +x
# Rebuild every PDF and refresh pdfs/. See medrec/pdfs.py for options.
cd "$(dirname "$0")"
exec uv run python -m medrec.pdfs "$@"
