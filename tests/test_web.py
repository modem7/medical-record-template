"""Building a copy on GitHub (web.py). All data is fictional.

Every run passes --root with a folder under tmp_path, never the repository.
"""

import re
import shutil
from pathlib import Path

import pytest
import yaml
from conftest import edit

from medrec import appointments, build, pdfs, web
from medrec.model import load

REPO = Path(__file__).resolve().parent.parent
# starter/ is at the top of a copy, or under public/ in the source layout.
STARTER = REPO / "starter" if (REPO / "starter").is_dir() else REPO / "public" / "starter"


def run(root):
    return web.main(["--root", str(root)])


def request(root, text):
    path = root / web.REQUEST
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def report(root):
    return (root / web.REPORT).read_text(encoding="utf-8")


def snapshot(folder):
    return {str(p.relative_to(folder)): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def add_prep(root, day, audience):
    folder = root / "appointments" / f"{day}-{audience}"
    folder.mkdir(parents=True)
    data = {"date": day, "audience": audience, "who": "", "updates": [], "questions": [], "bring": []}
    (folder / "prep.yaml").write_text(yaml.safe_dump(data, sort_keys=False))
    return folder


def set_due(root, due):
    """Give every action and result with a due date this one."""
    def change(key):
        def apply(data):
            for item in data.get(key) or []:
                if "due" in item:
                    item["due"] = due
        return apply
    edit(root, "record/actions.yaml", change("items"))
    edit(root, "record/health.yaml", change("results"))


def fake_pdf(html, path):
    path.write_bytes(b"%PDF-fake")


@pytest.fixture
def fast(monkeypatch):
    """Skip the browser: write small fake PDFs that pass every check."""
    monkeypatch.setattr(build, "write_pdf", fake_pdf)
    monkeypatch.setattr(build, "check_pages", lambda path, view: ([], []))
    monkeypatch.setattr(build, "page_count", lambda path: 1)
    monkeypatch.setattr(appointments, "write_pdf", fake_pdf)
    monkeypatch.setattr(appointments, "check_blocks", lambda *a: ([], []))


@pytest.fixture
def clean(demo, fast):
    """The demo record with nothing past its due date."""
    set_due(demo, "2099-12")
    return demo


GOOD = "date: 2026-08-01\naudience: gp\nwho: Dr Example\n"


# ---------- the blank starter ----------


def test_blank_starter(tmp_path):
    root = tmp_path / "copy"
    shutil.copytree(STARTER, root)
    assert run(root) == 0
    assert (root / web.REQUEST).read_text(encoding="utf-8") == web.BLANK
    built = [p for p in (root / "pdfs").rglob("*.pdf")]
    assert built and all(p.read_bytes().startswith(b"%PDF") for p in built)
    assert not (root / web.REPORT).exists()


def test_blank_request_is_valid_yaml_with_empty_values():
    assert yaml.safe_load(web.BLANK) == {"date": None, "audience": None, "who": None}


def test_run_twice_changes_nothing(clean):
    assert run(clean) == 0
    req = (clean / web.REQUEST).read_bytes()
    folders = sorted((clean / "appointments").iterdir())
    assert run(clean) == 0
    assert (clean / web.REQUEST).read_bytes() == req
    assert sorted((clean / "appointments").iterdir()) == folders
    assert not (clean / web.REPORT).exists()


def test_run_twice_with_a_failure_keeps_the_same_report(clean):
    request(clean, "date: 2026-08-01\naudience: dentist\n")
    assert run(clean) == 1
    first = report(clean)
    assert run(clean) == 1
    assert report(clean) == first


@pytest.mark.parametrize("text", ["", "# only a comment\n", "date:\naudience:\nwho:\n",
                                  "date: ''\naudience: ' '\n"])
def test_empty_request_does_nothing(clean, text):
    path = request(clean, text)
    assert run(clean) == 0
    assert path.read_text(encoding="utf-8") == text
    assert [p.name for p in (clean / "appointments").iterdir()] == ["new.yaml"]


# ---------- good requests ----------


def test_good_request(clean):
    request(clean, GOOD)
    assert run(clean) == 0
    folder = clean / "appointments" / "2026-08-01-gp"
    assert sorted(p.name for p in folder.iterdir()) == ["outcome.md", "prep.yaml"]
    prep = yaml.safe_load((folder / "prep.yaml").read_text())
    assert prep["who"] == "Dr Example" and prep["updates"] == []
    assert (clean / web.REQUEST).read_text(encoding="utf-8") == web.BLANK
    assert (clean / "pdfs" / "gp" / "Sam_Example_2026-08-01-gp.pdf").is_file()
    assert not (clean / web.REPORT).exists()


def test_date_as_text_and_no_who(clean):
    request(clean, "date: '2026-08-01'\naudience: rash\n")
    assert run(clean) == 0
    prep = yaml.safe_load((clean / "appointments" / "2026-08-01-rash" / "prep.yaml").read_text())
    assert prep["who"] == ""
    assert (clean / "pdfs" / "rash" / "Sam_Example_2026-08-01-rash.pdf").is_file()


def test_request_after_an_earlier_appointment_fills_updates(clean):
    add_prep(clean, "2026-05-20", "gp")
    request(clean, "date: 2026-07-01\naudience: gp\n")
    assert run(clean) == 0
    prep = yaml.safe_load((clean / "appointments" / "2026-07-01-gp" / "prep.yaml").read_text())
    expected = appointments.updates_since(load(clean), "gp", "2026-05-20")
    assert expected and prep["updates"] == expected


# ---------- bad requests ----------

BAD = {
    "invalid yaml": ("date: [2026\n", "not valid YAML"),
    "impossible date": ("date: 2026-13-01\naudience: gp\n", "date is not a real date"),
    "not a mapping": ("- 2026-08-01\n- gp\n", "must hold date, audience and who"),
    "unknown key": ("date: 2026-08-01\naudience: gp\nwhen: soon\n", "unknown field 'when'"),
    "missing date": ("audience: gp\n", "date is required"),
    "missing audience": ("date: 2026-08-01\n", "audience is required"),
    "audience is a list": ("date: 2026-08-01\naudience: [gp]\n", "audience must be"),
    "bad date": ("date: soon\naudience: gp\n", "date: not a date"),
    "partial date": ("date: 2026-08\naudience: gp\n", "full date"),
    "unknown audience": ("date: 2026-08-01\naudience: dentist\n", "unknown audience 'dentist'"),
    "personal": ("date: 2026-08-01\naudience: personal\n", "unknown audience 'personal'"),
    "results sheet": ("date: 2026-08-01\naudience: additional\n", "results sheet"),
    "folder exists": ("date: 2026-08-01\naudience: gp\n", "appointments/2026-08-01-gp already exists"),
}


@pytest.mark.parametrize("case", list(BAD))
def test_bad_request(clean, case):
    text, problem = BAD[case]
    if case == "folder exists":
        add_prep(clean, "2026-08-01", "gp")
    path = request(clean, text)
    folders = sorted(p.name for p in (clean / "appointments").iterdir())
    assert run(clean) == 1
    assert path.read_text(encoding="utf-8") == text
    assert sorted(p.name for p in (clean / "appointments").iterdir()) == folders
    assert (clean / "pdfs" / "gp" / "Sam_Example_gp.pdf").is_file()
    text = report(clean)
    assert problem in text
    assert web.REQUEST_FAILED in text and web.FAILED not in text


def test_request_when_the_record_does_not_load(clean):
    edit(clean, "record/team.yaml", lambda d: d["items"][0].update(shoe="big"))
    path = request(clean, GOOD)
    assert run(clean) == 1
    assert path.read_text(encoding="utf-8") == GOOD
    assert not (clean / "appointments" / "2026-08-01-gp").exists()
    assert not (clean / "pdfs").exists()
    text = report(clean)
    assert "the record has problems" in text and "shoe" in text and web.FAILED in text


def test_request_file_is_left_byte_for_byte(clean):
    raw = b"# my note\r\ndate: soon\r\naudience: gp   \r\n"
    path = clean / web.REQUEST
    path.parent.mkdir(parents=True)
    path.write_bytes(raw)
    assert run(clean) == 1
    assert path.read_bytes() == raw


def test_request_that_is_not_utf8(clean):
    raw = b"date: 2026-08-01\naudience: gp\nwho: Dr \xff\n"
    path = clean / web.REQUEST
    path.parent.mkdir(parents=True)
    path.write_bytes(raw)
    assert run(clean) == 1
    assert path.read_bytes() == raw
    text = report(clean)
    assert "not UTF-8 text" in text
    assert "not a real date" not in text


def test_impossible_date_in_another_field_names_that_field(clean):
    text = "date: 2026-08-01\naudience: gp\nwho: 2026-02-30\n"
    path = request(clean, text)
    assert run(clean) == 1
    assert path.read_text(encoding="utf-8") == text
    found = report(clean)
    assert "who looks like a date but is not a real date" in found
    assert "date is not a real date" not in found
    assert not (clean / "appointments" / "2026-08-01-gp").exists()


@pytest.mark.parametrize("dangling", [False, True])
def test_linked_request_is_refused_and_never_written(clean, tmp_path, dangling):
    target = tmp_path / "outside.yaml"
    if not dangling:
        target.write_text(GOOD, encoding="utf-8")
    (clean / "appointments").mkdir()
    (clean / web.REQUEST).symlink_to(target)
    assert run(clean) == 1
    assert (clean / web.REQUEST).is_symlink()
    if dangling:
        assert not target.exists()
    else:
        assert target.read_text(encoding="utf-8") == GOOD
    assert not (clean / "appointments" / "2026-08-01-gp").exists()
    text = report(clean)
    assert "is a link" in text
    assert web.REQUEST_FAILED in text


def test_linked_appointments_folder_is_refused(clean, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (clean / "appointments").symlink_to(outside)
    assert run(clean) == 1
    assert list(outside.iterdir()) == []
    assert "is a link" in report(clean)


# ---------- build failures and warnings ----------


def test_invalid_record_keeps_old_pdfs(clean):
    assert run(clean) == 0
    before = snapshot(clean / "pdfs")
    edit(clean, "record/team.yaml", lambda d: d["items"][0].update(shoe="big"))
    assert run(clean) == 1
    assert snapshot(clean / "pdfs") == before
    text = report(clean)
    assert web.FAILED in text and "record/team.yaml" in text and "shoe" in text
    assert str(clean) not in text


def test_warning_only(demo, fast):
    set_due(demo, "2099-12")
    edit(demo, "record/actions.yaml", lambda d: d["items"][0].update(due="2020-01"))
    assert run(demo) == 0
    text = report(demo)
    assert web.WARNINGS in text and "past its due date 2020-01" in text
    assert "Fix the problems" not in text and "wrote " not in text
    assert (demo / "pdfs" / "gp" / "Sam_Example_gp.pdf").is_file()


def test_clean_run_after_a_failure_removes_the_report(clean):
    request(clean, "date: soon\naudience: gp\n")
    assert run(clean) == 1
    assert (clean / web.REPORT).exists()
    request(clean, web.BLANK)
    assert run(clean) == 0
    assert not (clean / web.REPORT).exists()


def test_build_raises_unexpectedly(clean, monkeypatch):
    def boom(argv):
        raise RuntimeError("forced failure")
    monkeypatch.setattr(pdfs, "main", boom)
    assert run(clean) == 1
    text = report(clean)
    assert web.CRASHED in text and "forced failure" in text


def test_request_raises_unexpectedly(clean, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("forced request failure")
    monkeypatch.setattr(appointments, "new_appointment", boom)
    path = request(clean, GOOD)
    assert run(clean) == 1
    assert path.read_text(encoding="utf-8") == GOOD
    assert "forced request failure" in report(clean)
    assert (clean / "pdfs" / "gp" / "Sam_Example_gp.pdf").is_file()


def test_backticks_cannot_close_the_fence_early(clean, monkeypatch):
    def noisy(argv):
        print("error: a ``` b ```` c")
        return 1
    monkeypatch.setattr(pdfs, "main", noisy)
    assert run(clean) == 1
    text = report(clean)
    block = re.search(r"^(`{3,})text\n(.*?)\n\1$", text, re.MULTILINE | re.DOTALL)
    assert block and len(block.group(1)) == 5
    assert block.group(2) == "error: a ``` b ```` c"


@pytest.mark.parametrize("text, mark", [("plain", "```"), ("a ``` b", "````"), ("`", "```")])
def test_fence(text, mark):
    assert web.fence(text) == f"{mark}text\n{text}\n{mark}"


def test_report_has_no_timestamp(clean):
    request(clean, "date: soon\naudience: gp\n")
    run(clean)
    assert not re.search(r"\d{2}:\d{2}", report(clean))


# ---------- first use: copy the blank starter ----------


def test_start_copies_the_starter(tmp_path):
    assert web.main(["--root", str(tmp_path), "--start", "--starter", str(STARTER)]) == 0
    assert (tmp_path / "record" / "profile.yaml").is_file()
    assert (tmp_path / "documents" / "index.yaml").is_file()


@pytest.mark.parametrize("present", ["record", "index", "record-link", "documents-file"])
def test_start_refuses_when_anything_is_in_the_way(tmp_path, present):
    if present == "record":
        (tmp_path / "record").mkdir()
    elif present == "index":
        (tmp_path / "documents").mkdir()
        (tmp_path / "documents" / "index.yaml").write_text("documents: []\n")
    elif present == "record-link":
        (tmp_path / "record").symlink_to(tmp_path / "nowhere")
    else:
        (tmp_path / "documents").write_text("not a folder\n")
    before = sorted(p.name for p in tmp_path.iterdir())
    assert web.main(["--root", str(tmp_path), "--start", "--starter", str(STARTER)]) == 1
    assert sorted(p.name for p in tmp_path.iterdir()) == before
    if present != "record":
        assert not (tmp_path / "record").exists() or (tmp_path / "record").is_symlink()


def test_start_keeps_an_existing_documents_folder(tmp_path):
    (tmp_path / "documents").mkdir()
    (tmp_path / "documents" / "letter.txt").write_text("kept\n")
    assert web.main(["--root", str(tmp_path), "--start", "--starter", str(STARTER)]) == 0
    assert (tmp_path / "documents" / "letter.txt").read_text() == "kept\n"


def test_start_refuses_without_a_starter(tmp_path):
    assert web.main(["--root", str(tmp_path / "copy"), "--start",
                     "--starter", str(tmp_path / "none")]) == 1
    assert not (tmp_path / "copy").exists()
