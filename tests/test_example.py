"""The invented example person, Robin Sample. All data is fictional.

The example is always copied to tmp_path and built there, never in place.
omitted.txt is the person's own list of what each document leaves out, so it
names hidden entries on purpose; it is the only file the leak checks skip.
"""

import re
import shutil
import subprocess
import unicodedata
from datetime import date
from pathlib import Path

import pytest
import yaml

from medrec import appt, build
from medrec.appointments import OUTCOME_TEMPLATE
from medrec.model import load
from medrec.pdf import page_count

REPO = Path(__file__).resolve().parent.parent
# The example lives in examples/ at the top, or in public/examples/ in a copy that keeps
# its shareable files under public/.
EXAMPLES = REPO / "examples" if (REPO / "examples").is_dir() else REPO / "public" / "examples"
EXAMPLE = EXAMPLES / "robin-sample"
APPOINTMENT = "2027-02-10-gp"
TODAY = date(2026, 12, 7)

RECORD_FILES = ("profile", "symptoms", "medications", "health", "actions", "team", "audiences")
AUDIENCES = ("gp", "physio", "communication", "additional")
WITH_SUMMARY = ("gp", "physio")
NAME = "Robin_Sample"

# Fields that hold free text worth searching for; short values are skipped.
TEXT_KEYS = ("title", "name", "text", "detail", "impact", "note", "reason", "effect",
             "summary", "outcome", "why", "private_note", "brand")
MIN_TEXT = 8
# Short names (a medicine or a title) are searched as whole words instead.
NAME_KEYS = ("title", "name", "brand")
MIN_NAME = 3
# build.sh writes to <root>/out by default; that folder is output, not part of the example.
OUT = "out"
# Ofcom drama ranges used in the example.
DRAMA_PREFIXES = ("01632960", "07700900", "02079460")
PHONE = re.compile(r"(?<![\d-])0\d{2,4}[ \d]{6,10}\d(?![\d-])")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


# ---------- helpers ----------


def norm(text: str) -> str:
    """Fold ligatures, drop bullets and collapse whitespace, the same for both sides."""
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[•◦▪‣·]", " ", text)
    return " ".join(text.split())


def pdf_text(path: Path) -> str:
    return subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True, check=True).stdout


def read_yaml(rel: str) -> dict:
    return yaml.safe_load((EXAMPLE / rel).read_text(encoding="utf-8")) or {}


def entries(data: dict):
    """Every entry mapping in a record file, whatever the list is called."""
    for value in data.values():
        if isinstance(value, list):
            yield from (e for e in value if isinstance(e, dict))


def all_entries():
    rels = [f"record/{n}.yaml" for n in RECORD_FILES if n != "audiences"] + ["documents/index.yaml"]
    for rel in rels:
        yield from entries(read_yaml(rel))


def free_text(entry: dict) -> list[str]:
    out = []
    for key in TEXT_KEYS:
        value = entry.get(key)
        values = value if isinstance(value, list) else [value]
        out += [str(v).strip() for v in values if isinstance(v, str) and len(v.strip()) >= MIN_TEXT]
    return out


def private_notes() -> list[str]:
    return [str(e["private_note"]).strip() for e in all_entries() if e.get("private_note")]


def hidden_texts() -> list[str]:
    """Free text of every entry marked `for: []`."""
    return [t for e in all_entries() if e.get("for") == [] for t in free_text(e)]


def hidden_names() -> list[str]:
    """Short names and titles of entries marked `for: []`, too short for free_text."""
    out = []
    for e in all_entries():
        if e.get("for") != []:
            continue
        for key in NAME_KEYS:
            value = e.get(key)
            if isinstance(value, str) and MIN_NAME <= len(value.strip()) < MIN_TEXT:
                out.append(value.strip())
    return out


def has_word(word: str, text: str) -> bool:
    return re.search(rf"\b{re.escape(word)}\b", text, re.IGNORECASE) is not None


def md_lines(path: Path) -> list[str]:
    """Text lines of a Markdown file, without heading or list marks, long enough to search for."""
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = re.sub(r"^(#+|-|\*)\s+", "", line.strip())
        if len(line) >= 15:
            out.append(line)
    return out


def note_lines() -> list[str]:
    return [t for p in sorted((EXAMPLE / "notes").glob("*.md")) for t in md_lines(p)]


def outcome_lines() -> list[str]:
    template = {re.sub(r"^#+\s+", "", t.strip()) for t in OUTCOME_TEMPLATE.splitlines()}
    path = EXAMPLE / "appointments" / APPOINTMENT / "outcome.md"
    return [t for t in md_lines(path) if t not in template]


def example_files() -> list[Path]:
    files = sorted(p for p in EXAMPLE.rglob("*")
                   if p.is_file() and p.relative_to(EXAMPLE).parts[0] != OUT)
    assert files, f"no example files at {EXAMPLE}"
    return files


# ---------- the example files ----------


def test_example_exists():
    assert EXAMPLE.is_dir(), f"example not found at {EXAMPLE}"


def test_example_has_exactly_the_expected_files():
    found = {p.relative_to(EXAMPLE).as_posix() for p in example_files()}
    record = {f"record/{n}.yaml" for n in RECORD_FILES}
    assert {p for p in found if p.startswith("record/")} == record
    expected_rest = {"documents/index.yaml", "notes/ideas.md",
                     f"appointments/{APPOINTMENT}/prep.yaml", f"appointments/{APPOINTMENT}/outcome.md"}
    assert expected_rest <= found
    letters = [p for p in found if p.startswith("documents/") and p.endswith(".txt")]
    assert len(letters) == 1
    assert found == record | expected_rest | set(letters)
    listed = [e["file"] for e in entries(read_yaml("documents/index.yaml"))]
    assert listed == [Path(letters[0]).name]


def test_example_loads_without_errors_or_warnings():
    record = load(EXAMPLE, today=TODAY)
    assert record.name == "Robin Sample"
    assert record.health_id == ("NHS number", "999 000 0002")
    assert set(record.audiences) == set(AUDIENCES)
    assert record.audiences["additional"].sheet
    assert record.warnings == []


def test_profile_uses_one_health_id_field():
    profile = read_yaml("record/profile.yaml")
    assert ("nhs_number" in profile) != ("health_id" in profile)


def test_how_i_work_has_choices_and_text():
    items = read_yaml("record/profile.yaml")["how_i_work"]
    assert sum("choice" in i for i in items) >= 3
    assert sum("text" in i for i in items) >= 1


def test_has_private_notes_and_hidden_entries():
    assert private_notes()
    assert hidden_texts()
    # At least one hidden entry sits in a section that gp or physio shows,
    # so it is kept out by "for", not by the section list.
    shown = {"symptoms", "medications"}
    files = {"symptoms": "record/symptoms.yaml", "medications": "record/medications.yaml"}
    assert any(e.get("for") == [] for s in shown for e in entries(read_yaml(files[s])))


def test_has_result_with_detail_and_summary():
    results = read_yaml("record/health.yaml")["results"]
    assert any(r.get("detail") and r.get("summary") for r in results)


def test_text_style_and_markers():
    for path in example_files():
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(EXAMPLE)
        assert text.isascii(), rel
        assert "ZZ" not in text, rel


def test_only_example_addresses():
    for path in example_files():
        for address in EMAIL.findall(path.read_text(encoding="utf-8")):
            assert address.lower().endswith("@example.com"), (path.name, address)


def test_phone_pattern_skips_ids_and_dates():
    assert not PHONE.search("999 000 0002")
    assert not PHONE.search("2026-11-05 and 2027-02-10")
    assert PHONE.search("Telephone 01632 960418.")


def test_only_drama_phone_numbers():
    for path in example_files():
        for number in PHONE.findall(path.read_text(encoding="utf-8")):
            digits = re.sub(r"\D", "", number)
            assert digits.startswith(DRAMA_PREFIXES), (path.name, number)


def test_outcome_is_not_the_template():
    text = (EXAMPLE / "appointments" / APPOINTMENT / "outcome.md").read_text(encoding="utf-8")
    assert text != OUTCOME_TEMPLATE
    assert outcome_lines()


def test_free_text_search_terms_are_found():
    assert note_lines()
    assert all(len(t) >= MIN_TEXT for t in private_notes() + hidden_texts())


# ---------- the built documents ----------


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    base = tmp_path_factory.mktemp("example")
    root = base / "robin-sample"
    shutil.copytree(EXAMPLE, root, ignore=lambda folder, names:
                    [OUT] if Path(folder) == EXAMPLE and OUT in names else [])
    out = base / "out"
    assert build.main(["--root", str(root), "--out", str(out), "all"]) == 0
    assert appt.main(["--root", str(root), "build", APPOINTMENT, "--out", str(out)]) == 0
    assert not (root / "out").exists()
    return out


def professional_files(out: Path) -> list[Path]:
    return sorted(p for p in out.rglob("*")
                  if p.is_file() and p.relative_to(out).parts[0] != "personal"
                  and p.name != "omitted.txt")


def professional_texts(out: Path) -> list[tuple[str, str]]:
    texts = []
    for path in professional_files(out):
        raw = pdf_text(path) if path.suffix == ".pdf" else path.read_text(encoding="utf-8")
        texts.append((path.relative_to(out).as_posix(), norm(raw)))
    return texts


def personal_texts(out: Path) -> dict[str, str]:
    folder = out / "personal"
    return {"md": norm((folder / f"{NAME}_personal.md").read_text(encoding="utf-8")),
            "pdf": norm(pdf_text(folder / f"{NAME}_personal.pdf"))}


def test_every_expected_pdf_is_built(built):
    pdfs = {p.relative_to(built).as_posix() for p in built.rglob("*.pdf")}
    expected = {f"{a}/{NAME}_{a}.pdf" for a in AUDIENCES + ("personal",)}
    expected |= {f"{a}/{NAME}_{a}_summary.pdf" for a in WITH_SUMMARY}
    expected.add(f"appointments/{APPOINTMENT}/{NAME}_{APPOINTMENT}.pdf")
    assert pdfs == expected
    for a in AUDIENCES:
        assert (built / a / "omitted.txt").is_file()
    assert not (built / "personal" / "omitted.txt").exists()


def test_page_limits(built):
    record = load(EXAMPLE, today=TODAY)
    for key, aud in record.audiences.items():
        assert page_count(built / key / f"{NAME}_{key}.pdf") <= aud.max_pages, key
    for key in WITH_SUMMARY:
        assert page_count(built / key / f"{NAME}_{key}_summary.pdf") == 1, key


def test_professional_files_are_checked(built):
    names = [rel for rel, _ in professional_texts(built)]
    assert any(n.endswith("_summary.pdf") for n in names)
    assert any(n.startswith("appointments/") for n in names)
    assert any(n.endswith(".md") for n in names) and any(n.endswith(".txt") for n in names)


@pytest.mark.parametrize("kind", ["private_note", "hidden"])
def test_personal_shows_what_professionals_never_see(built, kind):
    strings = private_notes() if kind == "private_note" else hidden_texts()
    personal = personal_texts(built)
    for s in strings:
        needle = norm(s)
        assert needle in personal["md"], s
        assert needle in personal["pdf"], s
        for rel, text in professional_texts(built):
            assert needle not in text, (rel, s)


def test_hidden_names_never_reach_professionals(built):
    names = hidden_names()
    assert names
    personal = personal_texts(built)
    for name in names:
        assert has_word(name, personal["md"]) and has_word(name, personal["pdf"]), name
        for rel, text in professional_texts(built):
            assert not has_word(name, text), (rel, name)


def test_notes_reach_personal_only(built):
    personal = personal_texts(built)
    for line in note_lines():
        needle = norm(line)
        assert needle in personal["md"], line
        for rel, text in professional_texts(built):
            assert needle not in text, (rel, line)


def test_outcome_never_reaches_any_document(built):
    texts = professional_texts(built) + list(personal_texts(built).items())
    for line in outcome_lines():
        needle = norm(line)
        for rel, text in texts:
            assert needle not in text, (rel, line)
