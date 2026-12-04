import shutil
import subprocess
from datetime import date

import pytest

from medrec import build
from medrec.model import load
from medrec.pdf import check_pages, page_count, write_pdf
from medrec.render import to_html
from medrec.view import make_view

from conftest import DEMO, MARKERS, edit

TODAY = date(2026, 6, 1)


def pdf_text(path):
    return subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True, check=True).stdout


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("out")
    assert build.main(["--root", str(DEMO), "--out", str(out), "all"]) == 0
    return out


def long_record(root):
    """Add enough short entries to fill several pages, and limit gp to one page."""
    def more(d):
        for i in range(60):
            d["items"].append({
                "area": f"Area {i}",
                "title": f"Invented symptom number {i}",
                "detail": [f"First detail line for item {i}.",
                           f"Second detail line for item {i}, a little longer so it wraps "
                           "onto a second line on an A4 page with normal margins and font size."],
                "impact": f"Made-up impact number {i}.",
                "for": ["all"],
            })
    edit(root, "record/symptoms.yaml", more)
    edit(root, "record/audiences.yaml", lambda d: d["audiences"]["gp"].update(max_pages=1))


def test_html_escapes():
    rec = load(DEMO, today=TODAY)
    view = make_view(rec, "gp", TODAY)
    view.why = "<script>alert(1)</script>"
    view.sections[0][1][0]["text"] = "<b>bold</b> & co"
    html = to_html(view)
    assert "<script>alert" not in html
    assert "&lt;script&gt;" in html
    assert "&lt;b&gt;bold&lt;/b&gt; &amp; co" in html


def test_fixture_pdf_created(built):
    pdf = built / "gp" / "Sam_Example_gp.pdf"
    assert pdf.exists() and page_count(pdf) >= 1
    assert "Sam Example" in pdf_text(pdf)


@pytest.mark.parametrize("aud", ["gp", "rash", "additional"])
def test_markers_absent_from_professional_pdf(built, aud):
    text = pdf_text(built / aud / f"Sam_Example_{aud}.pdf")
    for m in MARKERS:
        assert m not in text


@pytest.mark.parametrize("aud", ["gp", "rash"])
def test_own_update_source_absent_from_professional_pdf(built, aud):
    text = pdf_text(built / aud / f"Sam_Example_{aud}.pdf")
    assert "My update" not in text
    assert "Own notes, 2026-03" in text


def test_own_update_source_in_personal_pdf(built):
    text = pdf_text(built / "personal" / "Sam_Example_personal.pdf")
    assert "My update, 2026-05-21" in text


def test_markers_present_in_personal_pdf(built):
    text = pdf_text(built / "personal" / "Sam_Example_personal.pdf")
    for m in MARKERS:
        assert m in text


@pytest.fixture(scope="module")
def long_pdf(tmp_path_factory):
    root = tmp_path_factory.mktemp("long") / "demo"
    shutil.copytree(DEMO, root)
    long_record(root)
    view = make_view(load(root, today=TODAY), "gp", TODAY)
    path = root.parent / "long.pdf"
    write_pdf(to_html(view), path)
    return path, view


def test_long_view_over_max_pages_warns(long_pdf):
    path, view = long_pdf
    assert page_count(path) >= 3
    errors, warnings = check_pages(path, view)
    assert any("max_pages" in w or "pages" in w for w in warnings)


def test_long_view_has_no_page_break_errors(long_pdf):
    path, view = long_pdf
    errors, _ = check_pages(path, view)
    assert errors == []


def test_check_pages_flags_split_paragraph(tmp_path):
    """A paragraph longer than a page must split, and the check reports it."""
    rec = load(DEMO, today=TODAY)
    view = make_view(rec, "gp", TODAY)
    view.sections[0][1][0]["text"] = " ".join(["This invented sentence is long enough to wrap."] * 250)
    path = tmp_path / "split.pdf"
    write_pdf(to_html(view), path)
    errors, _ = check_pages(path, view)
    assert any("mid-paragraph" in e for e in errors), errors


def test_no_pdf_writes_no_pdf(demo, tmp_path):
    out = tmp_path / "out"
    assert build.main(["--root", str(demo), "--out", str(out), "--no-pdf", "gp"]) == 0
    assert not list(out.rglob("*.pdf"))


def test_page_break_error_fails_that_audience(demo, tmp_path, monkeypatch, capsys):
    real = build.check_pages

    def fake(path, view):
        errors, warnings = real(path, view)
        return (errors + ["forced"] if view.audience == "rash" else errors), warnings

    monkeypatch.setattr(build, "check_pages", fake)
    out = tmp_path / "out"
    stale = out / "rash" / "Sam_Example_rash.pdf"
    stale.parent.mkdir(parents=True)
    stale.write_text("stale from an earlier run")
    assert build.main(["--root", str(demo), "--out", str(out), "all"]) == 1
    assert (out / "gp" / "Sam_Example_gp.pdf").exists()
    assert not stale.exists()
    assert "forced" in capsys.readouterr().err


def test_stale_pdf_removed_when_render_fails(demo, tmp_path, monkeypatch):
    def boom(html, path):
        raise RuntimeError("no browser")

    monkeypatch.setattr(build, "write_pdf", boom)
    out = tmp_path / "out"
    stale = out / "gp" / "Sam_Example_gp.pdf"
    stale.parent.mkdir(parents=True)
    stale.write_text("stale")
    assert build.main(["--root", str(demo), "--out", str(out), "gp"]) == 1
    assert not stale.exists()
