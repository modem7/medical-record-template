"""The blank starter record. All data is fictional."""

import re
import shutil
from pathlib import Path

import pytest
import yaml
from conftest import edit

from medrec import build
from medrec.model import RecordError, load
from medrec.options import OPTIONS_FILE, load_options

REPO = Path(__file__).resolve().parent.parent
# starter/ is at the top of a copy, or under public/ in the source layout.
STARTER = REPO / "starter" if (REPO / "starter").is_dir() else REPO / "public" / "starter"

RECORD_FILES = ("profile", "symptoms", "medications", "health", "actions", "team", "audiences")
STARTER_FILES = [f"record/{n}.yaml" for n in RECORD_FILES] + ["documents/index.yaml"]

CHOICE_LINE = re.compile(r"^  # - choice: (\S+)$", re.M)
# An indented comment that holds YAML: "- ...", a deeper indent, or "key:".
EXAMPLE_LINE = re.compile(r"^( +)# ((?:- |  |[a-z_]+:).*)$", re.M)


def install_starter(root: Path) -> Path:
    """Put the starter files where the first run would."""
    shutil.copytree(STARTER / "record", root / "record")
    (root / "documents").mkdir(parents=True)
    shutil.copy(STARTER / "documents" / "index.yaml", root / "documents" / "index.yaml")
    return root


def rewrite(root: Path, rel: str, pattern: re.Pattern, repl) -> int:
    path = root / rel
    text, count = pattern.subn(repl, path.read_text(encoding="utf-8"))
    path.write_text(text, encoding="utf-8")
    return count


# ---------- the starter files ----------


def test_starter_has_exactly_the_expected_files():
    found = sorted(p.relative_to(STARTER).as_posix() for p in STARTER.rglob("*") if p.is_file())
    assert found == sorted(STARTER_FILES)


@pytest.mark.parametrize("rel", STARTER_FILES)
def test_each_file_starts_with_two_comment_lines(rel):
    lines = (STARTER / rel).read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("# ") and lines[1].startswith("# ")


def test_starter_text_style():
    for rel in STARTER_FILES:
        text = (STARTER / rel).read_text(encoding="utf-8")
        assert chr(0x2014) not in text and chr(0x2013) not in text, rel
        assert text.isascii(), rel


def test_starter_loads(tmp_path):
    record = load(install_starter(tmp_path))
    assert record.name == "Your Name"
    assert record.dob == "2000-01-01"
    assert record.health_id is None
    assert all(not entries for entries in record.entries.values())
    assert set(record.audiences) == {"gp", "communication", "additional"}
    assert record.audiences["gp"].max_pages == 2
    assert record.audiences["communication"].sections == ["how_i_work", "diagnoses"]
    assert record.audiences["communication"].max_pages == 1
    assert record.audiences["additional"].sheet is True


def test_starter_passes_build_check(tmp_path):
    root = install_starter(tmp_path / "copy")
    assert build.main(["--root", str(root), "check"]) == 0


@pytest.mark.parametrize("audience", ["gp", "communication"])
def test_starter_audiences_build_without_pdf(tmp_path, audience):
    root = install_starter(tmp_path / "copy")
    out = tmp_path / "out"
    assert build.main(["--root", str(root), "--out", str(out), "--no-pdf", audience]) == 0
    assert (out / audience / f"Your_Name_{audience}.txt").is_file()


def test_choice_lines_list_every_option_in_order():
    text = (STARTER / "record" / "profile.yaml").read_text(encoding="utf-8")
    assert CHOICE_LINE.findall(text) == list(load_options())


def test_choice_sentences_and_questions_match_options():
    """Each choice line has its sentence just above it, and each group its question."""
    lines = (STARTER / "record" / "profile.yaml").read_text(encoding="utf-8").splitlines()
    options = load_options()
    seen = 0
    for i, line in enumerate(lines):
        m = CHOICE_LINE.match(line)
        if m:
            assert lines[i - 1] == f'  # "{options[m.group(1)]}"', line
            seen += 1
    assert seen == len(options)
    groups = yaml.safe_load(OPTIONS_FILE.read_text(encoding="utf-8"))["groups"]
    for group in groups:
        first = group["choices"][0]["id"]
        at = lines.index(f"  # - choice: {first}")
        assert lines[at - 2].startswith(f"  # {group['question']} "), group["question"]


def test_uncommented_choices_load_and_reach_the_communication_sheet(tmp_path):
    root = install_starter(tmp_path / "copy")
    assert rewrite(root, "record/profile.yaml", CHOICE_LINE, r"  - choice: \1") == len(load_options())
    record = load(root)
    texts = [e.data["text"] for e in record.entries["how_i_work"]]
    assert texts == list(load_options().values())
    for e in record.entries["how_i_work"]:
        assert set(e.audiences) == {"gp", "communication"}
    out = tmp_path / "out"
    assert build.main(["--root", str(root), "--out", str(out), "--no-pdf", "communication"]) == 0
    sheet = (out / "communication" / "Your_Name_communication.txt").read_text(encoding="utf-8")
    for sentence in load_options().values():
        assert sentence in sheet


@pytest.mark.parametrize("rel", STARTER_FILES)
def test_each_file_has_a_commented_example(rel):
    text = (STARTER / rel).read_text(encoding="utf-8")
    assert [m for m in EXAMPLE_LINE.findall(text) if not m[1].startswith("- choice:")], rel


def test_every_commented_example_is_valid(tmp_path):
    root = install_starter(tmp_path / "copy")
    for rel in STARTER_FILES:
        assert rewrite(root, rel, EXAMPLE_LINE, r"\1\2") > 0, rel
    index = yaml.safe_load((root / "documents" / "index.yaml").read_text(encoding="utf-8"))
    for item in index["items"]:
        (root / "documents" / item["file"]).write_text("Fictional letter.\n", encoding="utf-8")
    record = load(root)
    for section in ("summary", "diagnoses", "how_i_work", "background", "symptoms",
                    "medications", "actions", "conditions", "results", "therapies", "team",
                    "documents"):
        assert record.entries[section], section
    assert len(record.audiences) == 4
    out = tmp_path / "out"
    assert build.main(["--root", str(root), "--out", str(out), "--no-pdf", "all"]) == 0


def test_nhs_number_example_is_valid(tmp_path):
    root = install_starter(tmp_path / "copy")
    pattern = re.compile(r"^# (nhs_number: .*)$", re.M)
    assert rewrite(root, "record/profile.yaml", pattern, r"\1") == 1
    record = load(root)
    assert record.health_id is not None and record.health_id[0] == "NHS number"


def test_health_id_example_is_valid(tmp_path):
    root = install_starter(tmp_path / "copy")
    pattern = re.compile(r"^# (health_id:)$|^#(   (?:label|number): .*)$", re.M)
    assert rewrite(root, "record/profile.yaml", pattern, r"\1\2") == 3
    record = load(root)
    assert record.health_id is not None and record.health_id[0] != "NHS number"


# ---------- the starter comments match the code ----------


def build_txt(root: Path, out: Path, audience: str) -> str:
    assert build.main(["--root", str(root), "--out", str(out), "--no-pdf", audience]) == 0
    return (out / audience / f"Your_Name_{audience}.txt").read_text(encoding="utf-8")


def test_profile_comments_hold(tmp_path):
    root = install_starter(tmp_path / "copy")

    def change(d):
        d["health_id"] = {"label": "Health number", "number": "999 000 0002"}
        d["diagnoses"] = [{"name": "Shown condition"}, {"name": "GP only condition", "for": ["gp"]}]
    edit(root, "record/profile.yaml", change)
    sheet = build_txt(root, tmp_path / "out", "communication")
    for text in ("Your Name", "2000-01-01", "999 000 0002", "Shown condition"):
        assert text in sheet
    assert "GP only condition" not in sheet
    assert "GP only condition" in build_txt(root, tmp_path / "out", "gp")


def test_renaming_gp_without_default_for_breaks_the_record(tmp_path):
    root = install_starter(tmp_path / "copy")
    edit(root, "record/audiences.yaml",
         lambda d: d["audiences"].__setitem__("doctor", d["audiences"].pop("gp")))
    with pytest.raises(RecordError):
        load(root)


def test_actions_and_health_comments_hold(tmp_path):
    root = install_starter(tmp_path / "copy")
    edit(root, "record/actions.yaml", lambda d: d.__setitem__("items", [
        {"title": "Finished task", "owner": "Me", "status": "done", "for": ["all"]}]))
    edit(root, "record/health.yaml", lambda d: d.__setitem__("results", [
        {"name": "Example test", "status": "received", "summary": "Tests done.",
         "detail": ["Made-up value line"], "for": ["all"]}]))
    out = tmp_path / "out"
    gp = build_txt(root, out, "gp")
    assert "Finished task" not in gp
    assert "Made-up value line" not in gp and "Tests done." in gp
    assert build.main(["--root", str(root), "--out", str(out), "--no-pdf", "additional"]) == 0
    assert "Made-up value line" in (out / "additional" / "Your_Name_additional.txt").read_text()
    assert build.main(["--root", str(root), "--out", str(out), "--no-pdf", "personal"]) == 0
    personal = (out / "personal" / "Your_Name_personal.txt").read_text()
    assert "Finished task" in personal and "Made-up value line" in personal
