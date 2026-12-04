"""Filter a record into what one audience may see. The only place visibility is decided."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .model import ALL, PERSONAL, SECTIONS, Entry, Record, label

PERSONAL_TITLE = "Personal record"
OWN_UPDATE = "My update"

# Marks set on a result's copy in a professional view that is not a results sheet.
# The loader rejects unknown fields, so a leading "_" never clashes with record data.
HAD_DETAIL = "_had_detail"  # the result's detail was removed here
DETAILS_AVAILABLE = "_details_available"  # a results sheet holds that detail


@dataclass
class View:
    audience: str
    title: str
    why: str
    asks: list[str]
    name: str
    dob: str
    health_id: tuple[str, str] | None
    prepared: date
    sections: list[tuple[str, list[dict]]]
    notes: list[tuple[str, str]]
    max_pages: int | None
    sheet: bool = False


@dataclass
class Omission:
    section: str
    label: str
    reason: str


# One-page summary: what it lists, and which fields each listed entry keeps.
SUMMARY_MED_STATUSES = ("current", "as_needed", "tapering", "paused", "planned")
SUMMARY_FIELDS = {
    "summary": ("text",),
    "medications": ("name", "brand", "dose", "note", "status"),
    "actions": ("title", "status", "owner", "due"),
}


@dataclass
class Summary:
    """The one-page summary: a narrowed View plus counts of what it leaves out.

    sections: summary, medications, actions, in that order, only those the view has.
    left_out: (section, count) for every other section of the view, in view order.
    not_listed_medications: medications in the view that are tried or ruled out.
    more_detail: a listed entry has a non-empty field the summary drops.
    """
    audience: str
    title: str
    why: str
    asks: list[str]
    name: str
    dob: str
    health_id: tuple[str, str] | None
    prepared: date
    sections: list[tuple[str, list[dict]]]
    left_out: list[tuple[str, int]]
    not_listed_medications: int
    more_detail: bool


def visible(entry: Entry, audience: str) -> bool:
    """Whether `audience` may see `entry`."""
    if audience == PERSONAL:
        return True
    return ALL in entry.audiences or audience in entry.audiences


def _hidden_field(key: str, value) -> bool:
    """Fields professional documents never get: private notes, and a source that is the owner's own update."""
    if key == "private_note":
        return True
    return key == "source" and str(value).strip().casefold().startswith(OWN_UPDATE.casefold())


def _ordered(sections: list[str]) -> list[str]:
    if "summary" in sections:
        return ["summary"] + [s for s in sections if s != "summary"]
    return list(sections)


def _read_notes(record: Record) -> list[tuple[str, str]]:
    folder = record.root / "notes"
    if not folder.is_dir():
        return []
    return [(p.name, p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.md"))]


def make_view(record: Record, audience: str, today: date) -> View:
    """Build the filtered view for `audience`. KeyError if the audience is unknown."""
    if audience == PERSONAL:
        sections = [(s, [dict(e.data) for e in record.entries[s]]) for s in SECTIONS]
        return View(PERSONAL, PERSONAL_TITLE, "", [], record.name, record.dob, record.health_id,
                    today, [(s, items) for s, items in sections if items], _read_notes(record), None)
    aud = record.audiences[audience]
    sheets = [a.key for a in record.audiences.values() if a.sheet and "results" in a.sections]
    sections = []
    for s in _ordered(aud.sections):
        items = []
        for e in record.entries[s]:
            if not visible(e, audience):
                continue
            if s == "actions" and e.data.get("status") == "done":
                continue
            item = {k: v for k, v in e.data.items() if not _hidden_field(k, v)}
            # Only a results sheet (or personal) gets the detail; others get the short line.
            if s == "results" and not aud.sheet and item.pop("detail", None):
                item[HAD_DETAIL] = True
                item[DETAILS_AVAILABLE] = any(visible(e, k) for k in sheets)
            items.append(item)
        if items:
            sections.append((s, items))
    return View(audience, aud.title, aud.why, list(aud.asks), record.name, record.dob,
                record.health_id, today, sections, [], aud.max_pages, aud.sheet)


def _filled(value) -> bool:
    if isinstance(value, (list, tuple, dict)):
        return any(_filled(v) for v in (value.values() if isinstance(value, dict) else value))
    return value is not None and str(value).strip() != ""


def has_summary(view: View) -> bool:
    """Whether `view` gets a one-page summary: not personal, not a results sheet,
    and not already limited to one page by max_pages."""
    return view.audience != PERSONAL and not view.sheet and view.max_pages != 1


def make_summary(view: View) -> Summary:
    """Select the one-page summary from `view`, an audience's already filtered view.

    Takes only the view, so it can show or count nothing the full document lacks.
    ValueError for a view without a summary (see has_summary).
    """
    if not has_summary(view):
        raise ValueError(f"{view.audience}: no one-page summary for personal, a results sheet "
                         "or a max_pages 1 document")
    have = dict(view.sections)
    sections, more = [], False
    for s, keep in SUMMARY_FIELDS.items():
        items = have.get(s) or []
        if s == "medications":
            items = [i for i in items if i.get("status") in SUMMARY_MED_STATUSES]
        for i in items:
            more = more or any(_filled(v) for k, v in i.items() if k not in keep)
        picked = [{k: i[k] for k in keep if k in i} for i in items]
        if picked:
            sections.append((s, picked))
    left_out = [(s, len(items)) for s, items in view.sections if s not in SUMMARY_FIELDS and items]
    meds = sum(i.get("status") not in SUMMARY_MED_STATUSES for i in have.get("medications") or [])
    return Summary(view.audience, view.title, view.why, list(view.asks), view.name, view.dob,
                   view.health_id, view.prepared, sections, left_out, meds, more)


def omissions(record: Record, audience: str) -> list[Omission]:
    """Every entry left out of `audience`'s document, with the reason. Empty for personal."""
    if audience == PERSONAL:
        return []
    aud = record.audiences[audience]
    out = []
    for s in SECTIONS:
        for e in record.entries[s]:
            if not visible(e, audience):
                reason = "hidden" if e.marked else "unmarked"
            elif s not in aud.sections:
                reason = "section not in this document"
            elif s == "actions" and e.data.get("status") == "done":
                reason = "done"
            else:
                continue
            out.append(Omission(s, label(e.data), reason))
    return out
