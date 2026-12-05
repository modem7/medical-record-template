#!/usr/bin/env bash
set -euo pipefail
set +x
# Makes the documentation screenshots in docs/images/ from the invented example.
# Run from the root of the repo: ./scripts/screenshots.sh
# Needs uv, Playwright's Chromium and pdftoppm (poppler).
# Works with macOS bash 3.2 and BSD tools.

# Never build a real record.
if [ -e record ] || [ -L record ]; then
  echo "error: this folder has a record/ folder. Run this only in a copy with no real record." >&2
  exit 1
fi
if [ ! -f build.sh ] || [ ! -d examples/robin-sample ]; then
  echo "error: run this from the repo root. build.sh or examples/robin-sample is missing." >&2
  exit 1
fi
for tool in uv pdftoppm; do
  command -v "${tool}" >/dev/null 2>&1 || {
    echo "error: ${tool} not found. pdftoppm comes with poppler." >&2
    exit 1
  }
done

EXAMPLE="examples/robin-sample"
DPI=110
IMAGES="docs/images"
TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT
OUT="${TMP}/out"

# build AUDIENCE: build one audience into the temp folder.
build() {
  local log="${TMP}/build-$1.log"
  if ! ./build.sh --root "${EXAMPLE}" --out "${OUT}" "$1" >"${log}" 2>&1; then
    cat "${log}" >&2
    echo "error: the build failed for $1." >&2
    exit 1
  fi
}

# find_pdf AUDIENCE SUFFIX: print the one PDF that ends in SUFFIX.
find_pdf() {
  local match="" count=0 f
  for f in "${OUT}/$1/"*"$2"; do
    [ -f "${f}" ] || continue
    match="${f}"
    count=$((count + 1))
  done
  if [ "${count}" -ne 1 ]; then
    echo "error: expected one PDF ending in $2 for $1, found ${count}." >&2
    exit 1
  fi
  echo "${match}"
}

# shot PDF NAME: page 1 to docs/images/NAME.png.
shot() {
  pdftoppm -png -r "${DPI}" -f 1 -l 1 -singlefile "$1" "${IMAGES}/$2"
  echo "wrote ${IMAGES}/$2.png"
}

build communication
build gp

comm_pdf="$(find_pdf communication _communication.pdf)"
gp_pdf="$(find_pdf gp _gp.pdf)"
summary_pdf="$(find_pdf gp _gp_summary.pdf)"

mkdir -p "${IMAGES}"
shot "${comm_pdf}" communication-sheet
shot "${gp_pdf}" gp-page1
shot "${summary_pdf}" gp-summary
