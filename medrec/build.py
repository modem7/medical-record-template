"""Build command: write each audience's documents from the record."""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

from .model import PERSONAL, RESERVED, Record, RecordError, load
from .pdf import check_pages, page_count, write_pdf
from .render import (omitted_text, summary_to_html, summary_to_markdown, summary_to_text, to_html,
                     to_markdown, to_text)
from .view import has_summary, make_summary, make_view, omissions

REPO = Path(__file__).resolve().parent.parent


def file_stem(name: str) -> str:
    """'Sam Example' -> 'Sam_Example', keeping only safe characters."""
    stem = re.sub(r"\s+", "_", name.strip())
    return re.sub(r"[^A-Za-z0-9_-]", "", stem) or "record"


def build_one(record: Record, audience: str, out: Path, pdf: bool, today: date,
              written: list[Path] | None = None) -> list[Path]:
    """Write one audience's files. Returns the paths written.

    Each path is also appended to `written` as soon as it lands, so a caller
    can report what was written even when a later step fails.
    """
    written = [] if written is None else written
    folder = out / audience
    stem = f"{file_stem(record.name)}_{audience}"
    pdf_path = folder / f"{stem}.pdf"
    summary_paths = {s: folder / f"{stem}_summary{s}" for s in (".pdf", ".md", ".txt")}
    # Never leave a PDF or summary from an earlier run beside fresh files.
    pdf_path.unlink(missing_ok=True)
    for path in summary_paths.values():
        path.unlink(missing_ok=True)
    view = make_view(record, audience, today)
    md, txt = to_markdown(view), to_text(view)
    folder.mkdir(parents=True, exist_ok=True)
    for suffix, text in ((".md", md), (".txt", txt)):
        path = folder / f"{stem}{suffix}"
        path.write_text(text, encoding="utf-8")
        written.append(path)
    if audience != PERSONAL:
        path = folder / "omitted.txt"
        path.write_text(omitted_text(omissions(record, audience)), encoding="utf-8")
        written.append(path)
    if pdf:
        try:
            write_pdf(to_html(view), pdf_path)
            errors, warnings = check_pages(pdf_path, view)
        except BaseException:
            pdf_path.unlink(missing_ok=True)
            raise
        for warning in warnings:
            print(f"warning: {warning}", file=sys.stderr)
        if errors:
            pdf_path.unlink(missing_ok=True)
            raise PageError(errors)
        written.append(pdf_path)
    if has_summary(view):
        _build_summary(make_summary(view), summary_paths, pdf, written)
    return written


def _build_summary(summary, paths: dict[str, Path], pdf: bool, written: list[Path]) -> None:
    """Write the one-page summary; only called once the full document has passed."""
    for suffix, text in ((".md", summary_to_markdown(summary)), (".txt", summary_to_text(summary))):
        paths[suffix].write_text(text, encoding="utf-8")
        written.append(paths[suffix])
    if not pdf:
        return
    path = paths[".pdf"]
    try:
        write_pdf(summary_to_html(summary), path)
        pages = page_count(path)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    if pages > 1:
        path.unlink(missing_ok=True)
        raise SummaryTooLong(path.name, pages)
    written.append(path)


class PageError(Exception):
    """A PDF broke a page in the wrong place."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


class SummaryTooLong(Exception):
    """The one-page summary PDF ran over one page."""

    def __init__(self, name: str, pages: int):
        self.pages = pages
        super().__init__(f"{name}: the one-page summary runs to {pages} pages, so it was not kept; "
                         "shorten the summary lines, asks or medication notes")


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="build.sh", description="Build documents from the record.")
    p.add_argument("--root", type=Path, default=REPO, help="data root (default: the repository)")
    p.add_argument("--out", type=Path, help="output folder (default: <root>/out)")
    p.add_argument("--no-pdf", action="store_true", help="skip the PDF")
    p.add_argument("target", help="an audience, 'personal', 'all' or 'check'")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    root = args.root.resolve()
    out = (args.out or root / "out").resolve()
    today = date.today()
    try:
        record = load(root, today=today)
    except RecordError as exc:
        print(f"Record is invalid ({len(exc.errors)} problem(s)):", file=sys.stderr)
        for err in exc.errors:
            print(f"  {err}", file=sys.stderr)
        return 2
    for warning in record.warnings:
        print(f"warning: {warning}", file=sys.stderr)

    if args.target == "check":
        print("Record is valid.")
        return 0
    if args.target == "all":
        targets = list(record.audiences) + [PERSONAL]
    elif args.target == PERSONAL or args.target in record.audiences:
        targets = [args.target]
    else:
        known = ", ".join(list(record.audiences) + list(RESERVED))
        print(f"unknown audience {args.target!r} (use one of: {known})", file=sys.stderr)
        return 2

    if any(t != PERSONAL for t in targets):
        unmarked = sum(not e.marked for es in record.entries.values() for e in es)
        print(f"{unmarked} item(s) never marked for any audience (see omitted.txt)")

    failed = []
    for target in targets:
        written: list[Path] = []
        error = None
        try:
            build_one(record, target, out, not args.no_pdf, today, written)
        except Exception as exc:  # one audience failing must not stop the others
            error = exc
        # Report what landed, even if a later step for this audience failed.
        for path in written:
            print(f"wrote {path}", flush=True)
        if error is not None:
            failed.append(target)
            print(f"error: {target}: {error}", file=sys.stderr)
    if failed:
        print(f"failed: {', '.join(failed)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
