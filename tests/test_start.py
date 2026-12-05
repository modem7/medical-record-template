"""The blank starter record and start.sh. All data is fictional.

start.sh only ever runs on copies in tmp_path, never in the repository itself.
"""

import os
import re
import shutil
import stat
import subprocess
import time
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
START_SH = REPO / "start.sh"

RECORD_FILES = ("profile", "symptoms", "medications", "health", "actions", "team", "audiences")
STARTER_FILES = [f"record/{n}.yaml" for n in RECORD_FILES] + ["documents/index.yaml"]

CHOICE_LINE = re.compile(r"^  # - choice: (\S+)$", re.M)
# An indented comment that holds YAML: "- ...", a deeper indent, or "key:".
EXAMPLE_LINE = re.compile(r"^( +)# ((?:- |  |[a-z_]+:).*)$", re.M)
TOOLS = ("bash", "cp", "mv", "mkdir", "rm", "mktemp", "dirname", "tr", "git", "rmdir", "ln", "cat")
GH_LIMIT = 10  # seconds start.sh waits for gh
ORIGIN = "https://github.com/example-owner/example-copy.git"


def install_starter(root: Path) -> Path:
    """Put the starter files where start.sh would, without running it."""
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


# ---------- start.sh ----------


def test_start_sh_is_executable():
    assert os.access(START_SH, os.X_OK)


def snapshot(root: Path) -> dict:
    """Every path under root with its mode and bytes, .git left out."""
    out = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if rel == ".git" or rel.startswith(".git/"):
            continue
        mode = p.lstat().st_mode
        out[rel] = (stat.S_IFMT(mode), stat.S_IMODE(mode), p.read_bytes() if p.is_file() else None)
    return out


@pytest.fixture
def copy(tmp_path):
    """A throwaway copy holding start.sh and starter/, as a git repository with an origin."""
    root = tmp_path / "copy"
    root.mkdir()
    shutil.copy2(START_SH, root / "start.sh")
    shutil.copytree(STARTER, root / "starter")
    env = base_env(tmp_path)
    subprocess.run(["git", "init", "-q"], cwd=root, env=env, check=True)
    subprocess.run(["git", "remote", "add", "origin", ORIGIN], cwd=root, env=env, check=True)
    return root


def base_env(tmp_path: Path, gh: str | None = None) -> dict:
    """An environment whose PATH holds only the tools start.sh needs, and the fake gh if given.

    ghbin/ comes first on PATH and holds fakes. bin/ holds the real tools, except
    sleep, which logs its process id to sleep.log so a test can check none is left.
    """
    bindir = tmp_path / "bin"
    if not bindir.exists():
        bindir.mkdir()
        for tool in TOOLS:
            real = shutil.which(tool)
            assert real, tool
            (bindir / tool).symlink_to(real)
        fake_tool(bindir, "sleep", f'echo $$ >> "{tmp_path / "sleep.log"}"\n'
                                   f'exec {shutil.which("sleep")} "$@"\n')
    ghdir = tmp_path / "ghbin"
    ghdir.mkdir(exist_ok=True)
    if gh is not None:
        fake = ghdir / "gh"
        fake.write_text(gh, encoding="utf-8")
        fake.chmod(0o755)
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    return {"PATH": os.pathsep.join([str(ghdir), str(bindir)]), "HOME": str(home), "LC_ALL": "C",
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


def fake_tool(folder: Path, name: str, body: str) -> None:
    path = folder / name
    path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    path.chmod(0o755)


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def assert_no_sleep_left(tmp_path: Path) -> None:
    log = tmp_path / "sleep.log"
    pids = [int(x) for x in log.read_text().split()] if log.exists() else []
    deadline = time.monotonic() + 2
    while any(alive(p) for p in pids) and time.monotonic() < deadline:
        time.sleep(0.05)
    assert not [p for p in pids if alive(p)]


def fake_gh(log: Path, answer: str = "PRIVATE", code: int = 0) -> str:
    return (f"#!/bin/sh\n"
            f'echo "args: $*" >> "{log}"\n'
            f'echo "GH_REPO=${{GH_REPO-unset}}" >> "{log}"\n'
            f'echo "{answer}"\n'
            f"exit {code}\n")


def run(root: Path, env: dict, **extra) -> subprocess.CompletedProcess:
    return subprocess.run([str(root / "start.sh")], cwd=root.parent, env={**env, **extra},
                          capture_output=True, text=True, timeout=60)


def assert_copied(root: Path):
    for rel in STARTER_FILES:
        assert (root / rel).read_bytes() == (STARTER / rel).read_bytes(), rel
    assert not list(root.glob(".start*"))
    load(root)


COPY_HINT = ('Make your own private copy with "Use this template" on GitHub, '
             'clone that copy, and run ./start.sh there.')


def assert_refused(result, before, root, log=None, not_private=False):
    """Refused with one line, plus the private copy hint when the repository is not private."""
    assert result.returncode == 1, result.stderr
    lines = result.stderr.strip().splitlines()
    if not_private:
        assert len(lines) == 2, result.stderr
        assert lines[1] == COPY_HINT, result.stderr
    else:
        assert len(lines) == 1, result.stderr
        assert "Use this template" not in result.stderr
    assert snapshot(root) == before
    if log is not None:
        assert not log.exists()


def test_start_copies_when_private(copy, tmp_path):
    log = tmp_path / "gh.log"
    result = run(copy, base_env(tmp_path, fake_gh(log, "PRIVATE")))
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert_copied(copy)


def test_start_asks_gh_about_origin_only(copy, tmp_path):
    env = base_env(tmp_path, fake_gh(tmp_path / "gh.log", "PRIVATE"))
    subprocess.run(["git", "remote", "add", "upstream", "https://github.com/someone/other.git"],
                   cwd=copy, env=env, check=True)
    result = run(copy, env, GH_REPO="someone/other")
    assert result.returncode == 0, result.stderr
    log = (tmp_path / "gh.log").read_text()
    assert "example-owner/example-copy" in log
    assert "someone/other" not in log
    assert "GH_REPO=unset" in log


def test_start_converts_ssh_origin(copy, tmp_path):
    env = base_env(tmp_path, fake_gh(tmp_path / "gh.log", "PRIVATE"))
    subprocess.run(["git", "remote", "set-url", "origin",
                    "git@github.com:example-owner/example-copy.git"], cwd=copy, env=env, check=True)
    assert run(copy, env).returncode == 0
    assert "https://github.com/example-owner/example-copy" in (tmp_path / "gh.log").read_text()


def test_start_keeps_an_existing_documents_folder(copy, tmp_path):
    (copy / "documents").mkdir()
    (copy / "documents" / "letter.txt").write_text("Fictional.\n")
    result = run(copy, base_env(tmp_path, fake_gh(tmp_path / "gh.log", "PRIVATE")))
    assert result.returncode == 0, result.stderr
    assert (copy / "documents" / "letter.txt").read_text() == "Fictional.\n"
    for rel in STARTER_FILES:
        assert (copy / rel).read_bytes() == (STARTER / rel).read_bytes(), rel


def test_start_refuses_when_record_exists(copy, tmp_path):
    (copy / "record").mkdir()
    (copy / "record" / "profile.yaml").write_text("name: Kept\n")
    log = tmp_path / "gh.log"
    before = snapshot(copy)
    result = run(copy, base_env(tmp_path, fake_gh(log, "PRIVATE")))
    assert_refused(result, before, copy, log)
    assert "record" in result.stderr


def test_start_refuses_when_record_exists_even_without_starter(copy, tmp_path):
    """A folder with record/ and no starter/: say that a record exists."""
    shutil.rmtree(copy / "starter")
    (copy / "record").mkdir()
    before = snapshot(copy)
    result = run(copy, base_env(tmp_path))
    assert_refused(result, before, copy)
    assert "already" in result.stderr


def test_start_refuses_when_index_exists(copy, tmp_path):
    (copy / "documents").mkdir()
    (copy / "documents" / "index.yaml").write_text("items: []\n")
    log = tmp_path / "gh.log"
    before = snapshot(copy)
    result = run(copy, base_env(tmp_path, fake_gh(log, "PRIVATE")))
    assert_refused(result, before, copy, log)
    assert "index.yaml" in result.stderr


def test_start_refuses_without_starter(copy, tmp_path):
    shutil.rmtree(copy / "starter")
    log = tmp_path / "gh.log"
    before = snapshot(copy)
    result = run(copy, base_env(tmp_path, fake_gh(log, "PRIVATE")))
    assert_refused(result, before, copy, log)
    assert "starter" in result.stderr


@pytest.mark.parametrize("answer", ["PUBLIC", "public", "INTERNAL"])
def test_start_refuses_when_not_private(copy, tmp_path, answer):
    before = snapshot(copy)
    result = run(copy, base_env(tmp_path, fake_gh(tmp_path / "gh.log", answer)))
    assert_refused(result, before, copy, not_private=True)
    first = result.stderr.splitlines()[0]
    assert "private" in first or "public" in first


def failing(tool: str, when: str, then: str = "exit 1") -> str:
    """A fake tool that runs `then` when its last argument matches the shell pattern `when`."""
    return (f'for a; do last=$a; done\n'
            f'case "$last" in {when}) {then} ;; esac\n'
            f'exec {shutil.which(tool)} "$@"\n')


@pytest.mark.parametrize("tool,when", [("cp", "record*"), ("ln", "documents/index.yaml")])
def test_start_undoes_a_failed_copy(copy, tmp_path, tool, when):
    """A step that fails after record/ is claimed removes only what this run made."""
    env = base_env(tmp_path, fake_gh(tmp_path / "gh.log", "PRIVATE"))
    fake_tool(tmp_path / "ghbin", tool, failing(tool, when))
    before = snapshot(copy)
    result = run(copy, env)
    assert_refused(result, before, copy)
    assert result.stderr.strip().endswith("nothing was copied."), result.stderr


def test_start_undo_keeps_an_existing_documents_folder(copy, tmp_path):
    env = base_env(tmp_path, fake_gh(tmp_path / "gh.log", "PRIVATE"))
    (copy / "documents").mkdir()
    (copy / "documents" / "letter.txt").write_text("Fictional.\n")
    fake_tool(tmp_path / "ghbin", "ln", failing("ln", "documents/index.yaml"))
    before = snapshot(copy)
    assert_refused(run(copy, env), before, copy)


def test_start_warns_when_gh_missing(copy, tmp_path):
    result = run(copy, base_env(tmp_path))
    assert result.returncode == 0, result.stderr
    assert "private" in result.stderr.lower()
    assert_copied(copy)


@pytest.mark.parametrize("answer,code", [("", 1), ("PRIVATE", 1), ("SOMETHING", 0), ("", 0)])
def test_start_warns_when_gh_fails_or_is_unclear(copy, tmp_path, answer, code):
    result = run(copy, base_env(tmp_path, fake_gh(tmp_path / "gh.log", answer, code)))
    assert result.returncode == 0, result.stderr
    assert "private" in result.stderr.lower()
    assert_copied(copy)


def test_start_warns_without_origin(copy, tmp_path):
    env = base_env(tmp_path, fake_gh(tmp_path / "gh.log", "PRIVATE"))
    subprocess.run(["git", "remote", "remove", "origin"], cwd=copy, env=env, check=True)
    result = run(copy, env)
    assert result.returncode == 0, result.stderr
    assert "private" in result.stderr.lower()
    assert not (tmp_path / "gh.log").exists()
    assert_copied(copy)


# ---------- hardening ----------


def git(root: Path, env: dict, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, env=env, check=True)


def test_start_refuses_when_documents_is_a_file(copy, tmp_path):
    (copy / "documents").write_text("Fictional.\n")
    before = snapshot(copy)
    assert_refused(run(copy, base_env(tmp_path)), before, copy)


def test_start_refuses_when_documents_is_a_symlink(copy, tmp_path):
    (tmp_path / "elsewhere").mkdir()
    (copy / "documents").symlink_to(tmp_path / "elsewhere")
    before = snapshot(copy)
    assert_refused(run(copy, base_env(tmp_path)), before, copy)
    assert not list((tmp_path / "elsewhere").iterdir())


def test_start_refuses_when_record_is_a_dangling_symlink(copy, tmp_path):
    (copy / "record").symlink_to(tmp_path / "missing")
    before = snapshot(copy)
    result = run(copy, base_env(tmp_path))
    assert_refused(result, before, copy)
    assert "already" in result.stderr


def gh_by_name(log: Path) -> str:
    """A fake gh that answers PUBLIC for any repository named public-*, else PRIVATE."""
    return (f"#!/bin/sh\n"
            f'echo "args: $*" >> "{log}"\n'
            f'case "$*" in *public-*) echo PUBLIC ;; *) echo PRIVATE ;; esac\n')


def test_start_checks_push_urls(copy, tmp_path):
    log = tmp_path / "gh.log"
    env = base_env(tmp_path, gh_by_name(log))
    git(copy, env, "remote", "set-url", "--add", "--push", "origin",
        "https://github.com/example-owner/example-copy.git")
    git(copy, env, "remote", "set-url", "--add", "--push", "origin",
        "git@github.com:example-owner/public-mirror.git")
    before = snapshot(copy)
    assert_refused(run(copy, env), before, copy, not_private=True)
    text = log.read_text()
    assert "https://github.com/example-owner/public-mirror" in text


def test_start_passes_when_every_url_is_private(copy, tmp_path):
    log = tmp_path / "gh.log"
    env = base_env(tmp_path, gh_by_name(log))
    git(copy, env, "remote", "set-url", "--add", "--push", "origin",
        "https://github.com/example-owner/second-copy.git")
    result = run(copy, env)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    text = log.read_text()
    assert "example-copy" in text and "second-copy" in text


@pytest.mark.parametrize("url", [
    "ssh://git@ssh.github.com:443/example-owner/example-copy.git",
    "https://user:p@ss@github.com/example-owner/example-copy.git",
    "https://token@github.com:443/example-owner/example-copy//",
    "https://github.com/example-owner/example-copy/.git",
    "git@github.com:example-owner/example-copy.git/",
    "github.com:example-owner/example-copy",
])
def test_start_normalises_origin(copy, tmp_path, url):
    log = tmp_path / "gh.log"
    env = base_env(tmp_path, fake_gh(log, "PRIVATE"))
    git(copy, env, "remote", "set-url", "origin", url)
    result = run(copy, env)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    lines = [x for x in log.read_text().splitlines() if x.startswith("args: ")]
    assert lines == ["args: repo view https://github.com/example-owner/example-copy "
                     "--json visibility --jq .visibility"]


def test_start_does_not_wait_for_a_hanging_gh(copy, tmp_path):
    gh = "#!/bin/sh\nexec sleep 300\n"
    start = time.monotonic()
    result = run(copy, base_env(tmp_path, gh))
    took = time.monotonic() - start
    assert result.returncode == 0, result.stderr
    assert GH_LIMIT - 1 <= took < GH_LIMIT + 10
    assert result.stderr.strip().splitlines() == [
        "Warning: could not check that this repository is private. "
        "Check it on GitHub before you add real health details."]
    assert_copied(copy)
    # The fake gh's sleep and the watchdog's sleep, so the next check is not empty.
    assert len((tmp_path / "sleep.log").read_text().split()) >= 2
    assert_no_sleep_left(tmp_path)


def test_start_fast_path_does_not_wait_for_the_watchdog(copy, tmp_path):
    start = time.monotonic()
    result = run(copy, base_env(tmp_path, fake_gh(tmp_path / "gh.log", "PRIVATE")))
    assert result.returncode == 0, result.stderr
    assert time.monotonic() - start < GH_LIMIT / 2
    assert_no_sleep_left(tmp_path)


@pytest.mark.parametrize("tool", ["cp", "mktemp", "mkdir", "dirname"])
def test_start_tool_failure_gives_one_sentence(copy, tmp_path, tool):
    env = base_env(tmp_path, fake_gh(tmp_path / "gh.log", "PRIVATE"))
    if tool == "dirname":
        body = f'echo "{tmp_path}/no-such-folder"\n'
    else:
        body = f'echo "{tool}: simulated failure" >&2\nexit 1\n'
    fake_tool(tmp_path / "ghbin", tool, body)
    before = snapshot(copy)
    result = run(copy, env)
    assert_refused(result, before, copy)
    assert result.stderr.strip().endswith("nothing was copied."), result.stderr
    assert "simulated" not in result.stderr and "line " not in result.stderr


def test_start_signal_between_steps_leaves_nothing(copy, tmp_path):
    env = base_env(tmp_path, fake_gh(tmp_path / "gh.log", "PRIVATE"))
    fake_tool(tmp_path / "ghbin", "ln",
              failing("ln", "documents/index.yaml", "kill -TERM $PPID; exit 0"))
    before = snapshot(copy)
    result = run(copy, env)
    assert result.returncode != 0
    assert snapshot(copy) == before
    (tmp_path / "ghbin" / "ln").unlink()
    result = run(copy, env)
    assert result.returncode == 0, result.stderr
    assert_copied(copy)


# ---------- files that appear while start.sh runs ----------

REAL_INDEX = "items: []  # real index, ZZ-KEEP\n"
REAL_RECORD = "name: Kept Person  # ZZ-KEEP\n"


def gh_that_creates(log: Path, script: str) -> str:
    """A fake gh that answers PRIVATE after making files, as another program might."""
    return f'#!/bin/sh\necho "args: $*" >> "{log}"\n{script}\necho PRIVATE\n'


def test_record_appearing_during_gh_is_kept(copy, tmp_path):
    rec = copy / "record"
    env = base_env(tmp_path, gh_that_creates(
        tmp_path / "gh.log", f'mkdir "{rec}"; printf "{REAL_RECORD}" > "{rec}/profile.yaml"'))
    result = run(copy, env)
    assert result.returncode == 1, result.stderr
    assert "already" in result.stderr
    assert sorted(p.name for p in rec.iterdir()) == ["profile.yaml"]
    assert (rec / "profile.yaml").read_text() == REAL_RECORD
    assert not (copy / "documents").exists()
    assert not list(copy.glob(".start*"))


def test_index_appearing_during_gh_is_kept(copy, tmp_path):
    docs = copy / "documents"
    env = base_env(tmp_path, gh_that_creates(
        tmp_path / "gh.log", f'mkdir "{docs}"; printf "{REAL_INDEX}" > "{docs}/index.yaml"'))
    result = run(copy, env)
    assert result.returncode == 1, result.stderr
    assert "index.yaml" in result.stderr
    assert (docs / "index.yaml").read_text() == REAL_INDEX
    assert not (copy / "record").exists()
    assert not list(copy.glob(".start*"))


def test_record_appearing_just_before_the_claim_is_kept(copy, tmp_path):
    """Another program wins the race for record/ after the last check."""
    env = base_env(tmp_path, fake_gh(tmp_path / "gh.log", "PRIVATE"))
    real_mkdir = shutil.which("mkdir")
    fake_tool(tmp_path / "ghbin", "mkdir", failing(
        "mkdir", "record",
        f'{real_mkdir} record && printf "{REAL_RECORD}" > record/profile.yaml'))
    result = run(copy, env)
    assert result.returncode == 1, result.stderr
    assert len(result.stderr.strip().splitlines()) == 1, result.stderr
    assert sorted(p.name for p in (copy / "record").iterdir()) == ["profile.yaml"]
    assert (copy / "record" / "profile.yaml").read_text() == REAL_RECORD
    assert not (copy / "documents").exists()


def test_index_appearing_just_before_the_write_is_kept(copy, tmp_path):
    """Another program writes documents/index.yaml after the last check: keep it, undo record/."""
    env = base_env(tmp_path, fake_gh(tmp_path / "gh.log", "PRIVATE"))
    fake_tool(tmp_path / "ghbin", "ln", failing(
        "ln", "documents/index.yaml", f'printf "{REAL_INDEX}" > documents/index.yaml'))
    result = run(copy, env)
    assert result.returncode == 1, result.stderr
    assert len(result.stderr.strip().splitlines()) == 1, result.stderr
    assert (copy / "documents" / "index.yaml").read_text() == REAL_INDEX
    assert not (copy / "record").exists()
    assert not list(copy.glob(".start*"))


def test_gh_that_ignores_term_is_killed(copy, tmp_path):
    gh = "#!/bin/sh\ntrap '' TERM\nexec sleep 300\n"
    start = time.monotonic()
    result = run(copy, base_env(tmp_path, gh))
    took = time.monotonic() - start
    assert result.returncode == 0, result.stderr
    assert GH_LIMIT - 1 <= took < GH_LIMIT + 10
    assert "private" in result.stderr.lower()
    assert_copied(copy)
    assert_no_sleep_left(tmp_path)


@pytest.mark.parametrize("setting", ["remote.pushDefault", "branch.{branch}.pushRemote"])
def test_start_checks_the_push_remote(copy, tmp_path, setting):
    log = tmp_path / "gh.log"
    env = base_env(tmp_path, gh_by_name(log))
    git(copy, env, "remote", "add", "mirror", "https://github.com/example-owner/public-mirror.git")
    branch = subprocess.run(["git", "symbolic-ref", "--short", "HEAD"], cwd=copy, env=env,
                            capture_output=True, text=True, check=True).stdout.strip()
    git(copy, env, "config", setting.format(branch=branch), "mirror")
    before = snapshot(copy)
    assert_refused(run(copy, env), before, copy, not_private=True)
    assert "https://github.com/example-owner/public-mirror" in log.read_text()


def test_start_push_remote_private_passes(copy, tmp_path):
    log = tmp_path / "gh.log"
    env = base_env(tmp_path, gh_by_name(log))
    git(copy, env, "remote", "add", "mirror", "https://github.com/example-owner/other-copy.git")
    git(copy, env, "config", "remote.pushDefault", "mirror")
    result = run(copy, env)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert "other-copy" in log.read_text() and "example-copy" in log.read_text()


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


# ---------- the branch's push remote, git environment, signals ----------


def current_branch(root: Path, env: dict) -> str:
    return subprocess.run(["git", "symbolic-ref", "--short", "HEAD"], cwd=root, env=env,
                          capture_output=True, text=True, check=True).stdout.strip()


def test_start_checks_the_branch_remote(copy, tmp_path):
    log = tmp_path / "gh.log"
    env = base_env(tmp_path, gh_by_name(log))
    git(copy, env, "remote", "add", "mirror", "https://github.com/example-owner/public-mirror.git")
    git(copy, env, "config", f"branch.{current_branch(copy, env)}.remote", "mirror")
    before = snapshot(copy)
    assert_refused(run(copy, env), before, copy, not_private=True)
    assert "https://github.com/example-owner/public-mirror" in log.read_text()


def test_start_skips_a_dot_branch_remote(copy, tmp_path):
    log = tmp_path / "gh.log"
    env = base_env(tmp_path, gh_by_name(log))
    git(copy, env, "config", f"branch.{current_branch(copy, env)}.remote", ".")
    result = run(copy, env)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert [x for x in log.read_text().splitlines() if x.startswith("args: ")] == [
        "args: repo view https://github.com/example-owner/example-copy "
        "--json visibility --jq .visibility"]


def test_start_ignores_git_dir_from_the_environment(copy, tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    log = tmp_path / "gh.log"
    env = base_env(tmp_path, gh_by_name(log))
    git(other, env, "init", "-q")
    git(other, env, "remote", "add", "origin", "https://github.com/example-owner/public-other.git")
    result = run(copy, env, GIT_DIR=str(other / ".git"), GIT_WORK_TREE=str(other))
    assert result.returncode == 0, result.stderr
    assert "public-other" not in log.read_text()


@pytest.mark.parametrize("name,code", [("public-mirror", 1), ("second-copy", 0)])
def test_start_url_push_remote_never_passes_the_token_to_git(copy, tmp_path, name, code):
    log = tmp_path / "gh.log"
    env = base_env(tmp_path, gh_by_name(log))
    git(copy, env, "config", "remote.pushDefault",
        f"https://ZZTOKEN@github.com/example-owner/{name}.git")
    gitlog = tmp_path / "git.log"
    fake_tool(tmp_path / "ghbin", "git",
              f'echo "$*" >> "{gitlog}"\nexec {shutil.which("git")} "$@"\n')
    result = run(copy, env)
    assert result.returncode == code, result.stderr
    assert (COPY_HINT in result.stderr) == (code == 1), result.stderr
    assert f"https://github.com/example-owner/{name}" in log.read_text()
    assert "ZZTOKEN" not in gitlog.read_text()
    assert "ZZTOKEN" not in log.read_text()


def test_start_signal_during_the_claim_leaves_no_half_copy(copy, tmp_path):
    env = base_env(tmp_path, fake_gh(tmp_path / "gh.log", "PRIVATE"))
    real_mkdir = shutil.which("mkdir")
    fake_tool(tmp_path / "ghbin", "mkdir", failing(
        "mkdir", "record", f'{real_mkdir} record && kill -TERM $PPID; exit 0'))
    before = snapshot(copy)
    result = run(copy, env)
    if result.returncode == 0:
        assert_copied(copy)
    else:
        assert snapshot(copy) == before
