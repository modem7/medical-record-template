"""Refresh the committed pdfs/ folder: one subfolder per audience.

Everything is built into a private temporary folder, never <root>/out.
pdfs/ is replaced only when every document and appointment sheet built.
Each professional's folder also holds omitted.txt.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path

from .appointments import _check_audience, build_appointment, list_appointments
from .build import REPO, build_one
from .model import PERSONAL, RecordError, load

# Audience keys whose pdfs/ folder has another name.
FOLDER_NAMES = {"additional": "test-results"}
# Written by build_one beside each professional's documents; copied too.
OMITTED = "omitted.txt"


def folder_for(audience: str) -> str:
    return FOLDER_NAMES.get(audience, audience)


def _invalid(errors: list[str]) -> int:
    print(f"Record is invalid ({len(errors)} problem(s)):", file=sys.stderr)
    for err in errors:
        print(f"  {err}", file=sys.stderr)
    return 2


def _replace(root: Path, files: dict[str, Path]) -> None:
    """Swap <root>/pdfs for a folder holding exactly `files` (relative name -> source)."""
    target = root / "pdfs"
    new = Path(tempfile.mkdtemp(prefix=".pdfs-new-", dir=root))
    old = None
    try:
        for rel, src in files.items():
            dest = new / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
        if target.exists():
            old = Path(tempfile.mkdtemp(prefix=".pdfs-old-", dir=root))
            old.rmdir()
            target.rename(old)
        new.rename(target)
    except BaseException:
        if old is not None and not target.exists():
            old.rename(target)
        shutil.rmtree(new, ignore_errors=True)
        raise
    if old is not None:
        shutil.rmtree(old)


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pdfs.sh",
                                description="Rebuild every PDF and refresh pdfs/, one folder per audience.")
    p.add_argument("--root", type=Path, default=REPO, help="data root (default: the repository)")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    root = args.root.resolve()
    today = date.today()

    # Check everything before rendering anything.
    try:
        record = load(root, today=today)
        appts = list_appointments(root)
    except RecordError as exc:
        return _invalid(exc.errors)
    for warning in record.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    targets = list(record.audiences) + [PERSONAL]
    errors = []
    for a in appts:
        try:
            _check_audience(record, a.audience)
        except KeyError as exc:
            errors.append(f"appointments/{a.folder.name}/prep.yaml: {exc.args[0]}")
    clash = [k for k, v in FOLDER_NAMES.items() if k in targets and v in targets]
    errors += [f"audiences {k!r} and {FOLDER_NAMES[k]!r} would share pdfs/{FOLDER_NAMES[k]}/"
               for k in clash]
    if errors:
        return _invalid(errors)

    files: dict[str, Path] = {}
    failed = []
    with tempfile.TemporaryDirectory(prefix="medrec-pdfs-") as tmp:
        out = Path(tmp)
        jobs = [(t, t, lambda t=t: build_one(record, t, out, True, today)) for t in targets]
        jobs += [(f"appointments/{a.folder.name}", a.audience,
                  lambda a=a: build_appointment(record, a.folder, out, pdf=True)) for a in appts]
        for name, audience, job in jobs:
            try:
                written = job()
            except Exception as exc:  # report every failure, not just the first
                failed.append(name)
                print(f"error: {name}: {exc}", file=sys.stderr)
                continue
            for path in written:
                # Keep each PDF and the list of what a document leaves out.
                if path.suffix != ".pdf" and path.name != OMITTED:
                    continue
                rel = f"{folder_for(audience)}/{path.name}"
                if rel in files:
                    failed.append(name)
                    print(f"error: {name}: two files would be pdfs/{rel}", file=sys.stderr)
                    continue
                files[rel] = path
        if failed:
            print(f"failed: {', '.join(failed)}; pdfs/ left unchanged", file=sys.stderr)
            return 1
        _replace(root, files)

    for rel in sorted(files):
        print(f"wrote pdfs/{rel}")
    folders = len({rel.split("/")[0] for rel in files})
    count = sum(rel.endswith(".pdf") for rel in files)
    print(f"{count} PDF(s) in {folders} folder(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
