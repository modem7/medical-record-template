"""Refreshing pdfs/ (pdfs.py). All data is fictional."""

import shutil
import tempfile
from datetime import date

import pytest
import yaml

from medrec import appointments, build, pdfs
from medrec.model import load

from conftest import DEMO

STALE = ("Sam_Example_gp.pdf", "old-folder/Sam_Example_dentist.pdf", "notes.txt")
OUT_MARKER = "ZZ-OUT-MARKER"


def add_prep(root, day, audience):
    folder = root / "appointments" / f"{day}-{audience}"
    folder.mkdir(parents=True)
    data = {"date": day, "audience": audience, "who": "", "updates": [], "questions": ["Q?"], "bring": []}
    (folder / "prep.yaml").write_text(yaml.safe_dump(data, sort_keys=False))
    return folder


def prepare(root):
    """Two appointments, stale files in pdfs/ and a marker in out/."""
    add_prep(root, "2026-07-01", "gp")
    add_prep(root, "2026-07-02", "rash")
    for rel in STALE:
        path = root / "pdfs" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("stale")
    (root / "out").mkdir()
    (root / "out" / "keep.txt").write_text(OUT_MARKER)


def snapshot(folder):
    return {str(p.relative_to(folder)): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


@pytest.fixture
def private_tmp(tmp_path, monkeypatch):
    """Send pdfs.py's temporary folder somewhere we can check is emptied."""
    tmp = tmp_path / "systmp"
    tmp.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(tmp))
    return tmp


@pytest.fixture(scope="module")
def refreshed(tmp_path_factory):
    """One real build of the demo fixture."""
    base = tmp_path_factory.mktemp("pdfs")
    root = base / "demo"
    shutil.copytree(DEMO, root)
    prepare(root)
    systmp = base / "systmp"
    systmp.mkdir()
    saved = tempfile.tempdir
    tempfile.tempdir = str(systmp)
    try:
        assert pdfs.main(["--root", str(root)]) == 0
    finally:
        tempfile.tempdir = saved
    return root, systmp


def test_layout(refreshed):
    root, _ = refreshed
    out = root / "pdfs"
    assert sorted(p.name for p in out.iterdir()) == ["gp", "personal", "rash", "test-results"]
    assert sorted(p.name for p in (out / "gp").iterdir()) == [
        "Sam_Example_2026-07-01-gp.pdf", "Sam_Example_gp.pdf", "Sam_Example_gp_summary.pdf",
        "omitted.txt"]
    assert sorted(p.name for p in (out / "test-results").iterdir()) == [
        "Sam_Example_additional.pdf", "omitted.txt"]
    assert sorted(p.name for p in (out / "personal").iterdir()) == ["Sam_Example_personal.pdf"]


def test_appointment_sheets_go_to_their_audience(refreshed):
    root, _ = refreshed
    assert (root / "pdfs" / "rash" / "Sam_Example_2026-07-02-rash.pdf").is_file()
    assert not (root / "pdfs" / "appointments").exists()


def test_only_pdfs_and_no_stale_files(refreshed):
    root, _ = refreshed
    files = [p for p in (root / "pdfs").rglob("*") if p.is_file()]
    assert files and all(p.suffix == ".pdf" or p.name == "omitted.txt" for p in files)
    assert all(p.read_bytes().startswith(b"%PDF") for p in files if p.suffix == ".pdf")
    for rel in STALE:
        assert not (root / "pdfs" / rel).exists()
    assert not (root / "pdfs" / "old-folder").exists()


def test_omitted_list_saved_beside_pdfs(refreshed, tmp_path):
    root, _ = refreshed
    record = load(root)
    written = build.build_one(record, "gp", tmp_path, False, date.today())
    omitted = [p for p in written if p.name == "omitted.txt"]
    assert len(omitted) == 1
    assert (root / "pdfs" / "gp" / "omitted.txt").read_bytes() == omitted[0].read_bytes()
    assert not (root / "pdfs" / "personal" / "omitted.txt").exists()


def test_out_untouched_and_temp_removed(refreshed):
    root, systmp = refreshed
    assert snapshot(root / "out") == {"keep.txt": OUT_MARKER.encode()}
    assert list(systmp.iterdir()) == []
    assert sorted(p.name for p in root.iterdir() if p.name.startswith(".")) == []


def test_prints_what_was_written(demo, private_tmp, monkeypatch, capsys):
    monkeypatch.setattr(build, "write_pdf", fake_pdf)
    monkeypatch.setattr(build, "check_pages", lambda path, view: ([], []))
    monkeypatch.setattr(build, "page_count", lambda path: 1)
    assert pdfs.main(["--root", str(demo)]) == 0
    printed = capsys.readouterr().out
    assert "wrote pdfs/test-results/Sam_Example_additional.pdf" in printed
    assert str(private_tmp) not in printed
    assert not (demo / "out").exists()


def fake_pdf(html, path):
    path.write_bytes(b"%PDF-fake")


# Failures leave pdfs/ unchanged.

def failing_run(root, private_tmp):
    prepare(root)
    before = snapshot(root / "pdfs")
    out_before = snapshot(root / "out")
    code = pdfs.main(["--root", str(root)])
    assert snapshot(root / "pdfs") == before
    assert snapshot(root / "out") == out_before
    assert list(private_tmp.iterdir()) == []
    assert [p.name for p in root.iterdir() if p.name.startswith(".")] == []
    return code


def boom(*args, **kwargs):
    raise RuntimeError("forced failure")


def test_document_failure_leaves_pdfs(demo, private_tmp, monkeypatch, capsys):
    monkeypatch.setattr(build, "write_pdf", boom)
    monkeypatch.setattr(appointments, "write_pdf", boom)
    assert failing_run(demo, private_tmp) == 1
    assert "pdfs/ left unchanged" in capsys.readouterr().err


def test_appointment_failure_alone_leaves_pdfs(demo, private_tmp, monkeypatch, capsys):
    monkeypatch.setattr(build, "write_pdf", fake_pdf)
    monkeypatch.setattr(build, "check_pages", lambda path, view: ([], []))
    monkeypatch.setattr(build, "page_count", lambda path: 1)
    monkeypatch.setattr(appointments, "write_pdf", boom)
    assert failing_run(demo, private_tmp) == 1
    err = capsys.readouterr().err
    assert "appointments/2026-07-02-rash" in err and "error: gp:" not in err


def test_summary_too_long_leaves_pdfs(demo, private_tmp, monkeypatch):
    monkeypatch.setattr(build, "write_pdf", fake_pdf)
    monkeypatch.setattr(build, "check_pages", lambda path, view: ([], []))
    monkeypatch.setattr(build, "page_count", lambda path: 2)
    monkeypatch.setattr(appointments, "write_pdf", fake_pdf)
    monkeypatch.setattr(appointments, "check_blocks", lambda *a: ([], []))
    assert failing_run(demo, private_tmp) == 1


def test_invalid_record_leaves_pdfs(demo, private_tmp, capsys):
    path = demo / "record" / "team.yaml"
    data = yaml.safe_load(path.read_text())
    data["items"][0]["shoe"] = "big"
    path.write_text(yaml.safe_dump(data, sort_keys=False))
    assert failing_run(demo, private_tmp) == 2
    assert "shoe" in capsys.readouterr().err


def test_bad_prep_leaves_pdfs(demo, private_tmp, capsys):
    (add_prep(demo, "2026-08-01", "gp") / "prep.yaml").write_text("date: soon\n")
    assert failing_run(demo, private_tmp) == 2
    assert "2026-08-01-gp/prep.yaml" in capsys.readouterr().err


@pytest.mark.parametrize("audience", ["dentist", "personal", "additional"])
def test_unknown_appointment_audience_fails(demo, private_tmp, monkeypatch, capsys, audience):
    monkeypatch.setattr(build, "write_pdf", boom)  # must fail before any rendering
    add_prep(demo, "2026-08-01", audience)
    assert failing_run(demo, private_tmp) == 2
    err = capsys.readouterr().err
    assert f"2026-08-01-{audience}/prep.yaml" in err and "forced failure" not in err
