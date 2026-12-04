"""Appointment command: new, list, build."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .appointments import build_appointment, list_appointments, new_appointment
from .build import REPO
from .model import RecordError, load


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="appt.sh", description="Prepare and record appointments.")
    p.add_argument("--root", type=Path, default=REPO, help="data root (default: the repository)")
    sub = p.add_subparsers(dest="command", required=True)
    new = sub.add_parser("new", help="create an appointment folder")
    new.add_argument("--with", dest="audience", required=True, help="audience key")
    new.add_argument("--date", required=True, help="YYYY-MM-DD")
    new.add_argument("--who", default="", help="who the appointment is with")
    sub.add_parser("list", help="list appointments, newest first")
    b = sub.add_parser("build", help="write the sheet to take")
    b.add_argument("folder", help="folder name under appointments/, or a path")
    b.add_argument("--out", type=Path, help="output folder (default: <root>/out)")
    b.add_argument("--no-pdf", action="store_true", help="skip the PDF")
    return p


def _folder(root: Path, arg: str) -> Path:
    p = Path(arg)
    if p.is_absolute():
        return p
    if (root / p).is_dir():
        return root / p
    return root / "appointments" / p.name


def _errors(exc: RecordError) -> int:
    print(f"Record is invalid ({len(exc.errors)} problem(s)):", file=sys.stderr)
    for err in exc.errors:
        print(f"  {err}", file=sys.stderr)
    return 2


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    root = args.root.resolve()
    try:
        if args.command == "list":
            for a in list_appointments(root):
                print(f"{a.date}  {a.audience:<16} {a.who or '-':<20} appointments/{a.folder.name}")
            return 0
        record = load(root)
        for warning in record.warnings:
            print(f"warning: {warning}", file=sys.stderr)
        if args.command == "new":
            folder = new_appointment(record, args.audience, args.date, args.who)
            print(f"created {folder}")
            print("Edit prep.yaml before the appointment and outcome.md after it.")
            return 0
        folder = _folder(root, args.folder)
        out = (args.out or root / "out").resolve()
        for path in build_appointment(record, folder, out, pdf=not args.no_pdf):
            print(f"wrote {path}")
        return 0
    except RecordError as exc:
        return _errors(exc)
    except KeyError as exc:
        print(f"error: {exc.args[0]}", file=sys.stderr)
        return 2
    except (ValueError, FileExistsError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # rendering failures
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
