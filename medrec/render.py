"""Render a filtered View or its Summary. Renderers never receive the Record."""

from __future__ import annotations

import html as _html

from .dates import parse_date
from .model import PERSONAL
from .view import DETAILS_AVAILABLE, HAD_DETAIL, Omission, Summary, View

HEADINGS = {
    "summary": "Summary",
    "diagnoses": "Diagnoses",
    "how_i_work": "How I work best",
    "background": "Background",
    "symptoms": "Symptoms",
    "actions": "Things to chase",
    "medications": "Medications",
    "therapies": "Therapies tried",
    "conditions": "Conditions",
    "results": "Results",
    "team": "Care team",
    "documents": "Supporting documents",
}
MED_GROUPS = (("current", "Current"), ("as_needed", "As needed"), ("tapering", "Tapering"),
              ("paused", "Paused"), ("planned", "Planned"), ("tried", "Tried"),
              ("ruled_out", "Ruled out"))
REASONS = (("unmarked", "Never marked for any audience"),
           ("hidden", "Hidden on purpose (for set without this audience)"),
           ("section not in this document", "Section not in this document"),
           ("done", "Done"))


def _s(value) -> str:
    """Text for a value; empty values give ''."""
    if value is None:
        return ""
    return str(value).strip()


def _join(*parts, sep=", ") -> str:
    return sep.join(p for p in (_s(x) for x in parts) if p)


def _field(name: str, value) -> list[str]:
    v = _s(value)
    return [f"{name}: {v}"] if v else []


def _with_source(text: str, item: dict) -> str:
    src = _s(item.get("source"))
    return f"{text} (Source: {src})" if src else text


def _details(value) -> list[str]:
    if isinstance(value, list):
        return [s for s in (_s(v) for v in value) if s]
    v = _s(value)
    return [v] if v else []


def _private(item: dict, personal: bool) -> list[str]:
    """Private notes reach the personal document only."""
    return _field("Private note", item.get("private_note")) if personal else []


def _since(item: dict) -> str:
    s = _s(item.get("since"))
    return f"since {s}" if s else ""


MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December")
DETAILS_NOTE = "Details available."


def _month_year(value) -> str:
    """'2026-08-24' or '2026-08' -> 'August 2026'; '2026' -> '2026'."""
    text = _s(value)
    try:
        d = parse_date(text)
    except ValueError:
        return text
    return d.text if len(d.text) == 4 else f"{MONTHS[d.earliest.month - 1]} {d.earliest.year}"


def _day_month_year(value) -> str:
    """'2027-01-15' -> '15 January 2027'; partial dates as _month_year."""
    text = _s(value)
    try:
        d = parse_date(text)
    except ValueError:
        return text
    if len(d.text) == 10:
        return f"{d.earliest.day} {MONTHS[d.earliest.month - 1]} {d.earliest.year}"
    return _month_year(text)


def _short_result(item: dict) -> str:
    """One line for a result whose detail lives on the results sheet, e.g.
    'Example blood tests done, latest April 2026. Details available.'"""
    g = item.get
    extra = ""
    if _s(g("date")):
        extra = f"latest {_month_year(g('date'))}"
    if g("status") == "pending":
        due = f"due {_day_month_year(g('due'))}" if _s(g("due")) else ""
        extra = _join(extra, f"({_join('pending', due)})" if extra else _join("pending", due), sep=" ")
    summary = _s(g("summary"))
    if not extra:
        line = _sentence(summary)
    elif summary and summary[-1] in "!?":
        line = f"{summary} {extra[0].upper()}{extra[1:]}."
    else:
        line = f"{_join(summary.rstrip('.,;:').rstrip(), extra)}."
    return _join(line, DETAILS_NOTE if g(DETAILS_AVAILABLE) else "", sep=" ")


def _entry(section: str, item: dict, personal: bool, sheet: bool = False) -> tuple[str, list[str]]:
    """Head line and detail lines for one entry. `sheet`: the document is a results sheet."""
    g = item.get
    if section == "diagnoses":
        head = _join(g("name"), f"({_since(item)})" if _since(item) else "", sep=" ")
        lines = _details(g("detail"))
    elif section == "background":
        head, lines = _s(g("title")), _details(g("text"))
    elif section == "symptoms":
        head = _join(_join(g("area"), g("title"), sep=": "), f"({_since(item)})" if _since(item) else "", sep=" ")
        lines = _details(g("detail")) + _field("Impact", g("impact"))
    elif section == "actions":
        mark = {"unconfirmed": "(status unconfirmed)", "done": "(done)"}.get(g("status"), "")
        head = _join(g("title"), mark, sep=" ")
        lines = (_field("Who acts", g("owner")) + _field("Raised", g("raised"))
                 + _field("Due", g("due")) + _details(g("detail")))
    elif section == "medications":
        name = _join(g("name"), f"({_s(g('brand'))})" if _s(g("brand")) else "", sep=" ")
        head = _join(name, g("dose"))
        changes = "; ".join(_join(c.get("date"), c.get("dose"), sep=": ")
                            for c in (g("changes") or []) if isinstance(c, dict))
        lines = (_field("Class", g("class")) + _field("Started", g("started"))
                 + _field("Stopped", g("stopped")) + _field("Dose history", changes)
                 + _field("Effect", g("effect")) + _field("Reason", g("reason"))
                 + _field("Prescriber", g("prescriber")) + _field("Note", g("note")))
    elif section == "conditions":
        status = _s(g("status"))
        head = _join(g("name"), f"({_join(status, _since(item))})", sep=" ")
        lines = _details(g("detail"))
    elif section == "results":
        if g(HAD_DETAIL):
            # Never personal: the view only marks professional copies.
            return _with_source(_short_result(item), item), []
        head = _join(g("name"), f"({_s(g('status'))})" if _s(g("status")) else "", sep=" ")
        lines = _field("Date", g("date")) + _field("Due", g("due"))
        detail = _details(g("detail")) if personal or sheet else []
        if personal or not detail:
            lines += _field("Summary", g("summary"))
        lines += detail
    elif section == "therapies":
        head = _s(g("name"))
        lines = _field("When", g("when")) + _field("Outcome", g("outcome")) + _field("Why", g("why"))
    elif section == "team":
        head = _join(g("name"), g("role"), g("organisation"))
        lines = _field("Since", g("since"))
    elif section == "documents":
        head = _join(g("date"), _join(g("type"), f"from {_s(g('from'))}" if _s(g("from")) else "", sep=" "),
                     sep=": ")
        lines = _field("File", g("file"))
    else:
        head, lines = _s(g("text")), []
    return _with_source(head, item), lines + _private(item, personal)


def _line(item: dict, personal: bool) -> str:
    """One-line entry (summary, how I work) with source and, if personal, any private note."""
    return " ".join([_with_source(_s(item.get("text")), item)] + _private(item, personal))


def blocks(view: View) -> list[tuple]:
    """The document as a flat list of blocks, shared by every output format.

    ("title", text), ("meta", [(label, value)]), ("h2", text), ("h3", text),
    ("para", text), ("list", [text]), ("entry", head, [lines]), ("note", name, markdown)
    """
    meta = [("Name", view.name), ("Date of birth", view.dob)]
    if view.health_id:
        meta.append(view.health_id)
    meta.append(("Prepared", view.prepared.isoformat()))
    personal = view.audience == PERSONAL
    sheet = view.sheet
    out: list[tuple] = [("title", view.title), ("meta", meta)]
    if _s(view.why):
        out += [("h2", "Why I am here"), ("para", _s(view.why))]
    asks = [a for a in (_s(x) for x in view.asks) if a]
    if asks:
        out += [("h2", "What I am asking for"), ("list", asks)]
    for section, items in view.sections:
        out.append(("h2", HEADINGS[section]))
        if section == "summary":
            out += [("para", _line(i, personal)) for i in items]
        elif section == "how_i_work":
            out.append(("list", [_line(i, personal) for i in items]))
        elif section == "medications":
            for status, heading in MED_GROUPS:
                group = [i for i in items if i.get("status") == status]
                if group:
                    out.append(("h3", heading))
                    out += [("entry", *_entry(section, i, personal, sheet)) for i in group]
        else:
            out += [("entry", *_entry(section, i, personal, sheet)) for i in items]
    for name, text in view.notes:
        out.append(("note", name, text))
    return out


SUMMARY_MARK = ("Document", "One-page summary")


def _sentence(text: str) -> str:
    """`text` ending in one full stop, unless it already ends in punctuation."""
    t = _s(text)
    return t if not t or t[-1] in ".!?" else f"{t}."


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _and(parts: list[str]) -> str:
    return parts[0] if len(parts) == 1 else f"{', '.join(parts[:-1])} and {parts[-1]}"


def _summary_med(item: dict) -> str:
    g = item.get
    name = _join(g("name"), f"({_s(g('brand'))})" if _s(g("brand")) else "", sep=" ")
    note = f"Note: {_s(g('note'))}" if _s(g("note")) else ""
    return _join(_sentence(_join(name, g("dose"))), _sentence(note), sep=" ")


def _summary_action(item: dict) -> str:
    g = item.get
    title = _s(g("title"))
    if g("status") == "unconfirmed":
        title = f"{title.rstrip('.')} (status unconfirmed)"
    return _join(*(_sentence(t) for t in (title, *_field("Who acts", g("owner")), *_field("Due", g("due")))),
                 sep=" ")


def _closing(s: Summary) -> list[tuple]:
    """What else the full document holds; nothing if the summary leaves nothing out."""
    parts = [f"{HEADINGS[sec]} ({_count(n, 'entry', 'entries')})" for sec, n in s.left_out]
    if s.not_listed_medications:
        parts.append(_count(s.not_listed_medications, "medication", "medications") + " tried or ruled out")
    out = []
    if parts:
        out.append(("para", f"It also lists {_and(parts)}."))
    if s.more_detail:
        out.append(("para", "It has more detail on some entries above."))
    return [("h2", "In the full document")] + out if out else []


def summary_blocks(s: Summary) -> list[tuple]:
    """The one-page summary as blocks, using the same block kinds as blocks()."""
    meta = [("Name", s.name), ("Date of birth", s.dob)]
    if s.health_id:
        meta.append(s.health_id)
    meta += [("Prepared", s.prepared.isoformat()), SUMMARY_MARK]
    out: list[tuple] = [("title", s.title), ("meta", meta)]
    if _s(s.why):
        out += [("h2", "Why I am here"), ("para", _s(s.why))]
    asks = [a for a in (_s(x) for x in s.asks) if a]
    if asks:
        out += [("h2", "What I am asking for"), ("list", asks)]
    for section, items in s.sections:
        out.append(("h2", HEADINGS[section]))
        if section == "summary":
            out += [("para", _s(i.get("text"))) for i in items]
        elif section == "medications":
            for status, heading in MED_GROUPS:
                group = [_summary_med(i) for i in items if i.get("status") == status]
                if group:
                    out += [("h3", heading), ("list", group)]
        elif section == "actions":
            out.append(("list", [_summary_action(i) for i in items]))
    return out + _closing(s)


def summary_to_markdown(s: Summary) -> str:
    return markdown_from_blocks(summary_blocks(s))


def summary_to_text(s: Summary) -> str:
    return text_from_blocks(summary_blocks(s))


def summary_to_html(s: Summary) -> str:
    return html_from_blocks(summary_blocks(s), f"{s.title}: one-page summary", CSS + SUMMARY_CSS)


def to_markdown(view: View) -> str:
    return markdown_from_blocks(blocks(view))


def markdown_from_blocks(doc: list[tuple]) -> str:
    lines: list[str] = []
    for b in doc:
        kind = b[0]
        if kind != "entry":
            lines.append("")
        if kind == "title":
            lines.append(f"# {b[1]}")
        elif kind == "meta":
            lines += [f"**{k}:** {v}  " for k, v in b[1]]
        elif kind == "h2":
            lines.append(f"## {b[1]}")
        elif kind == "h3":
            lines.append(f"### {b[1]}")
        elif kind == "para":
            lines.append(b[1])
        elif kind == "list":
            lines += [f"- {x}" for x in b[1]]
        elif kind == "entry":
            if lines and lines[-1].startswith("#"):
                lines.append("")
            lines.append(f"- **{b[1]}**")
            lines += [f"  - {x}" for x in b[2]]
        elif kind == "note":
            lines += [f"## Notes: {b[1]}", "", b[2].rstrip()]
        if kind != "entry":
            lines.append("")
    return _tidy(lines)


def to_text(view: View) -> str:
    return text_from_blocks(blocks(view))


def text_from_blocks(doc: list[tuple]) -> str:
    lines: list[str] = []
    for b in doc:
        kind = b[0]
        if kind == "title":
            lines += [b[1], "=" * len(b[1]), ""]
        elif kind == "meta":
            lines += [f"{k}: {v}" for k, v in b[1]] + [""]
        elif kind == "h2":
            lines += ["", b[1], "-" * len(b[1]), ""]
        elif kind == "h3":
            lines += [b[1], ""]
        elif kind == "para":
            lines += [b[1], ""]
        elif kind == "list":
            lines += [f"* {x}" for x in b[1]] + [""]
        elif kind == "entry":
            lines.append(f"* {b[1]}")
            lines += [f"    {x}" for x in b[2]]
        elif kind == "note":
            title = f"NOTES: {b[1]}"
            lines += ["", title, "-" * len(title), "", b[2].rstrip(), ""]
    return _tidy(lines)


def _tidy(lines: list[str]) -> str:
    """Collapse runs of blank lines and end with one newline."""
    out: list[str] = []
    for line in lines:
        if line == "" and (not out or out[-1] == ""):
            continue
        out.append(line)
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out) + "\n"


def omitted_text(items: list[Omission]) -> str:
    """Report of what a document leaves out, grouped by reason, never-marked first."""
    lines = ["Left out of this document", "For you only. Do not hand this over.", ""]
    if not items:
        return "\n".join(lines + ["Nothing was left out."]) + "\n"
    for reason, heading in REASONS:
        group = [o for o in items if o.reason == reason]
        if group:
            lines.append(f"{heading} ({len(group)}):")
            lines += [f"  - {o.section}: {o.label}" for o in group]
            lines.append("")
    return _tidy(lines)


CSS = """
@page { size: A4; margin: 16mm 17mm 16mm 17mm; }
body { font-family: Carlito, Calibri, "Liberation Sans", Arial, sans-serif;
  font-size: 11pt; line-height: 1.3; color: #000; margin: 0; }
p, li { orphans: 2; widows: 2; }
h1 { font-size: 20pt; margin: 0 0 4pt; color: #1F3B5C; }
h2 { font-size: 13pt; margin: 12pt 0 4pt; padding-bottom: 1pt; color: #1F3B5C;
  border-bottom: 0.75pt solid #1F3B5C; }
h3 { font-size: 11.5pt; margin: 8pt 0 3pt; color: #333; }
h1, h2, h3 { break-after: avoid; }
.meta { margin: 0 0 6pt; }
.meta p { margin: 0; }
p { margin: 0 0 4pt; }
ul { margin: 0; padding-left: 0.25in; }
.keep { break-inside: avoid; }
.end ul:last-child { margin-bottom: 4pt; }
li { margin: 0 0 2pt; }
.entry { margin: 0 0 5pt; }
.entry .head { margin: 0 0 1pt; font-weight: bold; }
.entry ul { margin: 0; }
li, tr, .entry, p.para, .meta, .keep { break-inside: avoid; }
"""

# Tighter layout for the one-page summary only, appended after CSS so it wins.
# Body text stays at 10.5pt. Meta items run on one line, each kept whole.
SUMMARY_CSS = """
/* one-page summary */
@page { margin: 11mm 13mm; }
body { font-size: 10.5pt; line-height: 1.22; }
h1 { font-size: 16pt; }
h2 { font-size: 12pt; margin: 7pt 0 2pt; }
h3 { font-size: 10.5pt; margin: 3pt 0 1pt; }
p { margin: 0 0 2pt; }
li { margin: 0 0 1pt; }
.meta p { display: inline; margin: 0 10pt 0 0; white-space: nowrap; }
"""


def note_lines(markdown: str) -> list[tuple[str, str]]:
    """Personal notes as (kind, text) lines: 'head' for Markdown headings, else 'para'."""
    out = []
    for line in markdown.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("#"):
            if s.lstrip("#").strip():  # a row of '#' is a divider, not a heading
                out.append(("head", s.lstrip("#").strip()))
        else:
            out.append(("para", s.lstrip("-* ").strip() if s[:2] in ("- ", "* ") else s))
    return out


def to_html(view: View) -> str:
    """The document as standalone HTML. Every piece of text is escaped."""
    return html_from_blocks(blocks(view), view.title)


def _pieces(doc: list[tuple]) -> list[tuple[str, str]]:
    """Blocks as ('lead', html) for headings and meta, ('item', html) or ('li', html) for items."""
    e = _html.escape
    out: list[tuple[str, str]] = []
    for b in doc:
        kind = b[0]
        if kind == "title":
            out.append(("lead", f"<h1>{e(b[1])}</h1>"))
        elif kind == "meta":
            out.append(("lead", '<div class="meta">' + "".join(
                f"<p><strong>{e(k)}:</strong> {e(v)}</p>" for k, v in b[1]) + "</div>"))
        elif kind == "h2":
            out.append(("lead", f"<h2>{e(b[1])}</h2>"))
        elif kind == "h3":
            out.append(("lead", f"<h3>{e(b[1])}</h3>"))
        elif kind == "para":
            out.append(("item", f'<p class="para">{e(b[1])}</p>'))
        elif kind == "list":
            out += [("li", f"<li>{e(x)}</li>") for x in b[1]]
        elif kind == "entry":
            inner = "".join(f"<li>{e(x)}</li>" for x in b[2])
            out.append(("item", f'<div class="entry"><p class="head">{e(b[1])}</p>'
                        + (f"<ul>{inner}</ul>" if inner else "") + "</div>"))
        elif kind == "note":
            out.append(("lead", f"<h2>{e('Notes: ' + b[1])}</h2>"))
            for k, text in note_lines(b[2]):
                out.append(("lead", f"<h3>{e(text)}</h3>") if k == "head"
                           else ("item", f'<p class="para">{e(text)}</p>'))
    return out


def _chunks(items: list) -> list[list]:
    """Pieces that must not break apart: 3 or fewer items stay whole;
    otherwise the first two, each middle item, and the last two."""
    if len(items) <= 3:
        return [items]
    return [items[:2]] + [[x] for x in items[2:-2]] + [items[-2:]]


def _wrap(leads: list[str], items: list[tuple[str, str]], end: bool) -> str:
    """One unbreakable wrapper; list items share a <ul>."""
    parts, run = list(leads), []
    for kind, html in items + [("", "")]:
        if kind == "li":
            run.append(html)
            continue
        if run:
            parts.append("<ul>" + "".join(run) + "</ul>")
            run = []
        parts.append(html)
    cls = "keep end" if end else "keep"
    return f'<div class="{cls}">{"".join(parts)}</div>'


def html_from_blocks(doc: list[tuple], title: str, css: str = CSS) -> str:
    """Standalone HTML. A group is a run of headings and the items up to the next
    heading; it is wrapped so no break leaves one item alone (see AGENTS.md)."""
    e = _html.escape
    groups: list[tuple[list[str], list]] = []
    for kind, html in _pieces(doc):
        if kind == "lead":
            if not groups or groups[-1][1]:
                groups.append(([], []))
            groups[-1][0].append(html)
        else:
            if not groups:
                groups.append(([], []))
            groups[-1][1].append((kind, html))
    parts: list[str] = []
    for leads, items in groups:
        chunks = _chunks(items) if items else [[]]
        for n, chunk in enumerate(chunks):
            parts.append(_wrap(leads if n == 0 else [], chunk, n == len(chunks) - 1))
    return (f'<!doctype html><html lang="en-GB"><head><meta charset="utf-8">'
            f"<title>{e(title)}</title><style>{css}</style></head>"
            f"<body>{''.join(parts)}</body></html>")
