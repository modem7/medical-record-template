"""Ready-made how_i_work sentences. All data is fictional."""

from datetime import date
from pathlib import Path

import pytest
import yaml

from medrec.model import RecordError, load
from medrec.options import load_options
from medrec.view import make_view

from conftest import edit

TODAY = date(2026, 6, 1)
OPTIONS_FILE = Path(__file__).parent.parent / "medrec" / "options.yaml"
NO_PHONE = "Please do not phone me if there is another way."


def set_how_i_work(root, items):
    def change(d):
        d["how_i_work"] = items
    edit(root, "record/profile.yaml", change)


def add_communication(root):
    def change(d):
        d["audiences"]["communication"] = {
            "title": "How to communicate with me",
            "why": "So reception and clinic staff know what helps.",
            "asks": ["Read this before contacting me."],
            "sections": ["how_i_work"],
            "max_pages": 1,
        }
    edit(root, "record/audiences.yaml", change)


def texts(view, section):
    for name, items in view.sections:
        if name == section:
            return [i.get("text") for i in items]
    return []


def errors_of(root):
    with pytest.raises(RecordError) as exc:
        load(root, today=TODAY)
    return exc.value.errors


def test_choice_resolves_to_sentence_on_communication_sheet(demo):
    set_how_i_work(demo, [{"choice": "contact-no-phone", "for": ["all"]},
                          {"text": "My own sentence."}])
    add_communication(demo)
    rec = load(demo, today=TODAY)
    first = rec.entries["how_i_work"][0]
    assert first.data["text"] == NO_PHONE
    assert "choice" not in first.data
    assert NO_PHONE in texts(make_view(rec, "communication", TODAY), "how_i_work")


def test_text_and_choice_together_is_an_error(demo):
    set_how_i_work(demo, [{"text": "My own sentence.", "choice": "contact-phone"}])
    errs = errors_of(demo)
    assert len(errs) == 1
    assert "text" in errs[0] and "choice" in errs[0]


def test_unknown_choice_lists_valid_ids(demo):
    set_how_i_work(demo, [{"choice": "no-such-choice"}])
    errs = errors_of(demo)
    assert len(errs) == 1
    assert "no-such-choice" in errs[0]
    for key in load_options():
        assert key in errs[0]


def test_choice_must_be_text(demo):
    set_how_i_work(demo, [{"choice": ["contact-phone"]}])
    errs = errors_of(demo)
    assert len(errs) == 1
    assert "choice" in errs[0]


def test_null_choice_with_text_is_plain_text(demo):
    set_how_i_work(demo, [{"choice": None, "text": "My own sentence."}])
    rec = load(demo, today=TODAY)
    entry = rec.entries["how_i_work"][0]
    assert entry.data["text"] == "My own sentence."
    assert "choice" not in entry.data


def test_null_choice_alone_needs_text(demo):
    set_how_i_work(demo, [{"choice": None}])
    errs = errors_of(demo)
    assert len(errs) == 1
    assert "text is required" in errs[0]


@pytest.mark.parametrize("item, reason", [
    ({"choice": "no-such-choice"}, "unknown choice"),
    ({"choice": ["contact-phone"]}, "choice must be one ready-made id"),
    ({"choice": "contact-phone", "text": "Mine."}, "not both"),
])
def test_choice_error_still_reports_other_problems(demo, item, reason):
    set_how_i_work(demo, [{**item, "colour": "red", "for": ["nobody"]}])
    errs = errors_of(demo)
    assert len(errs) == 3
    assert any(reason in e for e in errs)
    assert any("unknown field 'colour'" in e for e in errs)
    assert any("nobody" in e for e in errs)


def test_choice_keeps_private_note_source_and_for(demo):
    set_how_i_work(demo, [{"choice": "contact-no-phone", "private_note": "Own note.",
                           "source": "Own notes", "for": ["gp"]}])
    entry = load(demo, today=TODAY).entries["how_i_work"][0]
    assert entry.data["text"] == NO_PHONE
    assert entry.data["private_note"] == "Own note."
    assert entry.data["source"] == "Own notes"
    assert "for" not in entry.data
    assert entry.audiences == ("gp",)
    assert entry.marked


def test_neither_text_nor_choice_keeps_existing_error(demo):
    set_how_i_work(demo, [{"source": "Own notes"}])
    errs = errors_of(demo)
    assert any("text is required" in e for e in errs)


def test_choice_on_other_section_is_unknown_field(demo):
    def change(d):
        d["summary"] = [{"choice": "contact-phone"}]
    edit(demo, "record/profile.yaml", change)
    errs = errors_of(demo)
    assert any("unknown field 'choice'" in e for e in errs)


def test_choice_kept_private_shows_only_in_personal(demo):
    set_how_i_work(demo, [{"choice": "help-time", "for": []}])
    add_communication(demo)
    rec = load(demo, today=TODAY)
    sentence = load_options()["help-time"]
    assert sentence in texts(make_view(rec, "personal", TODAY), "how_i_work")
    for aud in rec.audiences:
        assert sentence not in texts(make_view(rec, aud, TODAY), "how_i_work")


def test_load_options_shape():
    options = load_options()
    assert len(options) == 17
    assert all(isinstance(v, str) and v.strip() for v in options.values())
    raw = yaml.safe_load(OPTIONS_FILE.read_text(encoding="utf-8"))
    ids = [c["id"] for g in raw["groups"] for c in g["choices"]]
    assert len(ids) == len(set(ids)) == 17
    assert list(options) == ids


def test_load_options_returns_a_copy():
    load_options()["contact-phone"] = "changed"
    assert load_options()["contact-phone"] == "Phoning me is fine."
