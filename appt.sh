#!/usr/bin/env bash
set -euo pipefail
set +x
# Prepare and record appointments. See medrec/appt.py for options.
cd "$(dirname "$0")"
exec uv run python -m medrec.appt "$@"
