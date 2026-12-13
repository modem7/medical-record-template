"""Build a copy of the record on GitHub: an appointment request, then the PDFs.

The workflow discards all output, so every message goes in BUILD-REPORT.md.
The report is written when something failed or there are warnings,
and removed otherwise. It never holds a timestamp, so a repeat run that
finds the same problems leaves it unchanged.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import re
import shutil
import sys
import traceback
from pathlib import Path

import yaml

from . import appointments, model, pdfs
from .model import yaml_problem
from .build import REPO

REQUEST = "appointments/new.yaml"
REPORT = "BUILD-REPORT.md"
REQUEST_KEYS = ("date", "audience", "who")

# Written when the request file is missing, and again after a request is used.
BLANK = """\
# Ask GitHub to make a new appointment folder.
#
# Fill in date and audience below, then commit the change to main.
# date: the day of the appointment, written as YYYY-MM-DD.
# audience: who you will see. Use a name from record/audiences.yaml, such as gp.
# who: optional. The name of the person you will see.
#
# GitHub makes the folder appointments/DATE-AUDIENCE/ and empties this file.
# Fill in prep.yaml in that folder before the appointment,
# and outcome.md after it.
# If the request has a problem, this file is not changed.
# Open BUILD-REPORT.md to see why.

date:
audience:
who:
"""

FAILED = "The build failed. The old PDFs were kept."
REQUEST_FAILED = "The appointment request was not used. The PDFs were built."
WARNINGS = "The PDFs were built, but there are warnings."
CRASHED = "The build stopped because of an unexpected error. The old PDFs were kept."


class RequestError(Exception):
    """A request that cannot be used. The request file stays as it was."""

    def __init__(self, messages: list[str]):
        super().__init__("; ".join(messages))
        self.messages = messages


def _blank(value) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _bad_date(text: str, exc: ValueError) -> str:
    """Name the field whose value YAML read as an impossible date."""
    try:
        plain = yaml.load(text, Loader=yaml.BaseLoader)  # every value as text
    except yaml.YAMLError:
        plain = None
    if isinstance(plain, dict):
        for key, value in plain.items():
            if not isinstance(value, str):
                continue
            try:
                yaml.safe_load(value)
            except ValueError:
                if key == "date":
                    return f"{REQUEST}: date is not a real date ({exc})"
                return (f"{REQUEST}: {key} looks like a date but is not a real date ({exc}). "
                        "Put it in quotes if it is not a date.")
            except Exception:  # noqa: BLE001 - only looking for the date
                continue
    return f"{REQUEST}: a value is not a real date ({exc})"


def _read_request(root: Path) -> dict | None:
    """The filled request, or None if there is nothing to do."""
    folder = root / "appointments"
    path = root / REQUEST
    # Never read or write through a link, even one that points nowhere.
    if folder.is_symlink():
        raise RequestError(["appointments is a link. Replace it with a normal folder."])
    if path.is_symlink():
        raise RequestError([f"{REQUEST} is a link. Replace it with a normal file."])
    if not path.exists():
        folder.mkdir(parents=True, exist_ok=True)
        path.write_text(BLANK, encoding="utf-8")
        return None
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        raise RequestError([f"{REQUEST}: not UTF-8 text. "
                            "Save it as UTF-8 and commit it again."]) from None
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise RequestError([f"{REQUEST}: not valid YAML: {yaml_problem(exc)}"]) from None
    except ValueError as exc:  # an impossible date, such as month 13
        raise RequestError([_bad_date(text, exc)]) from None
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise RequestError([f"{REQUEST}: must hold date, audience and who, one on each line"])
    errors = [f"{REQUEST}: unknown field {k!r} (use date, audience and who)"
              for k in raw if k not in REQUEST_KEYS]
    if not errors and all(_blank(v) for v in raw.values()):
        return None
    if _blank(raw.get("date")):
        errors.append(f"{REQUEST}: date is required")
    audience = raw.get("audience")
    if _blank(audience):
        errors.append(f"{REQUEST}: audience is required")
    elif not isinstance(audience, str):
        errors.append(f"{REQUEST}: audience must be a single word, such as gp")
    who = raw.get("who")
    if not _blank(who) and (isinstance(who, bool) or not isinstance(who, (str, int, float))):
        errors.append(f"{REQUEST}: who must be text")
    if errors:
        raise RequestError(errors)
    return raw


def _make_appointment(root: Path, raw: dict) -> None:
    try:
        record = model.load(root)
    except model.RecordError:
        raise RequestError([(f"{REQUEST}: the record has problems, so no appointment was made. "
                             "See the build messages below.")]) from None
    who = "" if _blank(raw.get("who")) else str(raw["who"]).strip()
    try:
        appointments.new_appointment(record, raw["audience"].strip(), raw["date"], who)
    except KeyError as exc:
        raise RequestError([f"{REQUEST}: audience: {exc.args[0]}"]) from None
    except ValueError as exc:
        raise RequestError([f"{REQUEST}: date: {exc}"]) from None
    except FileExistsError:
        name = f"{appointments.full_date(raw['date'])}-{raw['audience'].strip()}"
        raise RequestError([f"{REQUEST}: appointments/{name} already exists"]) from None
    except model.RecordError as exc:
        raise RequestError([(f"{REQUEST}: an existing appointment has problems, "
                             "so no appointment was made."), *exc.errors]) from None
    (root / REQUEST).write_text(BLANK, encoding="utf-8")


def _request(root: Path) -> list[str]:
    """Handle the request file. Returns the problems found, if any."""
    try:
        raw = _read_request(root)
        if raw is not None:
            _make_appointment(root, raw)
    except RequestError as exc:
        return exc.messages
    except Exception:  # noqa: BLE001 - reported, never raised
        return [f"{REQUEST}: unexpected error:", traceback.format_exc().rstrip()]
    return []


def _build(root: Path) -> tuple[int, str]:
    """Run the pdfs build. Returns its exit code and everything it printed."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = pdfs.main(["--root", str(root)])
    return code, out.getvalue()


def fence(text: str) -> str:
    """Text in a fenced block that no run of backticks inside it can close."""
    longest = max((len(m) for m in re.findall(r"`+", text)), default=0)
    mark = "`" * max(3, longest + 1)
    return f"{mark}text\n{text.rstrip()}\n{mark}"


def _scrub(text: str, root: Path) -> str:
    """Remove the root folder from paths, so the report shows repository paths."""
    for prefix in (f"{root}/", str(root)):
        text = text.replace(prefix, "")
    return text


def _report(status: str, request: list[str], build: str) -> str:
    parts = ["# Build report", "", status, ""]
    if status != WARNINGS:
        parts += ["Fix the problems below, then commit the change to main.", ""]
    if request:
        parts += ["## Appointment request", "",
                  f"The file {REQUEST} was not changed.", "",
                  fence("\n".join(request)), ""]
    if build.strip():
        parts += ["## Build messages", "", fence(build), ""]
    return "\n".join(parts)


def _write_report(root: Path, text: str | None) -> None:
    path = root / REPORT
    if text is None:
        path.unlink(missing_ok=True)
    else:
        path.write_text(text, encoding="utf-8")


def _run(root: Path) -> int:
    request = _request(root)
    try:
        code, output = _build(root)
    except Exception:  # noqa: BLE001 - reported, never raised
        _write_report(root, _scrub(_report(CRASHED, request, traceback.format_exc()), root))
        return 1
    # Leave out the list of files written and the closing count.
    count = re.compile(r"\d+ PDF\(s\) in \d+ folder\(s\)")
    build = "\n".join(line for line in output.splitlines()
                      if not line.startswith("wrote ") and not count.fullmatch(line))
    warned = any(line.startswith("warning:") for line in output.splitlines())
    if code != 0:
        status = FAILED
    elif request:
        status = REQUEST_FAILED
    elif warned:
        status = WARNINGS
    else:
        _write_report(root, None)
        return 0
    _write_report(root, _scrub(_report(status, request, build), root))
    return 0 if status == WARNINGS else 1


def start(root: Path, starter: Path) -> int:
    """Copy the blank starter record into place on first use.

    starter/record becomes record/ and starter/documents/index.yaml becomes
    documents/index.yaml. Nothing that exists is overwritten. Returns 0 when
    copied, 1 when anything is in the way or the starter is incomplete.

    This does not check that the repository is private: it copies only blank
    starter files. The record workflow checks visibility before it runs this
    and again before it pushes, and that check is the only guard.
    """
    src_record = starter / "record"
    src_index = starter / "documents" / "index.yaml"
    record = root / "record"
    documents = root / "documents"
    index = documents / "index.yaml"
    if not src_record.is_dir() or not src_index.is_file():
        print("The starter folder is missing or incomplete, so nothing was copied.")
        return 1
    for path in (record, index):
        if path.exists() or path.is_symlink():
            print(f"{path.relative_to(root)} already exists, so nothing was copied.")
            return 1
    if documents.is_symlink() or (documents.exists() and not documents.is_dir()):
        print("documents is not a normal folder, so nothing was copied.")
        return 1
    made_documents = not documents.exists()
    try:
        shutil.copytree(src_record, record, symlinks=True)
        documents.mkdir(exist_ok=True)
        shutil.copyfile(src_index, index)
    except OSError as exc:
        # Undo only what this run made.
        shutil.rmtree(record, ignore_errors=True)
        index.unlink(missing_ok=True)
        if made_documents:
            with contextlib.suppress(OSError):
                documents.rmdir()
        print(f"Could not copy the starter record: {exc.strerror or exc}")
        return 1
    print("Copied the starter record into record/ and documents/index.yaml.")
    return 0


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m medrec.web",
                                description="Make a requested appointment, rebuild pdfs/ "
                                            f"and write {REPORT} if something needs attention.")
    p.add_argument("--root", type=Path, default=REPO, help="data root (default: the repository)")
    p.add_argument("--start", action="store_true",
                   help="copy the blank starter record into place, then stop")
    p.add_argument("--starter", type=Path, default=REPO / "starter",
                   help="starter folder (default: starter in the repository)")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    root = args.root.resolve()
    if args.start:
        return start(root, args.starter.resolve())
    try:
        return _run(root)
    except Exception:  # noqa: BLE001 - reported, never raised
        with contextlib.suppress(Exception):
            _write_report(root, _scrub(_report(CRASHED, [], traceback.format_exc()), root))
        return 1


if __name__ == "__main__":
    sys.exit(main())
