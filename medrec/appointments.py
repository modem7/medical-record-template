"""Prepare appointments beforehand and keep a record afterwards.

outcome.md is written once as a template and never read by any build.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from .build import PageError, file_stem
from .dates import on_or_after, parse_date
from .model import PERSONAL, Record, RecordError, yaml_problem
from .pdf import check_blocks, write_pdf
from .render import html_from_blocks, markdown_from_blocks, text_from_blocks
from .view import visible

PREP_KEYS = ("date", "audience", "who", "updates", "questions", "bring")
LIST_KEYS = ("updates", "questions", "bring")
FULL_DATE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
OUTCOME_TEMPLATE = """# Outcome

Notes for yourself. This file is never copied into any document.

## What was said

## Decisions

## Actions
"""


@dataclass
class Appointment:
    folder: Path
    date: str
    audience: str
    who: str
    updates: list[str]
    questions: list[str]
    bring: list[str]


def full_date(value) -> str:
    """A complete YYYY-MM-DD date as text. Raises ValueError otherwise."""
    text = parse_date(value).text
    if not FULL_DATE.match(text):
        raise ValueError(f"appointment date must be a full date YYYY-MM-DD, not {text!r}")
    return text


def read_prep(folder: Path) -> Appointment:
    """Load and validate a folder's prep.yaml. Raises RecordError listing every problem."""
    folder = Path(folder)
    rel = f"appointments/{folder.name}/prep.yaml"
    path = folder / "prep.yaml"
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise RecordError([f"{rel}: file is missing"]) from None
    except yaml.YAMLError as exc:
        raise RecordError([f"{rel}: not valid YAML: {yaml_problem(exc)}"]) from None
    if not isinstance(raw, dict):
        raise RecordError([f"{rel}: top level must be a mapping"])
    errors = [f"{rel}: unknown field {k!r}" for k in raw if k not in PREP_KEYS]
    day = ""
    try:
        day = full_date(raw.get("date"))
    except ValueError as exc:
        errors.append(f"{rel}: date: {exc}")
    audience = raw.get("audience")
    if not isinstance(audience, str) or not audience:
        errors.append(f"{rel}: audience is required")
    lists = {}
    for key in LIST_KEYS:
        value = raw.get(key) or []
        if not isinstance(value, list):
            errors.append(f"{rel}: {key} must be a list")
            value = []
        lists[key] = [str(v) for v in value if v is not None and str(v).strip()]
    if errors:
        raise RecordError(errors)
    who = raw.get("who")
    return Appointment(folder, day, audience, "" if who is None else str(who),
                       lists["updates"], lists["questions"], lists["bring"])


def list_appointments(root: Path) -> list[Appointment]:
    """Every appointment under <root>/appointments, newest first."""
    base = Path(root) / "appointments"
    if not base.is_dir():
        return []
    found, errors = [], []
    for folder in sorted(p for p in base.iterdir() if p.is_dir()):
        try:
            found.append(read_prep(folder))
        except RecordError as exc:
            errors += exc.errors
    if errors:
        raise RecordError(errors)
    return sorted(found, key=lambda a: (a.date, a.folder.name), reverse=True)


def previous_appointment(root: Path, audience: str, day: str) -> Appointment | None:
    """The latest appointment with `audience` dated strictly before `day`."""
    for a in list_appointments(root):
        if a.audience == audience and a.date < day:
            return a
    return None


def updates_since(record: Record, audience: str, since: str) -> list[str]:
    """Medication and result changes on or after `since`, for entries `audience` may see.

    A partial date counts if any day it covers is on or after `since`.
    """
    start = parse_date(since)
    found = []

    def add(text, value):
        d = parse_date(value)
        if on_or_after(d, start):
            found.append((d.earliest, len(found), f"{text} ({d.text})"))

    for e in record.entries["medications"]:
        if not visible(e, audience):
            continue
        name = e.data.get("name", "")
        started = e.data.get("started")
        if started:
            add(f"Started {name}", started)
        for i, change in enumerate(e.data.get("changes") or []):
            # A first change that could fall on the start date records the starting dose.
            if i == 0 and started and _overlap(change["date"], started):
                continue
            add(f"Dose changed: {name} to {change.get('dose')}", change["date"])
        if e.data.get("stopped"):
            add(f"Stopped {name}", e.data["stopped"])
    for e in record.entries["results"]:
        if visible(e, audience) and e.data.get("status") == "received" and e.data.get("date"):
            # A result with detail shows its short summary, never the detail.
            # Keep "!" or "?"; drop a closing ".", ",", ";" or ":" before the date.
            what = (str(e.data.get("summary") or "").strip().rstrip(".,;: ") if e.data.get("detail")
                    else e.data.get("name", ""))
            add(f"Result received: {what}", e.data["date"])
    return [text for _, _, text in sorted(found)]


def _overlap(a: str, b: str) -> bool:
    """True if the two partial dates could be the same day."""
    pa, pb = parse_date(a), parse_date(b)
    return pa.earliest <= pb.latest and pb.earliest <= pa.latest


def _check_audience(record: Record, audience: str) -> None:
    """KeyError unless `audience` is one you can have an appointment with (not personal, not a results sheet)."""
    known = ", ".join(k for k, a in record.audiences.items() if not a.sheet)
    if audience in record.audiences and record.audiences[audience].sheet:
        raise KeyError(f"{audience!r} is a results sheet, not someone to see (use one of: {known})")
    if audience == PERSONAL or audience not in record.audiences:
        raise KeyError(f"unknown audience {audience!r} (use one of: {known})")


def new_appointment(record: Record, audience: str, date: str, who: str = "") -> Path:
    """Create appointments/<date>-<audience>/ with prep.yaml and outcome.md."""
    _check_audience(record, audience)
    day = full_date(date)
    folder = record.root / "appointments" / f"{day}-{audience}"
    if folder.exists():
        raise FileExistsError(f"{folder} already exists")
    prev = previous_appointment(record.root, audience, day)
    prep = {
        "date": day,
        "audience": audience,
        "who": who or "",
        "updates": updates_since(record, audience, prev.date) if prev else [],
        "questions": [],
        "bring": [],
    }
    text = yaml.safe_dump(prep, sort_keys=False, allow_unicode=True)
    folder.parent.mkdir(parents=True, exist_ok=True)
    folder.mkdir()
    (folder / "prep.yaml").write_text(text, encoding="utf-8")
    (folder / "outcome.md").write_text(OUTCOME_TEMPLATE, encoding="utf-8")
    return folder


def sheet_blocks(record: Record, appt: Appointment) -> list[tuple]:
    """The appointment sheet as render blocks."""
    meta = [("Name", record.name), ("Date of birth", record.dob)]
    if record.health_id:
        meta.append(record.health_id)
    meta.append(("With", appt.who or record.audiences[appt.audience].title))
    doc: list[tuple] = [("title", f"Appointment on {appt.date}"), ("meta", meta)]
    for heading, items in (("Updates since last time", appt.updates),
                           ("Questions", appt.questions),
                           ("Things to bring", appt.bring)):
        if items:
            doc += [("h2", heading), ("list", items)]
    return doc


def build_appointment(record: Record, folder: Path, out: Path, pdf: bool = True) -> list[Path]:
    """Write the sheet to <out>/appointments/<folder name>/. Reads prep.yaml only."""
    appt = read_prep(folder)
    _check_audience(record, appt.audience)
    doc = sheet_blocks(record, appt)
    target = Path(out) / "appointments" / Path(folder).name
    stem = f"{file_stem(record.name)}_{Path(folder).name}"
    target.mkdir(parents=True, exist_ok=True)
    pdf_path = target / f"{stem}.pdf"
    pdf_path.unlink(missing_ok=True)
    written = []
    for suffix, text in ((".md", markdown_from_blocks(doc)), (".txt", text_from_blocks(doc))):
        path = target / f"{stem}{suffix}"
        path.write_text(text, encoding="utf-8")
        written.append(path)
    if pdf:
        try:
            write_pdf(html_from_blocks(doc, doc[0][1]), pdf_path)
            errors, _ = check_blocks(pdf_path, doc, None)
        except BaseException:
            pdf_path.unlink(missing_ok=True)
            raise
        if errors:
            pdf_path.unlink(missing_ok=True)
            raise PageError(errors)
        written.append(pdf_path)
    return written
