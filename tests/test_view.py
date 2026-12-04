import os
from datetime import date

import pytest

from medrec.model import Entry, load
from medrec.view import omissions, make_view, visible

from conftest import DEMO, MARKERS

TODAY = date(2026, 6, 1)


@pytest.fixture(scope="module")
def rec():
    return load(DEMO, today=TODAY)


def labels(view, section):
    for name, items in view.sections:
        if name == section:
            return [i.get("title") or i.get("name") or i.get("text") or i.get("file") for i in items]
    return []


def e(audiences, marked=True):
    return Entry("symptoms", {"area": "a", "title": "t"}, tuple(audiences), marked)


# Rules from the spec, section "Visibility".

def test_rule1_for_decides(rec):
    assert visible(e(["gp"]), "gp")
    assert not visible(e(["gp"]), "rash")
    assert "Stiff fingers in the morning" in labels(make_view(rec, "gp", TODAY), "symptoms")
    assert "Stiff fingers in the morning" not in labels(make_view(rec, "rash", TODAY), "symptoms")


def test_rule2_default_for_applies(rec):
    # actions.yaml has default_for: [gp]; the open action has no own "for".
    assert "Chase referral to the example clinic" in labels(make_view(rec, "gp", TODAY), "actions")


def test_rule3_unmarked_is_personal_only(rec):
    assert not visible(e([], marked=False), "gp")
    assert visible(e([], marked=False), "personal")
    assert "Cold toes on some evenings" not in labels(make_view(rec, "gp", TODAY), "symptoms")
    assert "Cold toes on some evenings" in labels(make_view(rec, "personal", TODAY), "symptoms")


def test_rule4_all_and_empty(rec):
    assert visible(e(["all"]), "gp") and visible(e(["all"]), "rash")
    assert not visible(e([]), "gp")
    # Demodrine has for: [] in a file whose default is [all].
    assert "Demodrine" not in labels(make_view(rec, "gp", TODAY), "medications")
    assert "Examplamine" in labels(make_view(rec, "rash", TODAY), "medications")


def test_rule5_personal_sees_everything(rec):
    view = make_view(rec, "personal", TODAY)
    total = sum(len(items) for _, items in view.sections)
    assert total == sum(len(v) for v in rec.entries.values())
    assert any("private_note" in i for _, items in view.sections for i in items)
    assert [n for n, _ in view.notes] == ["research.md"]
    assert view.max_pages is None


def test_rule6_private_note_never_professional(rec):
    for aud in rec.audiences:
        view = make_view(rec, aud, TODAY)
        assert not any("private_note" in i for _, items in view.sections for i in items)


def test_professional_view_basics(rec):
    view = make_view(rec, "gp", TODAY)
    assert view.sections[0][0] == "summary"
    assert all(items for _, items in view.sections)
    assert view.notes == []
    assert view.max_pages == 2
    assert view.name == "Sam Example" and view.prepared == TODAY
    assert "Fill in the patient questionnaire" not in labels(view, "actions")


def test_unknown_audience(rec):
    with pytest.raises(KeyError):
        make_view(rec, "dentist", TODAY)


def test_omission_reasons(rec):
    gp = {(o.section, o.label): o.reason for o in omissions(rec, "gp")}
    assert gp[("symptoms", "Cold toes on some evenings")] == "unmarked"
    assert gp[("medications", "Demodrine")] == "hidden"
    assert gp[("background", "Work")] == "section not in this document"
    assert gp[("actions", "Fill in the patient questionnaire")] == "done"
    rash = {(o.section, o.label): o.reason for o in omissions(rec, "rash")}
    # Not visible beats section not listed.
    assert rash[("symptoms", "Stiff fingers in the morning")] == "hidden"
    assert rash[("team", "Jordan Placeholder")] == "unmarked"
    assert omissions(rec, "personal") == []


@pytest.mark.parametrize("aud", ["gp", "rash", "additional"])
def test_every_entry_in_view_or_omissions(rec, aud):
    view = make_view(rec, aud, TODAY)
    shown = [(s, i.get("title") or i.get("name") or i.get("text") or i.get("file"))
             for s, items in view.sections for i in items]
    left = [(o.section, o.label) for o in omissions(rec, aud)]
    every = [(s, e.data.get("title") or e.data.get("name") or e.data.get("text") or e.data.get("file"))
             for s, es in rec.entries.items() for e in es]
    assert sorted(shown + left) == sorted(every)
    assert not set(shown) & set(left)


@pytest.mark.skipif(os.geteuid() == 0, reason="root can read any file")
def test_professional_never_opens_notes(demo):
    note = demo / "notes" / "research.md"
    note.chmod(0)
    try:
        rec = load(demo, today=TODAY)
        view = make_view(rec, "gp", TODAY)
        assert view.notes == []
        with pytest.raises(PermissionError):
            make_view(rec, "personal", TODAY)
    finally:
        note.chmod(0o644)


@pytest.mark.parametrize("aud", ["gp", "rash", "additional"])
def test_repr_has_no_markers(rec, aud):
    text = repr(make_view(rec, aud, TODAY))
    for marker in MARKERS:
        assert marker not in text


def test_personal_repr_has_markers(rec):
    text = repr(make_view(rec, "personal", TODAY))
    for marker in MARKERS:
        assert marker in text


def test_own_update_source_dropped_from_professional_view(rec):
    items = dict(make_view(rec, "gp", TODAY).sections)
    placebex = next(i for i in items["medications"] if i["name"] == "Placebex")
    assert "source" not in placebex
    assert items["summary"][1]["source"] == "Own notes, 2026-03"
    personal = dict(make_view(rec, "personal", TODAY).sections)
    assert next(i for i in personal["medications"] if i["name"] == "Placebex")["source"] == "My update, 2026-05-20"
