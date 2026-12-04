#!/usr/bin/env bash
set -euo pipefail
set +x
# Build documents from the record. See medrec/build.py for options.
cd "$(dirname "$0")"
exec uv run python -m medrec.build "$@"
