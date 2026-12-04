"""One-page summary: selection, rendering and the build. All data is fictional."""

import re
import subprocess
from datetime import date

import pytest

from medrec import build
from medrec.appointments import new_appointment, read_prep, sheet_blocks
from medrec.model import load
from medrec.pdf import page_count, write_pdf
from medrec.render import (CSS, HEADINGS, SUMMARY_CSS, html_from_blocks, summary_blocks, summary_to_html,
                           summary_to_markdown, summary_to_text, to_html, to_markdown)
from medrec.view import View, has_summary, make_summary, make_view

from conftest import DEMO, MARKERS, edit

TODAY = date(2026, 6, 1)
FORMATS = (summary_to_markdown, summary_to_text, summary_to_html)
SOURCES = ("Own notes, 2026-03", "Clinic letter, 2026-05", "My update")


@pytest.fixture(scope="module")
def rec():
    return load(DEMO, today=TODAY)


def summary(rec, aud):
    return make_summary(make_view(rec, aud, TODAY))


def section(s, name):
    return dict(s.sections).get(name)


def order(text, *parts):
    at = 0
    for p in parts:
        found = text.find(p, at)
        assert found >= 0, f"{p!r} not found after position {at}"
        at = found + len(p)


def hand_view(sections, audience="gp"):
    return View(audience, "Summary for my GP", "Why text.", ["Ask one."], "Sam Example",
                "1990-01-01", None, TODAY, sections, [], 2)


# Selection (view.py)

def test_personal_has_no_summary(rec):
    with pytest.raises(ValueError):
        summary(rec, "personal")


def test_header_copied_from_view(rec):
    s = summary(rec, "gp")
    assert (s.title, s.name, s.dob, s.health_id, s.prepared) == (
        "Summary for my GP", "Sam Example", "1990-01-01", ("NHS number", "999 000 0001"), TODAY)
    assert s.why.startswith("Review of the itchy elbows")
    assert s.asks == ["Agree whether to change the dose of Examplamine.", "Chase the outstanding referral."]


def test_sections_and_fields(rec):
    s = summary(rec, "gp")
    assert [name for name, _ in s.sections] == ["summary", "medications", "actions"]
    assert section(s, "summary") == [
        {"text": "Itchy elbows most evenings since 2024, making it hard to concentrate."},
        {"text": "Hoping to find out why and agree a plan."}]
    meds = section(s, "medications")
    assert [m["name"] for m in meds] == ["Examplamine", "Placebex", "Sampleol"]
    assert meds[0] == {"name": "Examplamine", "brand": "Exampla", "dose": "2 tablets daily",
                       "status": "current"}
    acts = section(s, "actions")
    assert acts == [
        {"title": "Chase referral to the example clinic", "owner": "GP surgery", "status": "open",
         "due": "2026-09"},
        {"title": "Repeat prescription for Placebex", "owner": "Pharmacy", "status": "unconfirmed"}]


def test_left_out_counts_gp(rec):
    s = summary(rec, "gp")
    # Cold toes (unmarked) is not counted; Demodrine (for: []) is not counted.
    assert s.left_out == [("diagnoses", 2), ("how_i_work", 2), ("symptoms", 2), ("conditions", 2),
                          ("results", 4), ("team", 1), ("documents", 1)]
    assert s.not_listed_medications == 1
    assert s.more_detail is True


def test_audience_without_actions_gets_none(rec):
    s = summary(rec, "rash")
    assert section(s, "actions") is None
    assert [m["name"] for m in section(s, "medications")] == ["Examplamine", "Placebex"]
    for fmt in FORMATS:
        text = fmt(s)
        assert HEADINGS["actions"] not in text
        assert "Repeat prescription" not in text and "Sampleol" not in text


def test_audience_without_medications_gets_none(demo):
    edit(demo, "record/audiences.yaml", lambda d: d["audiences"]["rash"].update(
        sections=["summary", "symptoms", "results"]))
    s = make_summary(make_view(load(demo, today=TODAY), "rash", TODAY))
    assert section(s, "medications") is None
    assert s.not_listed_medications == 0
    assert "Medication" not in summary_to_text(s)
    assert "Examplamine" not in summary_to_text(s)


def test_every_status_handled():
    meds = [{"name": f"Drug {st}", "status": st, "dose": "1 mg"} for st in
            ("current", "as_needed", "tapering", "paused", "planned", "tried", "ruled_out")]
    s = make_summary(hand_view([("medications", meds)]))
    assert [m["status"] for m in section(s, "medications")] == [
        "current", "as_needed", "tapering", "paused", "planned"]
    assert s.not_listed_medications == 2
    text = summary_to_text(s)
    order(text, "Current", "Drug current", "As needed", "Drug as_needed", "Tapering", "Drug tapering",
          "Paused", "Drug paused", "Planned", "Drug planned", "2 medications tried or ruled out")
    assert "Drug tried" not in text and "Drug ruled_out" not in text


def test_empty_sections_omitted():
    s = make_summary(hand_view([("medications", [{"name": "Old", "status": "tried"}]),
                                ("symptoms", [{"area": "a", "title": "t"}])]))
    assert s.sections == []
    text = summary_to_text(s)
    assert HEADINGS["medications"] not in text
    assert "Symptoms (1 entry)" in text and "1 medication tried or ruled out" in text


def test_nothing_left_out_means_no_note():
    s = make_summary(hand_view([("summary", [{"text": "Only line."}]),
                                ("medications", [{"name": "Drug", "status": "current"}])]))
    assert s.left_out == [] and s.not_listed_medications == 0 and s.more_detail is False
    assert "full document" not in summary_to_text(s).lower()


@pytest.mark.parametrize("extra", [{"source": "Letter, 2026-01"}, {"class": "example"},
                                   {"changes": [{"date": "2026-01", "dose": "1"}]}])
def test_more_detail_pointer(extra):
    s = make_summary(hand_view([("medications", [dict(name="Drug", status="current", **extra)])]))
    assert s.more_detail is True
    assert "more detail" in summary_to_text(s)


def test_empty_extra_fields_give_no_pointer():
    s = make_summary(hand_view([("medications", [{"name": "Drug", "status": "current",
                                                  "class": "", "changes": [], "source": None}])]))
    assert s.more_detail is False


@pytest.mark.parametrize("aud", ["gp", "rash"])
def test_every_entry_on_page_or_counted(rec, aud):
    view = make_view(rec, aud, TODAY)
    s = make_summary(view)
    total = sum(len(items) for _, items in view.sections)
    listed = sum(len(items) for _, items in s.sections)
    assert listed + sum(n for _, n in s.left_out) + s.not_listed_medications == total


def test_view_is_not_changed(rec):
    view = make_view(rec, "gp", TODAY)
    before = to_markdown(view)
    make_summary(view)
    assert to_markdown(view) == before


# Rendering (render.py)

@pytest.mark.parametrize("fmt", FORMATS)
def test_order(rec, fmt):
    text = fmt(summary(rec, "gp"))
    order(text, "Summary for my GP", "Sam Example", "1990-01-01", "999 000 0001", "2026-06-01",
          "One-page summary", "Why I am here", "Review of the itchy elbows", "What I am asking for",
          "Chase the outstanding", "Summary", "Itchy elbows most evenings", "Hoping to find out",
          "Medications", "Current", "Examplamine (Exampla), 2 tablets daily.", "As needed",
          "Placebex, 1 tablet when needed. Note: Sometimes out of stock at the pharmacy.",
          "Planned", "Sampleol. Note: To start after the next review.",
          HEADINGS["actions"], "Chase referral to the example clinic. Who acts: GP surgery. Due: 2026-09.",
          "Repeat prescription for Placebex (status unconfirmed). Who acts: Pharmacy.",
          "Diagnoses (2 entries)", "Care team (1 entry)", "1 medication tried or ruled out",
          "more detail")


@pytest.mark.parametrize("aud", ["gp", "rash"])
@pytest.mark.parametrize("fmt", FORMATS)
def test_markers_and_sources_absent(rec, aud, fmt):
    text = fmt(summary(rec, aud))
    for m in MARKERS + SOURCES:
        assert m not in text
    for hidden in ("Demodrine", "Otheramine", "Cold toes", "Fill in the patient questionnaire",
                   "Jordan Placeholder", "Pottery"):
        assert hidden not in text


def test_sources_are_in_the_full_document(rec):
    """So the test above proves something."""
    text = to_markdown(make_view(rec, "gp", TODAY))
    assert "Own notes, 2026-03" in text and "Clinic letter, 2026-05" in text


def test_no_double_full_stops():
    acts = [{"title": "Ring the clinic.", "owner": "Me.", "status": "unconfirmed", "due": "2026-09"}]
    meds = [{"name": "Drug", "dose": "1 mg daily.", "note": "Ask first!", "status": "paused"}]
    text = summary_to_text(make_summary(hand_view([("actions", acts), ("medications", meds)])))
    assert "Drug, 1 mg daily. Note: Ask first!" in text
    assert "Ring the clinic (status unconfirmed). Who acts: Me. Due: 2026-09." in text
    assert ".." not in text and "!." not in text


def test_html_escapes():
    s = make_summary(hand_view([("summary", [{"text": "<b>x</b> & y"}])]))
    html = summary_to_html(s)
    assert "<b>x</b>" not in html and "&lt;b&gt;x&lt;/b&gt; &amp; y" in html


def test_summary_css_only_in_summary_html(rec, demo, tmp_path):
    marker = "/* one-page summary */"
    assert marker in SUMMARY_CSS
    assert summary_to_html(summary(rec, "gp")).count(marker) == 1
    for aud in ("gp", "rash", "personal"):
        assert marker not in to_html(make_view(rec, aud, TODAY))
    folder = new_appointment(load(demo, today=TODAY), "gp", "2026-07-01")
    sheet = sheet_blocks(load(demo, today=TODAY), read_prep(folder))
    assert marker not in html_from_blocks(sheet, "sheet")
    assert CSS not in SUMMARY_CSS and SUMMARY_CSS not in to_html(make_view(rec, "gp", TODAY))


def test_summary_body_text_stays_readable():
    sizes = [float(x) for x in re.findall(r"font-size:\s*([\d.]+)pt", SUMMARY_CSS)]
    assert sizes and min(sizes) >= 10.5


def test_summary_css_fits_more_than_full_style(rec, tmp_path):
    """30 short asks overflow a page in the full document's style but fit as a summary."""
    s = summary(rec, "gp")
    s.asks = [f"Invented request number {i}." for i in range(30)]
    full_style, summary_style = tmp_path / "full.pdf", tmp_path / "summary.pdf"
    write_pdf(html_from_blocks(summary_blocks(s), "x"), full_style)
    write_pdf(summary_to_html(s), summary_style)
    assert page_count(full_style) > 1
    assert page_count(summary_style) == 1


def test_reuses_block_kinds(rec):
    kinds = {b[0] for b in summary_blocks(summary(rec, "gp"))}
    assert kinds <= {"title", "meta", "h2", "h3", "para", "list", "entry"}


# Build (build.py)

def run(root, out, *args):
    return build.main(["--root", str(root), "--out", str(out), *args])


def pdf_text(path):
    return subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True, check=True).stdout


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("out")
    assert run(DEMO, out, "all") == 0
    return out


@pytest.mark.parametrize("aud", ["gp", "rash"])
def test_summary_files_written_and_one_page(built, aud):
    for suffix in (".pdf", ".md", ".txt"):
        assert (built / aud / f"Sam_Example_{aud}_summary{suffix}").exists()
    pdf = built / aud / f"Sam_Example_{aud}_summary.pdf"
    assert page_count(pdf) == 1
    text = pdf_text(pdf)
    assert "One-page summary" in text
    for m in MARKERS + SOURCES + ("Demodrine", "Cold toes"):
        assert m not in text


def test_personal_has_no_summary_files(built):
    assert not list((built / "personal").glob("*summary*"))


def test_no_pdf_writes_summary_text(demo, tmp_path):
    out = tmp_path / "out"
    assert run(demo, out, "--no-pdf", "gp") == 0
    assert (out / "gp" / "Sam_Example_gp_summary.md").exists()
    assert (out / "gp" / "Sam_Example_gp_summary.txt").exists()
    assert not list(out.rglob("*.pdf"))


def stale(out, aud="gp"):
    paths = [out / aud / f"Sam_Example_{aud}_summary{s}" for s in (".pdf", ".md", ".txt")]
    paths[0].parent.mkdir(parents=True, exist_ok=True)
    for p in paths:
        p.write_text("stale from an earlier run")
    return paths


def test_stale_summary_pdf_removed_with_no_pdf(demo, tmp_path):
    out = tmp_path / "out"
    pdf, md, txt = stale(out)
    assert run(demo, out, "--no-pdf", "gp") == 0
    assert not pdf.exists()
    assert md.read_text() != "stale from an earlier run"


def test_stale_summary_removed_when_full_pdf_fails(demo, tmp_path, monkeypatch):
    real = build.check_pages

    def fake(path, view):
        errors, warnings = real(path, view)
        return errors + ["forced"], warnings

    monkeypatch.setattr(build, "check_pages", fake)
    out = tmp_path / "out"
    paths = stale(out)
    assert run(demo, out, "gp") == 1
    for p in paths:
        assert not p.exists()


def test_summary_render_failure_keeps_full_pdf(demo, tmp_path, monkeypatch, capsys):
    real = build.write_pdf

    def boom(html, path):
        if path.name.endswith("_summary.pdf"):
            raise RuntimeError("no browser for the summary")
        real(html, path)

    monkeypatch.setattr(build, "write_pdf", boom)
    out = tmp_path / "out"
    assert run(demo, out, "rash") == 1
    assert (out / "rash" / "Sam_Example_rash.pdf").exists()
    assert not (out / "rash" / "Sam_Example_rash_summary.pdf").exists()
    assert "wrote" in capsys.readouterr().out


def test_over_one_page_fails_that_audience_only(demo, tmp_path, capsys):
    # Only gp gets the long asks, so rash's summary still fits.
    asks = [f"Invented request number {i}, long enough to fill most of a line on the page."
            for i in range(100)]
    edit(demo, "record/audiences.yaml", lambda d: d["audiences"]["gp"].update(asks=asks, max_pages=9))
    out = tmp_path / "out"
    assert run(demo, out, "all") == 1
    gp = out / "gp"
    assert not (gp / "Sam_Example_gp_summary.pdf").exists()
    assert (gp / "Sam_Example_gp.pdf").exists()
    assert (gp / "Sam_Example_gp.md").exists() and (gp / "Sam_Example_gp.txt").exists()
    assert (out / "rash" / "Sam_Example_rash_summary.pdf").exists()
    assert (out / "personal" / "Sam_Example_personal.pdf").exists()
    captured = capsys.readouterr()
    assert "Sam_Example_gp_summary.pdf" in captured.err
    assert "pages" in captured.err and "shorten" in captured.err
    assert f"wrote {gp / 'Sam_Example_gp.pdf'}" in captured.out
    assert "failed: gp" in captured.err


def test_summary_pdf_matches_full_pdf_with_long_record(demo, tmp_path):
    """A long full document does not lengthen the summary."""
    def more(d):
        for i in range(40):
            d["items"].append({"area": f"Area {i}", "title": f"Invented symptom {i}",
                               "detail": [f"Detail for item {i}."], "for": ["all"]})
    edit(demo, "record/symptoms.yaml", more)
    edit(demo, "record/audiences.yaml", lambda d: d["audiences"]["rash"].update(max_pages=9))
    out = tmp_path / "out"
    assert run(demo, out, "rash") == 0
    assert page_count(out / "rash" / "Sam_Example_rash.pdf") > 1
    pdf = out / "rash" / "Sam_Example_rash_summary.pdf"
    assert page_count(pdf) == 1
    assert "Symptoms (41 entries)" in pdf_text(pdf).replace("\n", " ")


# An audience whose max_pages is 1 is already one page: no summary at all.

def one_page_rash(demo):
    edit(demo, "record/audiences.yaml", lambda d: d["audiences"]["rash"].update(max_pages=1))


def test_has_summary_rule(rec):
    assert has_summary(make_view(rec, "gp", TODAY))
    assert not has_summary(make_view(rec, "personal", TODAY))
    view = make_view(rec, "gp", TODAY)
    view.max_pages = 1
    assert not has_summary(view)
    with pytest.raises(ValueError):
        make_summary(view)


@pytest.mark.parametrize("pdf", [True, False])
def test_max_pages_one_gets_no_summary(demo, tmp_path, pdf):
    one_page_rash(demo)
    out = tmp_path / "out"
    paths = stale(out, "rash")
    assert run(demo, out, *([] if pdf else ["--no-pdf"]), "all") == 0
    assert not list((out / "rash").glob("*_summary*"))
    for p in paths:
        assert not p.exists()
    assert (out / "rash" / "Sam_Example_rash.md").exists()
    assert (out / "rash" / "Sam_Example_rash.pdf").exists() == pdf
    gp = sorted(p.name for p in (out / "gp").glob("*_summary*"))
    assert gp == sorted(f"Sam_Example_gp_summary{s}" for s in ((".md", ".pdf", ".txt") if pdf else (".md", ".txt")))
