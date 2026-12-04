from datetime import date

import pytest

from medrec.model import load
from medrec.render import omitted_text, to_html, to_markdown, to_text
from medrec.view import Omission, make_view, omissions

from conftest import DEMO, MARKERS

TODAY = date(2026, 6, 1)


@pytest.fixture(scope="module")
def rec():
    return load(DEMO, today=TODAY)


def order(text, *parts):
    """Each part appears after the one before it."""
    at = 0
    for p in parts:
        found = text.find(p, at)
        assert found >= 0, f"{p!r} not found after position {at}"
        at = found + len(p)


@pytest.mark.parametrize("fmt", [to_markdown, to_text])
def test_document_order(rec, fmt):
    text = fmt(make_view(rec, "gp", TODAY))
    order(text, "Summary for my GP", "Sam Example", "1990-01-01", "999 000 0001", "2026-06-01",
          "Why I am here", "Review of the itchy elbows", "What I am asking for", "Chase the outstanding",
          "Summary", "Itchy elbows most evenings", "Diagnoses", "How I work best", "Symptoms",
          "Things to chase", "Medications", "Conditions", "Results", "Care team", "Supporting documents")


def test_health_id_omitted_when_unset(rec):
    view = make_view(rec, "gp", TODAY)
    view.health_id = None
    assert "NHS number" not in to_markdown(view)
    assert "NHS number" not in to_text(view)


@pytest.mark.parametrize("fmt", [to_markdown, to_text])
def test_source_printed(rec, fmt):
    text = fmt(make_view(rec, "gp", TODAY))
    line = next(l for l in text.splitlines() if "Examplamine" in l and "Exampla)" in l)
    assert "Clinic letter, 2026-05" in line


@pytest.mark.parametrize("fmt", [to_markdown, to_text, to_html])
@pytest.mark.parametrize("aud", ["gp", "rash"])
def test_own_update_source_hidden_from_professionals(rec, fmt, aud):
    text = fmt(make_view(rec, aud, TODAY))
    assert "Itchy elbows most evenings" in text
    assert "My update" not in text
    assert "Own notes, 2026-03" in text


@pytest.mark.parametrize("fmt", [to_markdown, to_text, to_html])
def test_own_update_source_kept_in_personal(rec, fmt):
    text = fmt(make_view(rec, "personal", TODAY))
    assert "(Source: My update, 2026-05-21)" in text
    assert "(Source: My update, 2026-05-20)" in text
    assert "Own notes, 2026-03" in text


@pytest.mark.parametrize("fmt", [to_markdown, to_text])
def test_unconfirmed_marker(rec, fmt):
    text = fmt(make_view(rec, "gp", TODAY))
    line = next(l for l in text.splitlines() if "Repeat prescription for Placebex" in l)
    assert "(status unconfirmed)" in line
    other = next(l for l in text.splitlines() if "Chase referral" in l)
    assert "unconfirmed" not in other


@pytest.mark.parametrize("fmt", [to_markdown, to_text])
def test_medications_grouped_current_first(rec, fmt):
    text = fmt(make_view(rec, "gp", TODAY))
    order(text, "Current", "Examplamine", "As needed", "Placebex", "Planned", "Sampleol", "Tried", "Otheramine")


def test_empty_values_print_nothing(rec):
    view = make_view(rec, "gp", TODAY)
    text = to_markdown(view) + to_text(view)
    assert "None" not in text
    assert ": \n" not in text and not any(l.rstrip().endswith(":") and "Due" in l for l in text.splitlines())


@pytest.mark.parametrize("aud", ["gp", "rash", "additional"])
@pytest.mark.parametrize("fmt", [to_markdown, to_text, to_html])
def test_markers_absent_professional(rec, aud, fmt):
    text = fmt(make_view(rec, aud, TODAY))
    for m in MARKERS:
        assert m not in text


@pytest.mark.parametrize("fmt", [to_markdown, to_text])
def test_markers_present_personal(rec, fmt):
    text = fmt(make_view(rec, "personal", TODAY))
    for m in MARKERS:
        assert m in text


def test_personal_has_no_empty_why_headings(rec):
    text = to_markdown(make_view(rec, "personal", TODAY))
    assert "Why I am here" not in text and "What I am asking for" not in text


def test_omitted_text_grouped_unmarked_first(rec):
    text = omitted_text(omissions(rec, "gp"))
    order(text, "Never marked", "Cold toes on some evenings", "Hidden", "Demodrine",
          "Section not in this document", "Work", "Done", "Fill in the patient questionnaire")


def test_omitted_text_empty():
    assert "Nothing" in omitted_text([])
    assert "Never marked" not in omitted_text([Omission("team", "X", "hidden")])


@pytest.mark.parametrize("aud", ["gp", "rash", "additional"])
def test_renderers_drop_private_note_even_if_present(rec, aud):
    from medrec.render import to_html
    view = make_view(rec, aud, TODAY)
    view.sections[0][1][0]["private_note"] = "ZZ-INJECTED-MARKER"
    view.sections[-1][1][0]["private_note"] = "ZZ-INJECTED-MARKER"
    for fmt in (to_markdown, to_text, to_html):
        assert "ZZ-INJECTED-MARKER" not in fmt(view)
        assert "Private note" not in fmt(view)
