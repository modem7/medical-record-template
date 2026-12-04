"""Configurable health ID label. All data is fictional."""

from datetime import date

import pytest
import yaml

from medrec.appointments import read_prep, sheet_blocks
from medrec.model import RecordError, load
from medrec.render import (markdown_from_blocks, summary_to_html, summary_to_markdown,
                           summary_to_text, text_from_blocks, to_html, to_markdown,
                           to_text)
from medrec.view import make_summary, make_view

from conftest import edit

TODAY = date(2026, 6, 1)
PROFILE = "record/profile.yaml"


def set_profile(root, **keys):
    def change(d):
        d.pop("nhs_number", None)
        d.pop("health_id", None)
        d.update(keys)
    edit(root, PROFILE, change)


def sheet_texts(root, rec):
    folder = root / "appointments" / "2026-07-01-gp"
    folder.mkdir(parents=True)
    data = {"date": "2026-07-01", "audience": "gp", "who": "", "updates": [], "questions": [],
            "bring": []}
    (folder / "prep.yaml").write_text(yaml.safe_dump(data, sort_keys=False))
    doc = sheet_blocks(rec, read_prep(folder))
    return [markdown_from_blocks(doc), text_from_blocks(doc)]


def all_texts(root):
    """Full document, one-page summary and appointment sheet, as markdown and text."""
    rec = load(root, today=TODAY)
    view = make_view(rec, "gp", TODAY)
    summary = make_summary(view)
    return [to_markdown(view), to_text(view), summary_to_markdown(summary),
            summary_to_text(summary)] + sheet_texts(root, rec)


def test_nhs_number_still_works(demo):
    set_profile(demo, nhs_number="999 000 0001")
    rec = load(demo, today=TODAY)
    assert rec.health_id == ("NHS number", "999 000 0001")


def test_health_id_with_label_everywhere(demo):
    set_profile(demo, health_id={"label": "Health number", "number": "A1"})
    assert load(demo, today=TODAY).health_id == ("Health number", "A1")
    texts = all_texts(demo)
    assert len(texts) == 6
    for text in texts:
        line = next(l for l in text.splitlines() if "Health number" in l)
        assert "A1" in line
        assert "NHS number" not in text


def test_health_id_label_defaults_to_nhs_number(demo):
    set_profile(demo, health_id={"number": "A1"})
    assert load(demo, today=TODAY).health_id == ("NHS number", "A1")


def test_both_keys_is_error(demo):
    set_profile(demo, nhs_number="999 000 0001", health_id={"number": "A1"})
    with pytest.raises(RecordError) as exc:
        load(demo, today=TODAY)
    message = str(exc.value)
    assert "nhs_number" in message and "health_id" in message and "one" in message


@pytest.mark.parametrize("value, reason", [
    ({"label": "Health number"}, "health_id: number is required"),
    ({"label": "Health number", "number": ""}, "health_id: number is required"),
    ("A1", "health_id must be a mapping"),
    (["A1"], "health_id must be a mapping"),
    ({"label": "Health number", "number": "A1", "issuer": "Example"},
     "health_id: unknown field 'issuer'"),
    ({"number": 12}, "health_id: number must be text"),
    ({"number": ["A1"]}, "health_id: number must be text"),
    ({"number": {"a": 1}}, "health_id: number must be text"),
    ({"number": date(2026, 1, 1)}, "health_id: number must be text"),
    ({"label": ["Health number"], "number": "A1"}, "health_id: label must be text"),
    ({"label": {"a": "b"}, "number": "A1"}, "health_id: label must be text"),
    ({"label": 7, "number": "A1"}, "health_id: label must be text"),
])
def test_bad_health_id_is_error(demo, value, reason):
    set_profile(demo, health_id=value)
    with pytest.raises(RecordError) as exc:
        load(demo, today=TODAY)
    errs = [e for e in exc.value.errors if "health_id" in e]
    assert len(errs) == 1
    assert reason in errs[0]
    if "must be text" in reason:
        assert "double quotes" in errs[0]


def test_unquoted_leading_zero_number_is_error(demo):
    path = demo / PROFILE
    data = yaml.safe_load(path.read_text())
    data.pop("nhs_number", None)
    data.pop("health_id", None)
    text = yaml.safe_dump(data, sort_keys=False) + "health_id:\n  number: 0012\n"
    path.write_text(text)
    with pytest.raises(RecordError) as exc:
        load(demo, today=TODAY)
    assert any("health_id: number must be text" in e for e in exc.value.errors)


def test_bad_label_and_number_both_reported(demo):
    set_profile(demo, health_id={"label": 1, "number": 2})
    with pytest.raises(RecordError) as exc:
        load(demo, today=TODAY)
    errs = exc.value.errors
    assert any("label must be text" in e for e in errs)
    assert any("number must be text" in e for e in errs)


def test_null_label_defaults_to_nhs_number(demo):
    set_profile(demo, health_id={"label": None, "number": "A1"})
    assert load(demo, today=TODAY).health_id == ("NHS number", "A1")


def test_newlines_in_health_id_collapse_to_spaces(demo):
    set_profile(demo, health_id={"label": "Health\nnumber\n", "number": "A1\n B2"})
    assert load(demo, today=TODAY).health_id == ("Health number", "A1 B2")


def test_nhs_number_stays_lenient(demo):
    set_profile(demo, nhs_number=9990000001)
    assert load(demo, today=TODAY).health_id == ("NHS number", "9990000001")


def test_custom_label_reaches_html(demo):
    set_profile(demo, health_id={"label": "Health number", "number": "A1"})
    rec = load(demo, today=TODAY)
    view = make_view(rec, "gp", TODAY)
    for html in (to_html(view), summary_to_html(make_summary(view))):
        assert "Health number" in html
        assert "A1" in html
        assert "NHS number" not in html


def test_neither_key_has_no_line(demo):
    set_profile(demo)
    assert load(demo, today=TODAY).health_id is None
    for text in all_texts(demo):
        assert "NHS number" not in text
        assert "999 000 0001" not in text
