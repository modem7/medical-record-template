"""Page-break rule: no widows or orphans, and no entry left alone. All data is fictional."""

from html.parser import HTMLParser

import pytest

from medrec.pdf import check_blocks, page_count, write_pdf
from medrec.render import CSS, html_from_blocks


def entries(tag, n, details=1):
    return [("entry", f"Invented entry {tag} {i}",
             [f"Made-up detail {d} for {tag} {i}, long enough to fill some of the line."
              for d in range(1 + (i + details) % 3)])
            for i in range(1, n + 1)]


# Structure of the HTML


class KeepMap(HTMLParser):
    """Map each piece of text to the top-level wrapper it sits in."""

    def __init__(self):
        super().__init__()
        self.depth = 0
        self.keep = -1
        self.count = 0
        self.where = {}
        self.text = ""

    def handle_starttag(self, tag, attrs):
        if tag == "body":
            self.depth = 0
            return
        self.depth += 1
        if self.depth == 1:
            self.keep = self.count if "keep" in (dict(attrs).get("class") or "").split() else -1
            self.count += 1

    def handle_endtag(self, tag):
        if tag == "body":
            return
        self.depth -= 1

    def handle_data(self, data):
        if self.depth >= 1 and data.strip():
            self.where[data.strip()] = self.keep


def keep_map(doc):
    parser = KeepMap()
    body = html_from_blocks(doc, "Test").split("<body>", 1)[1]
    parser.feed("<body>" + body)
    return parser.where


@pytest.mark.parametrize("n", [1, 2, 3])
def test_small_group_is_kept_whole(n):
    doc = [("h2", "Small group")] + entries("s", n)
    where = keep_map(doc)
    keeps = {where["Small group"]} | {where[f"Invented entry s {i}"] for i in range(1, n + 1)}
    assert len(keeps) == 1 and -1 not in keeps


@pytest.mark.parametrize("n", [4, 5, 7])
def test_heading_keeps_first_two_and_last_two_stay_together(n):
    doc = [("h2", "Large group")] + entries("l", n)
    where = keep_map(doc)
    head = where["Large group"]
    assert head != -1
    assert where["Invented entry l 1"] == head == where["Invented entry l 2"]
    assert where["Invented entry l 3"] != head
    assert where[f"Invented entry l {n - 1}"] == where[f"Invented entry l {n}"] != -1
    assert where[f"Invented entry l {n - 2}"] != where[f"Invented entry l {n}"]


def test_heading_run_keeps_with_first_two_of_sub_group():
    doc = [("h2", "Outer heading"), ("h3", "Inner heading")] + entries("m", 5)
    where = keep_map(doc)
    assert where["Outer heading"] == where["Inner heading"] == where["Invented entry m 2"] != -1


def test_list_items_follow_the_same_rule():
    doc = [("h2", "Invented questions"), ("list", [f"Invented question {i}?" for i in range(1, 7)])]
    where = keep_map(doc)
    assert where["Invented questions"] == where["Invented question 1?"] == where["Invented question 2?"]
    assert where["Invented question 5?"] == where["Invented question 6?"] != where["Invented question 4?"]
    html = html_from_blocks(doc, "Test")
    assert "<li>" in html and html.count("<li>") == 6


def test_note_paragraphs_follow_the_same_rule():
    md = "# Invented topic\n\n" + "\n\n".join(f"Short made-up thought {i}." for i in range(1, 7))
    where = keep_map([("note", "fiction", md)])
    assert where["Notes: fiction"] == where["Invented topic"] == where["Short made-up thought 2."]
    assert where["Short made-up thought 5."] == where["Short made-up thought 6."]
    assert where["Short made-up thought 3."] != where["Short made-up thought 6."]


def test_css_orphans_and_widows_two():
    assert "orphans: 2" in CSS and "widows: 2" in CSS
    assert ".keep" in CSS


# The checker, against hand-built pages with fixed heights

PAGE_CSS = ("@page { size: A4; margin: 0; } body { margin: 0; font: 12pt sans-serif; line-height: 1; }"
            " div { overflow: hidden; } .k { break-inside: avoid; }")


def raw_pdf(tmp_path, lead_mm, pieces, name):
    """pieces: (text, height_mm, keep) or ('split', head, detail)."""
    html = [f'<div style="height:{lead_mm}mm">Lead block</div>']
    for p in pieces:
        if p[0] == "split":
            html.append(f'<div><p style="margin:0">{p[1]}</p><div style="height:40mm"></div>'
                        f'<p style="margin:0">{p[2]}</p></div>')
        else:
            text, mm = p
            html.append(f'<div class="k" style="height:{mm}mm">{text}</div>')
    path = tmp_path / f"{name}.pdf"
    write_pdf(f"<!doctype html><html><head><style>{PAGE_CSS}</style></head>"
              f"<body>{''.join(html)}</body></html>", path)
    return path


def group(tag, n):
    return [("h2", f"Section {tag}")] + [("entry", f"Entry {tag} {i}", []) for i in range(1, n + 1)]


LEAD = [("para", "Lead block")]


def test_check_flags_last_entry_alone(tmp_path):
    pieces = [("Section alpha", 10)] + [(f"Entry alpha {i}", 20) for i in range(1, 6)]
    path = raw_pdf(tmp_path, 200, pieces, "alone_end")
    assert page_count(path) == 2
    errors, _ = check_blocks(path, LEAD + group("alpha", 5), None)
    assert any("one entry" in e for e in errors), errors


def test_check_flags_first_entry_alone(tmp_path):
    pieces = [("Section beta", 10)] + [(f"Entry beta {i}", 15) for i in range(1, 5)]
    path = raw_pdf(tmp_path, 270, pieces, "alone_start")
    errors, _ = check_blocks(path, LEAD + group("beta", 4), None)
    assert any("one entry" in e for e in errors), errors


def test_check_flags_split_entry(tmp_path):
    pieces = [("Section gamma", 10), ("Entry gamma 1", 15),
              ("split", "Entry gamma 2", "Detail of entry two"),
              ("Entry gamma 3", 15), ("Entry gamma 4", 15)]
    doc = LEAD + [("h2", "Section gamma"), ("entry", "Entry gamma 1", []),
                  ("entry", "Entry gamma 2", ["Detail of entry two"]),
                  ("entry", "Entry gamma 3", []), ("entry", "Entry gamma 4", [])]
    path = raw_pdf(tmp_path, 250, pieces, "split")
    errors, _ = check_blocks(path, doc, None)
    assert any("splits an entry" in e for e in errors), errors
    assert not any("one entry" in e for e in errors), errors


def test_check_passes_two_and_three(tmp_path):
    pieces = [("Section delta", 10)] + [(f"Entry delta {i}", 20) for i in range(1, 6)]
    path = raw_pdf(tmp_path, 230, pieces, "good")
    assert page_count(path) == 2
    errors, warnings = check_blocks(path, LEAD + group("delta", 5), None)
    assert errors == [] and warnings == []


# The renderer, with breaks landing at every place in a group


def sentences(n):
    return " ".join(["This invented lead-in sentence shifts everything below it down the page."] * n) or "Short."


def long_doc(lead):
    md = "\n\n".join(
        f"# Invented note topic {t}\n\n" + "\n\n".join(
            f"Made-up note line {t}.{i}" + (" with a few more invented words to wrap it" * (i % 3))
            for i in range(1, 3 + t % 5))
        for t in range(1, 8))
    doc = [("title", "Invented Person: test record"),
           ("meta", [("Name", "Invented Person"), ("Prepared", "2026-06-01")]),
           ("h2", "Why I am here"), ("para", sentences(lead)),
           ("h2", "What I am asking for"), ("list", [f"Invented request {i}." for i in range(1, 6)])]
    for tag, n in (("a", 1), ("b", 2), ("c", 3), ("d", 4), ("e", 5), ("f", 7), ("g", 6)):
        doc += [("h2", f"Invented section {tag}")] + entries(tag, n, details=len(tag))
    doc += [("h2", "Medications"), ("h3", "Current")] + entries("m", 5)
    doc += [("h3", "Tried")] + entries("t", 4)
    doc += [("h2", "Summary")] + [("para", f"Invented summary paragraph {i}. " + sentences(i % 3))
                                  for i in range(1, 6)]
    doc.append(("note", "invented", md))
    return doc


@pytest.mark.parametrize("lead", range(0, 33, 3))
def test_rendered_record_keeps_the_rule(tmp_path, lead):
    doc = long_doc(lead)
    path = tmp_path / "long.pdf"
    write_pdf(html_from_blocks(doc, "Test"), path)
    assert page_count(path) >= 3
    errors, warnings = check_blocks(path, doc, None)
    assert errors == [], errors
    assert warnings == [], warnings


@pytest.mark.parametrize("extra", range(0, 24, 2))
def test_rendered_appointment_sheet_keeps_the_rule(tmp_path, extra):
    doc = [("title", "Appointment on 2026-07-01"),
           ("meta", [("Name", "Invented Person"), ("With", "Dr Fictional")]),
           ("h2", "Updates since last time"),
           ("list", [f"Invented update {i}: " + sentences(i % 4) for i in range(1, 24 + extra)]),
           ("h2", "Questions"), ("list", [f"Invented question {i}?" for i in range(1, 4 + extra % 5)]),
           ("h2", "Things to bring"), ("list", [f"Invented item {i}" for i in range(1, 4)])]
    path = tmp_path / "sheet.pdf"
    write_pdf(html_from_blocks(doc, doc[0][1]), path)
    assert page_count(path) >= 2
    errors, warnings = check_blocks(path, doc, None)
    assert errors == [], errors
    assert warnings == [], warnings


def test_hash_divider_in_notes_is_not_a_heading():
    md = "# Invented topic\n\nMade-up line one.\n\n################\n\nMade-up line two."
    html = html_from_blocks([("note", "fiction", md)], "Test")
    assert "<h3></h3>" not in html
    assert html.count("<h3>") == 1


def test_check_fails_when_it_cannot_follow_the_text(tmp_path):
    pieces = [("Section eta", 10)] + [(f"Entry eta {i}", 20) for i in range(1, 6)]
    path = raw_pdf(tmp_path, 200, pieces, "lost")
    doc = LEAD + group("eta", 2) + [("entry", "Entry missing from the page", [])] + group("eta", 5)[3:]
    errors, _ = check_blocks(path, doc, None)
    assert any("could not follow" in e for e in errors), errors
    assert not any("mid-paragraph" in e for e in errors), errors
