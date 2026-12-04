import pytest

from medrec import build

from conftest import MARKERS, edit


def run(demo, out, *args):
    return build.main(["--root", str(demo), "--out", str(out), "--no-pdf", *args])


def handed_over(out, aud):
    """The documents given to a professional, not omitted.txt."""
    return [p for p in (out / aud).iterdir() if p.name.startswith("Sam_Example_")]


def test_single_audience_files(demo, tmp_path):
    out = tmp_path / "out"
    assert run(demo, out, "gp") == 0
    names = sorted(p.name for p in (out / "gp").iterdir())
    assert names == ["Sam_Example_gp.md", "Sam_Example_gp.txt", "Sam_Example_gp_summary.md",
                     "Sam_Example_gp_summary.txt", "omitted.txt"]


def test_unmarked_count_and_omitted(demo, tmp_path, capsys):
    out = tmp_path / "out"
    assert run(demo, out, "gp") == 0
    printed = capsys.readouterr().out
    # Fixture: "Cold toes on some evenings" and "Jordan Placeholder" are never marked.
    assert "2 item(s) never marked for any audience" in printed
    omitted = (out / "gp" / "omitted.txt").read_text()
    assert "Cold toes on some evenings" in omitted and "Jordan Placeholder" in omitted


def test_markers_only_in_personal(demo, tmp_path):
    out = tmp_path / "out"
    assert run(demo, out, "all") == 0
    for aud in ("gp", "rash", "additional"):
        for path in handed_over(out, aud):
            text = path.read_text()
            for m in MARKERS:
                assert m not in text, (path.name, m)
    for path in handed_over(out, "personal"):
        text = path.read_text()
        for m in MARKERS:
            assert m in text, (path.name, m)


def test_all_writes_every_audience(demo, tmp_path):
    out = tmp_path / "out"
    assert run(demo, out, "all") == 0
    assert sorted(p.name for p in out.iterdir()) == ["additional", "gp", "personal", "rash"]
    assert not (out / "personal" / "omitted.txt").exists()
    assert (out / "personal" / "Sam_Example_personal.md").exists()


def test_one_failure_does_not_stop_others(demo, tmp_path, monkeypatch, capsys):
    real = build.to_markdown

    def boom(view):
        if view.audience == "rash":
            raise RuntimeError("forced failure")
        return real(view)

    monkeypatch.setattr(build, "to_markdown", boom)
    out = tmp_path / "out"
    assert run(demo, out, "all") == 1
    assert (out / "gp" / "Sam_Example_gp.md").exists()
    assert (out / "personal" / "Sam_Example_personal.md").exists()
    assert "rash" in capsys.readouterr().err


def test_invalid_record_prints_every_error(demo, tmp_path, capsys):
    edit(demo, "record/medications.yaml", lambda d: d["items"][0].update(colour="blue"))
    edit(demo, "record/team.yaml", lambda d: d["items"][0].update(shoe="big"))
    out = tmp_path / "out"
    assert run(demo, out, "gp") == 2
    err = capsys.readouterr().err
    assert "colour" in err and "shoe" in err
    assert not out.exists()


def test_unknown_audience_exits_2(demo, tmp_path):
    assert run(demo, tmp_path / "out", "dentist") == 2


def test_check_writes_nothing(demo, tmp_path):
    out = tmp_path / "out"
    assert run(demo, out, "check") == 0
    assert not out.exists()
    assert not (demo / "out").exists()


def test_check_invalid_exits_2(demo, tmp_path):
    edit(demo, "record/health.yaml", lambda d: d["results"][0].update(status="lost"))
    assert run(demo, tmp_path / "out", "check") == 2


@pytest.mark.parametrize("key", ["check", "all", "personal"])
def test_reserved_keys_rejected(demo, tmp_path, key, capsys):
    def change(d):
        d["audiences"][key] = dict(d["audiences"]["gp"])
    edit(demo, "record/audiences.yaml", change)
    assert run(demo, tmp_path / "out", "check") == 2
    assert key in capsys.readouterr().err


def test_sources_never_read(demo, tmp_path):
    (demo / "sources").mkdir()
    (demo / "sources" / "2026-06-01-paste.md").write_text("ZZ-SOURCES-MARKER\n")
    out = tmp_path / "out"
    assert run(demo, out, "all") == 0
    for path in out.rglob("*"):
        if path.is_file():
            assert "ZZ-SOURCES-MARKER" not in path.read_text()


def test_warnings_print_and_keep_exit_code(demo, tmp_path, capsys):
    edit(demo, "record/health.yaml", lambda d: d["results"][1].update(due="2020-01-01"))
    assert run(demo, tmp_path / "out", "gp") == 0
    assert "warning:" in capsys.readouterr().err
    assert run(demo, tmp_path / "out2", "check") == 0
