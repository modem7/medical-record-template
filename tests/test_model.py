from datetime import date

import pytest

from medrec.model import SECTIONS, RecordError, load

from conftest import DEMO, edit

MEDS = "record/medications.yaml"


def errors_for(root, today=None):
    with pytest.raises(RecordError) as exc:
        load(root, today=today)
    return exc.value.errors


def test_demo_loads():
    rec = load(DEMO, today=date(2026, 6, 1))
    assert rec.name == "Sam Example"
    assert rec.dob == "1990-01-01"
    assert set(rec.entries) == set(SECTIONS)
    assert all(rec.entries[s] for s in SECTIONS), "fixture needs an entry in every section"
    assert set(rec.audiences) == {"gp", "rash", "additional"}


def test_dates_become_strings():
    rec = load(DEMO, today=date(2026, 6, 1))
    med = rec.entries["medications"][0].data
    assert med["started"] == "2026-05"
    assert med["changes"][0]["date"] == "2026-05"
    diag = rec.entries["diagnoses"][0].data
    assert diag["since"] == "2019"


def test_effective_audiences_and_marked():
    rec = load(DEMO, today=date(2026, 6, 1))
    sym = {e.data["title"]: e for e in rec.entries["symptoms"]}
    assert sym["Stiff fingers in the morning"].audiences == ("gp",)
    assert sym["Stiff fingers in the morning"].marked
    assert sym["Cold toes on some evenings"].audiences == ()
    assert not sym["Cold toes on some evenings"].marked
    summary = rec.entries["summary"][0]
    assert summary.audiences == ("all",) and summary.marked
    hobby = rec.entries["background"][1]
    assert hobby.audiences == () and hobby.marked
    assert "for" not in hobby.data


def _set(path, value):
    def change(data):
        node = data
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = value
    return change


@pytest.mark.parametrize(
    "rel, path, value, words",
    [
        (MEDS, ("items", 0, "colour"), "blue", ["unknown field", "colour"]),
        (MEDS, ("items", 0, "for"), ["dentist"], ["unknown audience", "dentist"]),
        (MEDS, ("default_for",), ["dentist"], ["unknown audience", "dentist"]),
        ("record/audiences.yaml", ("audiences", "gp", "sections"), ["hobbies"], ["unknown section", "hobbies"]),
        (MEDS, ("items", 0, "status"), "maybe", ["unknown status", "maybe"]),
        (MEDS, ("items", 0, "started"), "May 2026", ["date", "May 2026"]),
    ],
)
def test_named_errors(demo, rel, path, value, words):
    edit(demo, rel, _set(path, value))
    errs = errors_for(demo)
    assert len(errs) == 1, errs
    assert rel in errs[0]
    for w in words:
        assert w in errs[0]


def test_error_names_entry(demo):
    edit(demo, MEDS, _set(("items", 0, "colour"), "blue"))
    assert "Examplamine" in errors_for(demo)[0]


def test_missing_required(demo):
    edit(demo, MEDS, lambda d: d["items"][0].pop("status"))
    errs = errors_for(demo)
    assert any("status" in e and "required" in e for e in errs)


@pytest.mark.parametrize("status", ["current", "as_needed"])
def test_current_with_stopped(demo, status):
    def change(d):
        d["items"][0]["status"] = status
        d["items"][0]["stopped"] = "2026-08"
    edit(demo, MEDS, change)
    assert any("stopped" in e for e in errors_for(demo))


def test_stopped_before_started(demo):
    def change(d):
        d["items"][1]["started"] = "2026-05-10"
        d["items"][1]["stopped"] = "2026-04"
    edit(demo, MEDS, change)
    assert any("earlier than" in e for e in errors_for(demo))


def test_stopped_same_month_accepted(demo):
    def change(d):
        d["items"][1]["started"] = "2026-05-10"
        d["items"][1]["stopped"] = "2026-05"
    edit(demo, MEDS, change)
    load(demo, today=date(2026, 6, 1))


def test_missing_document(demo):
    (demo / "documents" / "2026-05-clinic-letter.txt").unlink()
    errs = errors_for(demo)
    assert any("documents/index.yaml" in e and "2026-05-clinic-letter.txt" in e for e in errs)


def test_two_mistakes_listed_together(demo):
    edit(demo, MEDS, _set(("items", 0, "colour"), "blue"))
    edit(demo, "record/health.yaml", _set(("results", 0, "status"), "lost"))
    errs = errors_for(demo)
    assert len(errs) == 2
    assert any("colour" in e for e in errs) and any("lost" in e for e in errs)


def test_overdue_warnings(demo):
    edit(demo, "record/health.yaml", _set(("results", 1, "due"), "2026-01-01"))
    edit(demo, "record/actions.yaml", _set(("items", 0, "due"), "2026-01-01"))
    edit(demo, "record/actions.yaml", _set(("items", 1, "due"), "2026-01-01"))
    rec = load(demo, today=date(2026, 6, 1))
    assert len(rec.warnings) == 3
    assert any("Pretend scan" in w for w in rec.warnings)
    assert any("Chase referral" in w for w in rec.warnings)
    assert any("Repeat prescription" in w for w in rec.warnings)


def test_no_warning_when_due_could_be_today_or_later(demo):
    edit(demo, "record/health.yaml", _set(("results", 1, "due"), "2026-06"))
    rec = load(demo, today=date(2026, 6, 1))
    assert rec.warnings == []


def test_done_action_never_warns(demo):
    edit(demo, "record/actions.yaml", _set(("items", 2, "due"), "2026-01-01"))
    assert load(demo, today=date(2026, 6, 1)).warnings == []


@pytest.mark.parametrize("key", ["personal", "all", "check"])
def test_reserved_audience_names(demo, key):
    def change(d):
        d["audiences"][key] = dict(d["audiences"]["gp"])
    edit(demo, "record/audiences.yaml", change)
    assert any(key in e and "reserved" in e for e in errors_for(demo))


@pytest.mark.parametrize(
    "item",
    [{"dose": "3 tablets"}, {"date": "2026-08"}, {"date": "August", "dose": "3 tablets"}],
)
def test_bad_changes(demo, item):
    edit(demo, MEDS, lambda d: d["items"][0]["changes"].append(item))
    assert any("changes" in e for e in errors_for(demo))


REQUIRED = ["record/profile.yaml", "record/symptoms.yaml", "record/medications.yaml",
            "record/actions.yaml", "record/health.yaml", "record/team.yaml",
            "record/audiences.yaml", "documents/index.yaml"]


@pytest.mark.parametrize("rel", REQUIRED)
def test_missing_data_file(demo, rel):
    (demo / rel).unlink()
    assert any(rel in e and "missing" in e for e in errors_for(demo))


@pytest.mark.parametrize("rel", ["record/medication.yaml", "record/extra/notes.yml",
                                 "record/team.yml", "documents/index.yml", "documents/index-old.yaml"])
def test_stray_yaml_file(demo, rel):
    path = demo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("items: []\n")
    errs = errors_for(demo)
    assert any(rel in e and "not a known data file" in e for e in errs), errs


def test_other_documents_files_allowed(demo):
    (demo / "documents" / "2026-06-letter.yaml").write_text("not: read\n")
    load(demo, today=date(2026, 6, 1))


@pytest.mark.parametrize("text, words", [
    ("date: [2026\n", "not closed"),
    ("a: b: c\n", "colon is in the wrong place"),
    ("x:\n\t- 1\n", "tab was used"),
    ("a: 'open\n", "never closed"),
])
def test_yaml_problem_is_plain_words_with_a_line(text, words):
    import yaml

    from medrec.model import yaml_problem
    with pytest.raises(yaml.YAMLError) as caught:
        yaml.safe_load(text)
    message = yaml_problem(caught.value)
    assert words in message and "near line" in message
