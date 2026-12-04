"""Results sheet: result detail, the sheet audience and the short line. All data is fictional."""

import subprocess
from datetime import date

import pytest
from conftest import DEMO, edit

from medrec import build
from medrec.appointments import build_appointment, new_appointment, updates_since
from medrec.model import RecordError, load
from medrec.pdf import check_pages, page_count
from medrec.render import _short_result, blocks, to_html, to_markdown, to_text
from medrec.view import (
    DETAILS_AVAILABLE,
    HAD_DETAIL,
    has_summary,
    make_summary,
    make_view,
)

TODAY = date(2026, 6, 1)
HEALTH = "record/health.yaml"
AUDS = "record/audiences.yaml"
ON_SHEET = "ZZ-DETAIL-MARKER"  # detail of a result the sheet holds
OFF_SHEET = "ZZ-OFFSHEET-DETAIL-MARKER"  # detail of a result only gp may see
FORMATS = (to_markdown, to_text, to_html)
PROFESSIONAL = ("gp", "rash")


@pytest.fixture(scope="module")
def rec():
    return load(DEMO, today=TODAY)


def errors_for(root):
    with pytest.raises(RecordError) as exc:
        load(root, today=TODAY)
    return exc.value.errors


def results(view):
    return dict(view.sections).get("results", [])


def by_name(view, name):
    return next(i for i in results(view) if i["name"] == name)


def add_result(**fields):
    def change(d):
        d["results"].append({"name": "Invented check", "status": "received", **fields})
    return change


# Validation (model.py)

def test_fixture_loads_with_detail_and_sheet(rec):
    panel = next(e for e in rec.entries["results"] if e.data["name"] == "Example blood panel")
    assert len(panel.data["detail"]) == 2
    sheet = rec.audiences["additional"]
    assert sheet.sheet is True and sheet.why == "" and sheet.asks == []
    assert rec.audiences["gp"].sheet is False


@pytest.mark.parametrize("detail, words", [
    ("one line", "detail must be a list"),
    ([], "at least one line"),
    (["fine", ""], "detail[1]"),
    (["fine", "   "], "detail[1]"),
    ([5.8], "detail[0]"),
    ([{"Free level": "15"}], "detail[0]"),
])
def test_bad_detail_rejected(demo, detail, words):
    edit(demo, HEALTH, add_result(summary="Done.", detail=detail))
    errs = errors_for(demo)
    assert any("Invented check" in e and words in e for e in errs), errs


def test_detail_needs_summary(demo):
    edit(demo, HEALTH, add_result(detail=["A made-up line."]))
    errs = errors_for(demo)
    assert any("Invented check" in e and "needs a summary" in e for e in errs), errs


def test_detail_only_on_results(demo):
    # Other sections keep their own rules: therapies have no detail field.
    edit(demo, HEALTH, lambda d: d["therapies"][0].update(detail=["x"]))
    assert any("unknown field 'detail'" in e for e in errors_for(demo))


@pytest.mark.parametrize("value", ["yes", 1, "true", None])
def test_sheet_must_be_boolean(demo, value):
    edit(demo, AUDS, lambda d: d["audiences"]["additional"].update(sheet=value))
    errs = errors_for(demo)
    assert any("additional" in e and "sheet must be true or false" in e for e in errs), errs


def test_sheet_false_needs_why_and_asks(demo):
    edit(demo, AUDS, lambda d: d["audiences"]["additional"].update(sheet=False))
    errs = errors_for(demo)
    assert any("why is required" in e for e in errs)
    assert any("asks is required" in e for e in errs)


@pytest.mark.parametrize("field", ["title", "sections", "max_pages"])
def test_sheet_still_needs_title_sections_max_pages(demo, field):
    edit(demo, AUDS, lambda d: d["audiences"]["additional"].pop(field))
    assert any(f"{field} is required" in e for e in errors_for(demo))


def test_sheet_may_have_why_and_asks(demo):
    edit(demo, AUDS, lambda d: d["audiences"]["additional"].update(why="Invented reason.", asks=["Ask."]))
    view = make_view(load(demo, today=TODAY), "additional", TODAY)
    assert "Invented reason." in to_text(view) and "Ask." in to_text(view)


# Visibility (view.py)

def test_sheet_view_keeps_detail(rec):
    view = make_view(rec, "additional", TODAY)
    assert view.sheet is True
    panel = by_name(view, "Example blood panel")
    assert any(ON_SHEET in line for line in panel["detail"])
    assert HAD_DETAIL not in panel and DETAILS_AVAILABLE not in panel


def test_personal_view_keeps_detail(rec):
    view = make_view(rec, "personal", TODAY)
    assert by_name(view, "Example blood panel")["detail"]
    assert by_name(view, "Pretend hormone check")["detail"]
    assert HAD_DETAIL not in repr(view)


@pytest.mark.parametrize("aud", PROFESSIONAL)
def test_professional_view_drops_detail_and_marks_it(rec, aud):
    view = make_view(rec, aud, TODAY)
    assert ON_SHEET not in repr(view) and OFF_SHEET not in repr(view)
    panel = by_name(view, "Example blood panel")
    assert "detail" not in panel
    assert panel[HAD_DETAIL] is True and panel[DETAILS_AVAILABLE] is True
    plain = by_name(view, "Example test")
    assert HAD_DETAIL not in plain and DETAILS_AVAILABLE not in plain


def test_details_available_only_when_on_sheet(rec):
    hormone = by_name(make_view(rec, "gp", TODAY), "Pretend hormone check")
    assert hormone[HAD_DETAIL] is True and hormone[DETAILS_AVAILABLE] is False


def test_hidden_entry_absent_from_sheet(rec):
    view = make_view(rec, "additional", TODAY)
    assert "Pretend hormone check" not in [i["name"] for i in results(view)]
    assert OFF_SHEET not in repr(view)


def test_no_details_promised_by_sheet_without_results(demo):
    edit(demo, AUDS, lambda d: d["audiences"]["additional"].update(sections=["conditions"]))
    panel = by_name(make_view(load(demo, today=TODAY), "gp", TODAY), "Example blood panel")
    assert panel[HAD_DETAIL] is True and panel[DETAILS_AVAILABLE] is False


def test_no_details_promised_without_any_sheet(demo):
    edit(demo, AUDS, lambda d: d["audiences"]["additional"].update(
        sheet=False, why="Invented.", asks=["Invented."]))
    rec = load(demo, today=TODAY)
    panel = by_name(make_view(rec, "gp", TODAY), "Example blood panel")
    assert panel[DETAILS_AVAILABLE] is False
    # The former sheet is now an ordinary document and loses the detail too.
    assert "detail" not in by_name(make_view(rec, "additional", TODAY), "Example blood panel")


def test_marks_never_on_other_sections_detail(rec):
    view = make_view(rec, "gp", TODAY)
    for section, items in view.sections:
        if section != "results":
            assert not any(HAD_DETAIL in i for i in items)
    diag = dict(view.sections)["diagnoses"]
    assert any(i.get("detail") for i in diag), "diagnoses keep their own detail"


def test_sheet_has_no_summary(rec):
    view = make_view(rec, "additional", TODAY)
    assert not has_summary(view)
    with pytest.raises(ValueError):
        make_summary(view)
    assert has_summary(make_view(rec, "gp", TODAY))


def test_summary_unaffected_by_marks(rec):
    s = make_summary(make_view(rec, "gp", TODAY))
    assert ("results", 4) in s.left_out
    assert HAD_DETAIL not in repr(s.sections)


# The short line (render.py)

@pytest.mark.parametrize("item, line", [
    ({"summary": "Example blood tests done", "date": "2026-08-24"},
     "Example blood tests done, latest August 2026."),
    ({"summary": "Invented tests done.", "date": "2026-08-24"},
     "Invented tests done, latest August 2026."),
    ({"summary": "Invented tests done", "date": "2026-03"}, "Invented tests done, latest March 2026."),
    ({"summary": "Invented tests done", "date": "2025"}, "Invented tests done, latest 2025."),
    ({"summary": "Invented tests done"}, "Invented tests done."),
    ({"summary": "Invented tests done."}, "Invented tests done."),
    ({"summary": "Invented tests done!", "date": "2025"}, "Invented tests done! Latest 2025."),
    ({"summary": "Invented tests booked", "status": "pending", "due": "2027-01-15"},
     "Invented tests booked, pending, due 15 January 2027."),
    ({"summary": "Invented tests booked", "status": "pending", "due": "2027-01"},
     "Invented tests booked, pending, due January 2027."),
    ({"summary": "Invented tests booked", "status": "pending"}, "Invented tests booked, pending."),
    ({"summary": "Repeat invented tests", "status": "pending", "date": "2026-02", "due": "2027"},
     "Repeat invented tests, latest February 2026 (pending, due 2027)."),
])
def test_short_line(item, line):
    item = {"name": "Invented name", "status": "received", **item, HAD_DETAIL: True}
    assert _short_result({**item, DETAILS_AVAILABLE: False}) == line
    assert _short_result({**item, DETAILS_AVAILABLE: True}) == f"{line} Details available."


def test_short_line_is_the_whole_entry(rec):
    doc = blocks(make_view(rec, "gp", TODAY))
    shown = [b for b in doc if b[0] == "entry" and b[1].startswith("Example blood tests done")]
    assert shown == [("entry", "Example blood tests done, latest April 2026. Details available. "
                               "(Source: Clinic letter, 2026-05)", [])]
    hormone = [b for b in doc if b[0] == "entry" and b[1].startswith("Pretend hormone")]
    assert hormone == [("entry", "Pretend hormone tests done, latest 2025.", [])]


def test_own_update_source_still_hidden_on_short_line(demo):
    edit(demo, HEALTH, add_result(summary="Invented tests done", date="2026-01",
                                  detail=["Invented line."], source="My update, 2026-01-02"))
    text = to_text(make_view(load(demo, today=TODAY), "gp", TODAY))
    line = next(l for l in text.splitlines() if "Invented tests done" in l)
    assert line == "* Invented tests done, latest January 2026. Details available."
    assert "My update" not in text


@pytest.mark.parametrize("fmt", FORMATS)
def test_own_update_source_hidden_on_sheet(demo, fmt):
    edit(demo, HEALTH, add_result(summary="Invented tests done", detail=["Invented line."],
                                  source="My update, 2026-01-02"))
    rec = load(demo, today=TODAY)
    assert "My update" not in fmt(make_view(rec, "additional", TODAY))
    assert "Invented line." in fmt(make_view(rec, "additional", TODAY))
    assert "My update, 2026-01-02" in fmt(make_view(rec, "personal", TODAY))


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("aud", PROFESSIONAL)
def test_detail_absent_from_professional_formats(rec, aud, fmt):
    text = fmt(make_view(rec, aud, TODAY))
    assert ON_SHEET not in text and OFF_SHEET not in text
    assert "Made-up marker" not in text and "Invented level" not in text
    assert "Example blood tests done, latest April 2026. Details available." in text


@pytest.mark.parametrize("fmt", FORMATS)
def test_unmarked_detail_never_rendered_for_professional(rec, fmt):
    # Belt and braces: a detail that reached a gp view by mistake is still not printed.
    view = make_view(rec, "gp", TODAY)
    by_name(view, "Example test")["detail"] = ["ZZ-INJECTED-DETAIL"]
    assert "ZZ-INJECTED-DETAIL" not in fmt(view)


@pytest.mark.parametrize("fmt", FORMATS)
def test_sheet_document(rec, fmt):
    text = fmt(make_view(rec, "additional", TODAY))
    assert ON_SHEET in text and OFF_SHEET not in text
    assert "Details available" not in text
    assert "Why I am here" not in text and "What I am asking for" not in text
    # The short summary is not repeated beside its detail; plain results are unchanged.
    assert "Example blood tests done" not in text
    assert "Within the normal range." in text


def test_sheet_entry_lines(rec):
    doc = blocks(make_view(rec, "additional", TODAY))
    panel = next(b for b in doc if b[0] == "entry" and b[1].startswith("Example blood panel"))
    assert panel == ("entry", "Example blood panel (received) (Source: Clinic letter, 2026-05)",
                     ["Date: 2026-04-23",
                      f"Made-up marker A: 4.2 units (range 1.0-5.0), {ON_SHEET}",
                      "Made-up marker B: lower than the example limit"])


def test_personal_entry_lines(rec):
    doc = blocks(make_view(rec, "personal", TODAY))
    panel = next(b for b in doc if b[0] == "entry" and b[1].startswith("Example blood panel"))
    assert panel[2] == ["Date: 2026-04-23", "Summary: Example blood tests done.",
                        f"Made-up marker A: 4.2 units (range 1.0-5.0), {ON_SHEET}",
                        "Made-up marker B: lower than the example limit",
                        "Private note: Invented private thought ZZ-PRIVATE-NOTE-MARKER"]


def test_html_escapes_detail(demo):
    edit(demo, HEALTH, add_result(summary="Done", detail=["<b>level</b> <7.7 & more"]))
    html = to_html(make_view(load(demo, today=TODAY), "additional", TODAY))
    assert "<b>level" not in html and "&lt;b&gt;level&lt;/b&gt; &lt;7.7 &amp; more" in html


# Build and appointments

def run(root, out, *args):
    return build.main(["--root", str(root), "--out", str(out), *args])


def test_build_files(tmp_path):
    out = tmp_path / "out"
    assert run(DEMO, out, "--no-pdf", "all") == 0
    names = sorted(p.name for p in (out / "additional").iterdir())
    assert names == ["Sam_Example_additional.md", "Sam_Example_additional.txt", "omitted.txt"]
    for aud in PROFESSIONAL:
        for path in (out / aud).iterdir():
            text = path.read_text()
            assert ON_SHEET not in text and OFF_SHEET not in text, path.name
    for path in (out / "additional").glob("Sam_Example_*"):
        assert ON_SHEET in path.read_text() and OFF_SHEET not in path.read_text()
    personal = (out / "personal" / "Sam_Example_personal.md").read_text()
    assert ON_SHEET in personal and OFF_SHEET in personal
    assert "Pretend hormone check" in (out / "additional" / "omitted.txt").read_text()


def test_appointment_sheet_has_no_detail(demo, tmp_path):
    rec = load(demo, today=TODAY)
    lines = updates_since(rec, "gp", "2025-01-01")
    assert "Result received: Example blood tests done (2026-04-23)" in lines
    assert "Result received: Pretend hormone tests done (2025)" in lines
    assert "Result received: Example test (2026-06)" in lines  # no detail: name as before
    folder = new_appointment(rec, "gp", "2026-07-01")  # no earlier gp appointment: no updates yet
    edit(demo, f"appointments/{folder.name}/prep.yaml",
         lambda d: d.update(updates=updates_since(rec, "gp", "2025-01-01")))
    written = build_appointment(rec, folder, tmp_path / "out", pdf=True)
    for path in written:
        text = path.read_text() if path.suffix != ".pdf" else subprocess.run(
            ["pdftotext", str(path), "-"], capture_output=True, text=True, check=True).stdout
        assert "Example blood tests done" in text
        assert ON_SHEET not in text and OFF_SHEET not in text and "Made-up marker" not in text


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("out")
    assert run(DEMO, out, "additional") == 0
    assert run(DEMO, out, "gp") == 0
    return out


def pdf_text(path):
    return subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True, check=True).stdout


def test_sheet_pdf_built(built, rec):
    pdf = built / "additional" / "Sam_Example_additional.pdf"
    assert pdf.exists() and page_count(pdf) >= 1
    text = pdf_text(pdf)
    assert ON_SHEET in text and OFF_SHEET not in text
    assert not list((built / "additional").glob("*_summary*"))
    assert check_pages(pdf, make_view(rec, "additional", TODAY))[0] == []


def test_gp_pdf_has_short_line_only(built):
    text = " ".join(pdf_text(built / "gp" / "Sam_Example_gp.pdf").split())
    assert "Example blood tests done, latest April 2026. Details available." in text
    assert ON_SHEET not in text and OFF_SHEET not in text
    summary = pdf_text(built / "gp" / "Sam_Example_gp_summary.pdf")
    assert ON_SHEET not in summary


def test_long_sheet_breaks_cleanly(demo, tmp_path):
    """Many results with detail: the sheet runs over pages and still passes the break check."""
    def more(d):
        for i in range(30):
            d["results"].append({
                "name": f"Invented panel {i}", "status": "received", "date": f"2025-{i % 12 + 1:02d}",
                "summary": f"Invented tests {i} done",
                "detail": [f"Made-up line {n} for panel {i}: {n}.{i} units (range 1.0-9.0)"
                           for n in range(1, 2 + i % 4)]})
    edit(demo, HEALTH, more)
    edit(demo, AUDS, lambda d: d["audiences"]["additional"].update(max_pages=9))
    out = tmp_path / "out"
    assert run(demo, out, "additional") == 0
    assert page_count(out / "additional" / "Sam_Example_additional.pdf") > 1
    assert run(demo, out, "gp") == 0  # gp's results section is now long too, in short lines


# Appointments are never with a results sheet

def test_no_appointment_with_sheet(demo):
    rec = load(demo, today=TODAY)
    with pytest.raises(KeyError, match="results sheet") as exc:
        new_appointment(rec, "additional", "2026-07-01")
    assert "gp" in str(exc.value) and "use one of: gp, rash)" in str(exc.value)
    assert not (demo / "appointments").exists()


def test_no_sheet_build_from_hand_written_prep(demo, tmp_path):
    folder = demo / "appointments" / "2026-07-01-additional"
    folder.mkdir(parents=True)
    (folder / "prep.yaml").write_text("date: 2026-07-01\naudience: additional\n")
    with pytest.raises(KeyError, match="results sheet"):
        build_appointment(load(demo, today=TODAY), folder, tmp_path / "out", pdf=False)
    assert not (tmp_path / "out").exists()


def test_appt_cli_refuses_sheet_and_hides_it(demo, capsys):
    from medrec import appt
    root = ["--root", str(demo)]
    assert appt.main(root + ["new", "--with", "additional", "--date", "2026-07-01"]) == 2
    assert "results sheet" in capsys.readouterr().err
    assert appt.main(root + ["new", "--with", "dentist", "--date", "2026-07-01"]) == 2
    err = capsys.readouterr().err
    assert "use one of: gp, rash)" in err and "additional" not in err


@pytest.mark.parametrize("summary, shown", [
    ("Invented tests done.", "Invented tests done"),
    ("Invented tests done:", "Invented tests done"),
    ("Invented tests done!", "Invented tests done!"),
    ("Invented tests clear?", "Invented tests clear?"),
])
def test_update_line_punctuation(demo, summary, shown):
    edit(demo, HEALTH, add_result(summary=summary, date="2026-01", detail=["Invented line."]))
    lines = updates_since(load(demo, today=TODAY), "gp", "2026-01-01")
    assert f"Result received: {shown} (2026-01)" in lines
