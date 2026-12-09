"""Load and validate a record from its YAML files."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

from .dates import certainly_before, parse_date
from .options import load_options

SECTIONS = ("summary", "diagnoses", "how_i_work", "background", "symptoms", "actions",
            "medications", "therapies", "conditions", "results", "team", "documents")

PERSONAL = "personal"
ALL = "all"
RESERVED = (PERSONAL, ALL, "check")

COMMON = ("for", "private_note", "source")
DATE_FIELDS = ("date", "dob", "since", "started", "stopped", "raised", "due")

# section: (required, optional)
FIELDS = {
    "summary": (("text",), ()),
    "how_i_work": (("text",), ("choice",)),
    "background": (("title", "text"), ()),
    "diagnoses": (("name",), ("detail", "since")),
    "symptoms": (("area", "title"), ("detail", "impact", "since")),
    "actions": (("title", "owner", "status"), ("raised", "due", "detail")),
    "medications": (("name", "status"), ("brand", "class", "dose", "changes", "started", "stopped",
                                         "effect", "reason", "prescriber", "note")),
    "conditions": (("name", "status"), ("since", "detail")),
    "results": (("name", "status"), ("date", "due", "summary", "detail")),
    "therapies": (("name",), ("when", "outcome", "why")),
    "team": (("name", "role"), ("organisation", "since")),
    "documents": (("file", "date", "from", "type"), ()),
}
LIST_FIELDS = {("symptoms", "detail"), ("actions", "detail"), ("medications", "changes"),
               ("results", "detail")}

STATUSES = {
    "medications": ("current", "as_needed", "tapering", "paused", "planned", "tried", "ruled_out"),
    "actions": ("open", "unconfirmed", "done"),
    "conditions": ("active", "monitoring", "suspected", "resolved"),
    "results": ("pending", "received"),
}

# file: (sections it holds, extra top-level keys)
FILES = {
    "record/profile.yaml": (("summary", "diagnoses", "how_i_work", "background"),
                            ("name", "dob", "nhs_number", "health_id")),
    "record/symptoms.yaml": (("symptoms",), ()),
    "record/medications.yaml": (("medications",), ()),
    "record/actions.yaml": (("actions",), ()),
    "record/health.yaml": (("conditions", "results", "therapies"), ()),
    "record/team.yaml": (("team",), ()),
    "documents/index.yaml": (("documents",), ()),
}
ITEM_FILES = {"record/symptoms.yaml", "record/medications.yaml", "record/actions.yaml",
              "record/team.yaml", "documents/index.yaml"}
REQUIRED_FILES = tuple(FILES) + ("record/audiences.yaml",)
AUDIENCE_FIELDS = ("title", "why", "asks", "sections", "max_pages", "sheet")
AUDIENCE_REQUIRED = ("title", "why", "asks", "sections", "max_pages")
# A results sheet has no reason or asks of its own.
SHEET_OPTIONAL = ("why", "asks")
AUDIENCE_KEY = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
LABEL_FIELDS = ("title", "name", "text", "file")
HEALTH_ID_LABEL = "NHS number"


@dataclass
class Entry:
    section: str
    data: dict
    audiences: tuple[str, ...]
    marked: bool


@dataclass
class Audience:
    key: str
    title: str
    why: str
    asks: list[str]
    sections: list[str]
    max_pages: int
    sheet: bool = False


@dataclass
class Record:
    root: Path
    name: str
    dob: str
    health_id: tuple[str, str] | None
    entries: dict[str, list[Entry]]
    audiences: dict[str, Audience]
    warnings: list[str] = field(default_factory=list)


class RecordError(Exception):
    """All problems found in a record, each "file: entry: message"."""

    def __init__(self, errors: list[str]):
        self.errors = list(errors)
        super().__init__("\n".join(self.errors))


def label(data: dict) -> str:
    """Short name for an entry: the first of title, name, text, file."""
    for key in LABEL_FIELDS:
        if data.get(key):
            return str(data[key])
    return ""


def yaml_problem(exc: Exception) -> str:
    """Say in plain words what is wrong in a YAML file and on which line."""
    mark = getattr(exc, "problem_mark", None)
    raw = (getattr(exc, "problem", None) or "").lower()
    context = (getattr(exc, "context", None) or "").lower()
    hints = (
        ("mapping values are not allowed", "a colon is in the wrong place. Put the whole text in quotes if it contains a colon"),
        ("found character '\\t'", "a tab was used. Use spaces to indent"),
        ("expected ',' or ']'", "a list in square brackets is not closed or has a missing comma"),
        ("expected ',' or '}'", "a group in curly brackets is not closed or has a missing comma"),
        ("end of stream", "a quote or bracket was opened and never closed"),
        ("expected <block end>", "a line is indented differently from the lines around it"),
        ("could not find expected ':'", "a line is missing its colon, or is indented wrongly"),
        ("did not find expected key", "a line is indented differently from the lines around it"),
        ("did not find expected '-'", "a list item does not start with a dash and a space"),
        ("found duplicate key", "the same name is used twice"),
        ("found unexpected ':'", "a colon is in the wrong place. Put the whole text in quotes if it contains a colon"),
        ("found undefined alias", "a * or & mark is used. Put the text in quotes"),
        ("cannot start any token", "a character cannot start a value here. Put the text in quotes"),
    )
    what = next((h for key, h in hints if key in raw or key in context), "")
    where = f"line {mark.line + 1}, column {mark.column + 1}" if mark else "an unknown place"
    detail = getattr(exc, "problem", None) or str(exc)
    return f"{what}, near {where}" if what else f"{detail}, near {where}"


def _read_yaml(root: Path, rel: str, errors: list[str]) -> dict | None:
    path = root / rel
    if not path.exists():
        if rel in REQUIRED_FILES:
            errors.append(f"{rel}: file is missing")
        return None
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        errors.append(f"{rel}: not valid YAML: {yaml_problem(exc)}")
        return None
    if data is None:
        return {}
    if not isinstance(data, dict):
        errors.append(f"{rel}: top level must be a mapping")
        return None
    return data


def _date_text(value, where: str, key: str, errors: list[str]) -> str | None:
    try:
        return parse_date(value).text
    except ValueError as exc:
        errors.append(f"{where}: {key}: malformed date: {exc}")
        return None


def _check_for(value, where: str, key: str, known: set[str], errors: list[str]) -> tuple[str, ...] | None:
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        errors.append(f"{where}: {key} must be a list of audience names")
        return None
    bad = [v for v in value if v not in known and v not in (ALL, PERSONAL)]
    for v in bad:
        errors.append(f"{where}: unknown audience in {key}: {v!r}")
    return None if bad else tuple(value)


def _load_audiences(root: Path, errors: list[str]) -> dict[str, Audience]:
    rel = "record/audiences.yaml"
    raw = _read_yaml(root, rel, errors)
    if raw is None:
        return {}
    for key in raw:
        if key != "audiences":
            errors.append(f"{rel}: unknown top-level key {key!r}")
    items = raw.get("audiences") or {}
    if not isinstance(items, dict):
        errors.append(f"{rel}: audiences must be a mapping of key to settings")
        return {}
    out = {}
    for key, spec in items.items():
        where = f"{rel}: {key}"
        key = str(key)
        if key in RESERVED:
            errors.append(f"{where}: name {key!r} is reserved")
            continue
        if not AUDIENCE_KEY.match(key):
            errors.append(f"{where}: name must use lower-case letters, digits, '-' or '_'")
            continue
        if not isinstance(spec, dict):
            errors.append(f"{where}: settings must be a mapping")
            continue
        ok = True
        for f in spec:
            if f not in AUDIENCE_FIELDS:
                errors.append(f"{where}: unknown field {f!r}")
                ok = False
        sheet = spec.get("sheet", False)
        if not isinstance(sheet, bool):
            errors.append(f"{where}: sheet must be true or false")
            ok = False
            sheet = False
        for f in AUDIENCE_REQUIRED:
            if sheet and f in SHEET_OPTIONAL:
                continue
            if spec.get(f) in (None, "", []):
                errors.append(f"{where}: {f} is required")
                ok = False
        sections = spec.get("sections") or []
        if not isinstance(sections, list):
            errors.append(f"{where}: sections must be a list")
            ok = False
            sections = []
        for s in sections:
            if s not in SECTIONS:
                errors.append(f"{where}: unknown section {s!r}")
                ok = False
        asks = spec.get("asks") or []
        if not isinstance(asks, list):
            errors.append(f"{where}: asks must be a list")
            ok = False
        mp = spec.get("max_pages")
        if mp is not None and (isinstance(mp, bool) or not isinstance(mp, int) or mp < 1):
            errors.append(f"{where}: max_pages must be a whole number of 1 or more")
            ok = False
        if ok:
            out[key] = Audience(key, str(spec["title"]), str(spec.get("why") or ""),
                                [str(a) for a in asks], list(sections), int(mp), sheet)
    return out


def _load_entry(section: str, raw, where: str, default, known: set[str],
                errors: list[str]) -> Entry | None:
    if not isinstance(raw, dict):
        errors.append(f"{where}: entry must be a mapping")
        return None
    before = len(errors)
    choice_failed = False
    if section == "how_i_work" and "choice" in raw:
        raw, choice_failed = _resolve_choice(raw, where, errors)
    name = label(raw)
    if name:
        where = f"{where} ({name})"
    required, optional = FIELDS[section]
    allowed = set(required) | set(optional) | set(COMMON)
    data = {}
    for key, value in raw.items():
        if key not in allowed:
            errors.append(f"{where}: unknown field {key!r}")
            continue
        if key == "for":
            continue
        if key in DATE_FIELDS and value is not None:
            value = _date_text(value, where, key, errors)
        elif (section, key) in LIST_FIELDS and value is not None and not isinstance(value, list):
            errors.append(f"{where}: {key} must be a list")
            continue
        data[key] = value
    for key in required:
        if choice_failed and key == "text":
            continue  # the choice error already explains the missing text
        if raw.get(key) in (None, "", []):
            errors.append(f"{where}: {key} is required")
    if section in STATUSES and raw.get("status") not in (None, ""):
        if raw["status"] not in STATUSES[section]:
            errors.append(f"{where}: unknown status {raw['status']!r} "
                          f"(use one of {', '.join(STATUSES[section])})")
    if section == "medications":
        _check_medication(raw, data, where, errors)
    if section == "results":
        _check_result(raw, where, errors)
    if "for" in raw:
        own = _check_for(raw["for"], where, "for", known, errors)
        audiences, marked = (own or ()), True
    else:
        audiences, marked = (default or ()), bool(default)
    if len(errors) > before:
        return None
    return Entry(section, data, tuple(audiences), marked)


def _resolve_choice(raw: dict, where: str, errors: list[str]) -> tuple[dict, bool]:
    """Swap a how_i_work `choice` id for its ready-made sentence in `text`.

    Returns the entry without `choice`, and whether the choice was in error.
    A null choice counts as absent.
    """
    choice = raw["choice"]
    rest = {k: v for k, v in raw.items() if k != "choice"}
    if choice is None:
        return rest, False
    if raw.get("text") not in (None, ""):
        errors.append(f"{where}: give either text or choice, not both")
        return rest, True
    rest.pop("text", None)
    if not isinstance(choice, str) or not choice:
        errors.append(f"{where}: choice must be one ready-made id")
        return rest, True
    options = load_options()
    if choice not in options:
        errors.append(f"{where}: unknown choice {choice!r} (use one of {', '.join(options)})")
        return rest, True
    return {"text": options[choice], **rest}, False


def _check_medication(raw: dict, data: dict, where: str, errors: list[str]) -> None:
    if raw.get("status") in ("current", "as_needed") and raw.get("stopped") is not None:
        errors.append(f"{where}: a {raw['status']} medication cannot have a stopped date")
    started, stopped = data.get("started"), data.get("stopped")
    if started and stopped and certainly_before(parse_date(stopped), parse_date(started)):
        errors.append(f"{where}: stopped {stopped} is earlier than started {started}")
    changes = raw.get("changes")
    if not isinstance(changes, list):
        return
    clean = []
    for i, change in enumerate(changes):
        cw = f"{where}: changes[{i}]"
        if not isinstance(change, dict):
            errors.append(f"{cw}: must have date and dose")
            continue
        for key in change:
            if key not in ("date", "dose"):
                errors.append(f"{cw}: unknown field {key!r}")
        for key in ("date", "dose"):
            if change.get(key) in (None, ""):
                errors.append(f"{cw}: {key} is required")
        item = dict(change)
        if change.get("date") is not None:
            item["date"] = _date_text(change["date"], f"{where}: changes[{i}]", "date", errors)
        clean.append(item)
    data["changes"] = clean


def _check_result(raw: dict, where: str, errors: list[str]) -> None:
    """detail is a list of text lines, and needs a summary to stand in for it."""
    detail = raw.get("detail")
    if not isinstance(detail, list):
        return  # absent, or already reported as not a list
    if not detail:
        errors.append(f"{where}: detail must list at least one line, or be left out")
        return
    for i, line in enumerate(detail):
        if not isinstance(line, str) or not line.strip():
            errors.append(f"{where}: detail[{i}] must be a non-empty line of text "
                          f"(put each line in double quotes), not {line!r}")
    if raw.get("summary") in (None, ""):
        errors.append(f"{where}: a result with detail needs a summary (the short line other documents show)")


def _check_stray_files(root: Path, errors: list[str]) -> None:
    """Any YAML file the loader would not read is an error, so a misnamed file is never ignored."""
    known = set(REQUIRED_FILES)
    candidates = []
    if (root / "record").is_dir():
        candidates += [p for p in (root / "record").rglob("*") if p.suffix in (".yaml", ".yml")]
    if (root / "documents").is_dir():
        candidates += list((root / "documents").glob("index*"))
    for path in sorted(set(candidates)):
        rel = path.relative_to(root).as_posix()
        if path.is_file() and rel not in known:
            errors.append(f"{rel}: not a known data file (expected one of: {', '.join(sorted(known))})")


def _warn_overdue(entries: dict[str, list[Entry]], today: date, warnings: list[str]) -> None:
    checks = (("results", ("pending",), "pending result"),
              ("actions", ("open", "unconfirmed"), "action"))
    for section, statuses, what in checks:
        for e in entries[section]:
            due = e.data.get("due")
            if e.data.get("status") in statuses and due and parse_date(due).latest < today:
                warnings.append(f"{section}: {label(e.data)}: {what} past its due date {due}")


def _text(value) -> str:
    return "" if value is None else str(value).strip()


def _health_id(raw: dict, rel: str, errors: list[str]) -> tuple[str, str] | None:
    """(label, number) from health_id, or from nhs_number with the label "NHS number"."""
    if "nhs_number" in raw and "health_id" in raw:
        errors.append(f"{rel}: use one of nhs_number or health_id, not both")
        return None
    nhs = _text(raw.get("nhs_number"))
    if nhs:
        return (HEALTH_ID_LABEL, nhs)
    value = raw.get("health_id")
    if value is None:
        return None
    if not isinstance(value, dict):
        errors.append(f"{rel}: health_id must be a mapping with number and an optional label")
        return None
    ok = True
    for key in value:
        if key not in ("label", "number"):
            errors.append(f"{rel}: health_id: unknown field {key!r}")
            ok = False
    number = value.get("number")
    if number is not None and not isinstance(number, str):
        errors.append(f"{rel}: health_id: number must be text; put it in double quotes")
        ok = False
    elif not _one_line(number):
        errors.append(f"{rel}: health_id: number is required")
        ok = False
    text = value.get("label")
    if text is not None and not isinstance(text, str):
        errors.append(f"{rel}: health_id: label must be text; put it in double quotes")
        ok = False
    if not ok:
        return None
    return (_one_line(text) or HEALTH_ID_LABEL, _one_line(number))


def _one_line(value: str | None) -> str:
    """Text with every run of whitespace, newlines included, collapsed to one space."""
    return " ".join(value.split()) if value else ""


def load(root: Path, today: date | None = None) -> Record:
    """Load and validate the record under `root`. Raises RecordError listing every problem."""
    root = Path(root)
    today = today or date.today()
    errors: list[str] = []
    audiences = _load_audiences(root, errors)
    known = set(audiences)
    # Audiences that failed validation still count as known, so they are not reported twice.
    raw_aud = (_read_yaml(root, "record/audiences.yaml", []) or {}).get("audiences")
    if isinstance(raw_aud, dict):
        known |= {str(k) for k in raw_aud if str(k) not in RESERVED}

    entries: dict[str, list[Entry]] = {s: [] for s in SECTIONS}
    name = dob = ""
    health_id = None
    for rel, (sections, extra) in FILES.items():
        raw = _read_yaml(root, rel, errors)
        if raw is None:
            continue
        expected = set(extra) | {"default_for"} | (
            {"items"} if rel in ITEM_FILES else set(sections))
        for key in raw:
            if key not in expected:
                errors.append(f"{rel}: unknown top-level key {key!r}")
        default = ()
        if "default_for" in raw:
            default = _check_for(raw["default_for"], rel, "default_for", known, errors) or ()
        for section in sections:
            key = "items" if rel in ITEM_FILES else section
            items = raw.get(key) or []
            if not isinstance(items, list):
                errors.append(f"{rel}: {key} must be a list")
                continue
            for i, item in enumerate(items):
                entry = _load_entry(section, item, f"{rel}: {key}[{i}]", default, known, errors)
                if entry:
                    entries[section].append(entry)
        if rel == "record/profile.yaml":
            for key in ("name", "dob"):
                if raw.get(key) in (None, ""):
                    errors.append(f"{rel}: {key} is required")
            name = str(raw.get("name") or "")
            if raw.get("dob") is not None:
                dob = _date_text(raw["dob"], rel, "dob", errors) or ""
            health_id = _health_id(raw, rel, errors)

    for e in entries["documents"]:
        f = e.data.get("file")
        if f and not (root / "documents" / str(f)).is_file():
            errors.append(f"documents/index.yaml: {f}: file does not exist in documents/")

    _check_stray_files(root, errors)
    if errors:
        raise RecordError(errors)
    warnings: list[str] = []
    _warn_overdue(entries, today, warnings)
    return Record(root, name, dob, health_id, entries, audiences, warnings)
