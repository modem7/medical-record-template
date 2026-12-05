import subprocess
from datetime import date

import pytest
import yaml

from medrec import appt, build
from medrec.appointments import (build_appointment, list_appointments, new_appointment,
                                 previous_appointment, updates_since)
from medrec.model import RecordError, load

from conftest import MARKERS, edit

TODAY = date(2026, 6, 1)
OUTCOME_MARKER = "ZZ-OUTCOME-MARKER"


def rec_of(root):
    return load(root, today=TODAY)


def add_prep(root, day, audience, **extra):
    folder = root / "appointments" / f"{day}-{audience}"
    folder.mkdir(parents=True)
    data = {"date": day, "audience": audience, "who": "", "updates": [], "questions": [], "bring": []}
    data.update(extra)
    (folder / "prep.yaml").write_text(yaml.safe_dump(data, sort_keys=False))
    return folder


def test_new_creates_folder_and_files(demo):
    folder = new_appointment(rec_of(demo), "gp", "2026-07-01", "Dr Fictional")
    assert folder == demo / "appointments" / "2026-07-01-gp"
    prep = yaml.safe_load((folder / "prep.yaml").read_text())
    assert prep == {"date": "2026-07-01", "audience": "gp", "who": "Dr Fictional",
                    "updates": [], "questions": [], "bring": []}
    outcome = (folder / "outcome.md").read_text()
    for heading in ("What was said", "Decisions", "Actions"):
        assert f"## {heading}" in outcome


def test_second_new_fails_and_changes_nothing(demo):
    rec = rec_of(demo)
    folder = new_appointment(rec, "gp", "2026-07-01")
    (folder / "outcome.md").write_text("kept\n")
    before = {p.name: p.read_text() for p in folder.iterdir()}
    with pytest.raises(FileExistsError):
        new_appointment(rec, "gp", "2026-07-01", "Someone else")
    assert {p.name: p.read_text() for p in folder.iterdir()} == before


def test_previous_is_latest_same_audience_before(demo):
    add_prep(demo, "2026-03-01", "gp")
    add_prep(demo, "2026-05-20", "gp")
    add_prep(demo, "2026-06-25", "rash")
    add_prep(demo, "2026-09-01", "gp")
    prev = previous_appointment(demo, "gp", "2026-07-01")
    assert prev.date == "2026-05-20"
    folder = new_appointment(rec_of(demo), "gp", "2026-07-01")
    updates = yaml.safe_load((folder / "prep.yaml").read_text())["updates"]
    assert updates == updates_since(rec_of(demo), "gp", "2026-05-20")
    assert updates


def test_no_previous_gives_empty_updates(demo):
    add_prep(demo, "2026-03-01", "rash")
    folder = new_appointment(rec_of(demo), "gp", "2026-07-01")
    assert yaml.safe_load((folder / "prep.yaml").read_text())["updates"] == []


def test_partial_dates_since(demo):
    def change(d):
        d["items"][0]["started"] = "2026-05"
        d["items"][2]["started"] = "2026-04"
    edit(demo, "record/medications.yaml", change)
    lines = updates_since(rec_of(demo), "gp", "2026-05-20")
    assert "Started Examplamine (2026-05)" in lines
    assert not any("Placebex" in l for l in lines)


def test_changes_after_since_only(demo):
    lines = updates_since(rec_of(demo), "gp", "2026-06-15")
    assert "Dose changed: Examplamine to 2 tablets daily (2026-07)" in lines
    assert not any("1 tablet daily" in l for l in lines)
    assert not any(l.startswith("Started Examplamine") for l in lines)


def test_update_lines(demo):
    lines = updates_since(rec_of(demo), "gp", "2026-05-02")
    assert lines == [
        "Started Examplamine (2026-05)",
        "Result received: Example test (2026-06)",
        "Stopped Otheramine (2026-06-02)",
        "Dose changed: Examplamine to 2 tablets daily (2026-07)",
    ]


def test_hidden_and_private_never_appear(demo):
    edit(demo, "record/medications.yaml",
         lambda d: d["items"][4].update(started="2026-06", private_note="x " + MARKERS[0]))
    lines = updates_since(rec_of(demo), "gp", "2026-01-01")
    assert not any("Demodrine" in l for l in lines)
    assert not any(MARKERS[0] in l for l in lines)
    # Sampleol is gp only.
    edit(demo, "record/medications.yaml", lambda d: d["items"][3].update(started="2026-06"))
    assert any("Sampleol" in l for l in updates_since(rec_of(demo), "gp", "2026-01-01"))
    assert not any("Sampleol" in l for l in updates_since(rec_of(demo), "rash", "2026-01-01"))


def pdf_text(path):
    return subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True, check=True).stdout


def test_build_sheet_and_outcome_never_leaks(demo, tmp_path):
    folder = add_prep(demo, "2026-07-01", "gp", who="Dr Fictional",
                      updates=["Started Examplamine (2026-05)"],
                      questions=["Is the dose right?"], bring=["Medication list"])
    (folder / "outcome.md").write_text(f"## What was said\n\n{OUTCOME_MARKER}\n")
    out = tmp_path / "out"
    paths = build_appointment(rec_of(demo), folder, out, pdf=True)
    assert sorted(p.suffix for p in paths) == [".md", ".pdf", ".txt"]
    assert all(p.parent == out / "appointments" / "2026-07-01-gp" for p in paths)
    md = next(p for p in paths if p.suffix == ".md").read_text()
    for part in ("Sam Example", "1990-01-01", "999 000 0001", "2026-07-01", "Dr Fictional",
                 "Started Examplamine (2026-05)", "Is the dose right?", "Medication list"):
        assert part in md
    assert "Sam Example" in pdf_text(next(p for p in paths if p.suffix == ".pdf"))
    assert build.main(["--root", str(demo), "--out", str(out), "all"]) == 0
    for path in out.rglob("*"):
        if path.is_file():
            text = pdf_text(path) if path.suffix == ".pdf" else path.read_text()
            assert OUTCOME_MARKER not in text, path


def test_main_new_and_list(demo, capsys):
    root = ["--root", str(demo)]
    assert appt.main(root + ["new", "--with", "gp", "--date", "2026-03-01"]) == 0
    assert appt.main(root + ["new", "--with", "rash", "--date", "2026-08-01", "--who", "Dr Placeholder"]) == 0
    assert appt.main(root + ["new", "--with", "gp", "--date", "2026-05-20"]) == 0
    capsys.readouterr()
    assert appt.main(root + ["list"]) == 0
    lines = [l for l in capsys.readouterr().out.splitlines() if l.strip()]
    assert [l.split()[0] for l in lines] == ["2026-08-01", "2026-05-20", "2026-03-01"]
    assert [a.date for a in list_appointments(demo)] == ["2026-08-01", "2026-05-20", "2026-03-01"]


def test_main_build(demo, tmp_path):
    root = ["--root", str(demo)]
    assert appt.main(root + ["new", "--with", "gp", "--date", "2026-07-01"]) == 0
    out = tmp_path / "out"
    assert appt.main(root + ["build", "2026-07-01-gp", "--out", str(out), "--no-pdf"]) == 0
    files = sorted(p.name for p in (out / "appointments" / "2026-07-01-gp").iterdir())
    assert files == ["Sam_Example_2026-07-01-gp.md", "Sam_Example_2026-07-01-gp.txt"]


@pytest.mark.parametrize("args", [
    ["new", "--with", "dentist", "--date", "2026-07-01"],
    ["new", "--with", "personal", "--date", "2026-07-01"],
    ["new", "--with", "gp", "--date", "2026-07"],
    ["new", "--with", "gp", "--date", "July"],
])
def test_main_rejects(demo, args):
    assert appt.main(["--root", str(demo)] + args) == 2
    assert not (demo / "appointments").exists()


def test_main_second_new_fails(demo):
    root = ["--root", str(demo)]
    assert appt.main(root + ["new", "--with", "gp", "--date", "2026-07-01"]) == 0
    assert appt.main(root + ["new", "--with", "gp", "--date", "2026-07-01"]) == 2


def test_unknown_prep_key_is_error(demo, tmp_path):
    folder = add_prep(demo, "2026-07-01", "gp", mood="fine")
    with pytest.raises(RecordError) as exc:
        list_appointments(demo)
    assert "mood" in str(exc.value)
    with pytest.raises(RecordError):
        build_appointment(rec_of(demo), folder, tmp_path / "out", pdf=False)
    assert appt.main(["--root", str(demo), "list"]) == 2


def test_prep_partial_date_is_error(demo):
    add_prep(demo, "2026-07-01", "gp")
    edit(demo, "appointments/2026-07-01-gp/prep.yaml", lambda d: d.update(date="2026-07"))
    with pytest.raises(RecordError):
        list_appointments(demo)


def test_first_change_overlapping_start_is_not_a_change(demo):
    edit(demo, "record/medications.yaml", lambda d: d["items"][0].update(started="2026-05-10"))
    lines = updates_since(rec_of(demo), "gp", "2026-05-02")
    assert "Started Examplamine (2026-05-10)" in lines
    assert not any("to 1 tablet daily" in l for l in lines)
    assert "Dose changed: Examplamine to 2 tablets daily (2026-07)" in lines


def test_failed_sheet_pdf_is_deleted(demo, tmp_path, monkeypatch):
    import medrec.appointments as appointments
    folder = add_prep(demo, "2026-07-01", "gp", questions=["Anything else?"])
    monkeypatch.setattr(appointments, "check_blocks", lambda path, doc, mp: (["forced"], []))
    out = tmp_path / "out"
    with pytest.raises(Exception):
        build_appointment(rec_of(demo), folder, out, pdf=True)
    assert not list(out.rglob("*.pdf"))


def test_sheet_never_shows_private_note(demo, tmp_path):
    from medrec.appointments import read_prep, sheet_blocks
    folder = add_prep(demo, "2026-07-01", "gp", updates=["Started Examplamine (2026-05)"])
    doc = sheet_blocks(rec_of(demo), read_prep(folder))
    assert not any(b[0] == "entry" for b in doc)
    assert "private_note" not in repr(doc) and MARKERS[0] not in repr(doc)


def test_sheet_never_shows_own_update_source(demo):
    from medrec.appointments import read_prep, sheet_blocks
    from medrec.render import markdown_from_blocks, text_from_blocks
    add_prep(demo, "2020-01-01", "gp")
    folder = new_appointment(rec_of(demo), "gp", "2026-07-01")
    doc = sheet_blocks(rec_of(demo), read_prep(folder))
    assert any("Placebex" in line for line in read_prep(folder).updates)
    for text in (markdown_from_blocks(doc), text_from_blocks(doc)):
        assert "My update" not in text and "Source" not in text


@pytest.mark.parametrize("day", ["\uff12\uff10\uff12\uff16-07-01", "2026-07-\u0660\u0661"])
def test_new_refuses_digits_that_are_not_ascii(demo, day):
    with pytest.raises(ValueError):
        new_appointment(rec_of(demo), "gp", day)
    assert not (demo / "appointments").exists()
