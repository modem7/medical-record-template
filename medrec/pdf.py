"""Write PDFs with Playwright and check where the pages break."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from .render import blocks, note_lines
from .view import View

BULLETS = "•◦▪‣·-–*"


def chromium_path(pw) -> str | None:
    """Playwright's own Chromium if present, else the newest one in the cache."""
    default = Path(pw.chromium.executable_path)
    if default.exists():
        return None
    cache = Path.home() / ".cache" / "ms-playwright"
    found = sorted(cache.glob("chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell"),
                   key=lambda p: int(p.parts[-3].rsplit("-", 1)[1]))
    found += sorted(cache.glob("chromium-*/chrome-linux*/chrome"),
                    key=lambda p: int(p.parts[-3].rsplit("-", 1)[1]))
    if not found:
        raise RuntimeError(f"no Chromium found (expected {default}); "
                           "run: uv run playwright install --with-deps chromium")
    return str(found[-1])


def write_pdf(html: str, path: Path) -> None:
    """Render `html` to an A4 PDF at `path`."""
    from playwright.sync_api import sync_playwright

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chromium_path(pw))
        try:
            page = browser.new_page()
            page.set_content(html, wait_until="load")
            page.evaluate("document.fonts.ready")
            page.pdf(path=str(path), format="A4", print_background=True, prefer_css_page_size=True)
        finally:
            browser.close()


def page_count(path: Path) -> int:
    info = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True, check=True).stdout
    return int(re.search(r"^Pages:\s+(\d+)", info, re.M).group(1))


def _norm(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text.lstrip(BULLETS).strip()


def _key(text: str) -> str:
    return _norm(text)[:24].lower()


def _kinds(doc: list[tuple]) -> tuple[set[str], set[str]]:
    """Headings and paragraph starts, taken from the same blocks the HTML is built from."""
    heads: set[str] = set()
    starts: set[str] = set()
    for b in doc:
        kind = b[0]
        if kind in ("title", "h2", "h3"):
            heads.add(_norm(b[1]).lower())
        elif kind == "meta":
            starts |= {_key(f"{k}: {v}") for k, v in b[1]}
        elif kind == "para":
            starts.add(_key(b[1]))
        elif kind == "list":
            starts |= {_key(x) for x in b[1]}
        elif kind == "entry":
            starts.add(_key(b[1]))
            starts |= {_key(x) for x in b[2]}
        elif kind == "note":
            heads.add(_norm(f"Notes: {b[1]}").lower())
            for k, text in note_lines(b[2]):
                if k == "head":
                    heads.add(_norm(text).lower())
                else:
                    starts.add(_key(text))
    return heads, starts


def _pages(path: Path) -> list[list[str]]:
    pages = []
    for i in range(1, page_count(path) + 1):
        txt = subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), str(path), "-"],
                             capture_output=True, text=True, check=True).stdout
        pages.append([n for n in (_norm(line) for line in txt.splitlines()) if n])
    return pages


def check_pages(path: Path, view: View) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for the finished PDF.

    Errors: see check_blocks.
    Warnings: more pages than the audience's max_pages.
    """
    return check_blocks(path, blocks(view), view.max_pages)


def _stream(doc: list[tuple]) -> list[dict]:
    """Headings and item starts in reading order, each tagged with its group.

    A group is a run of headings and the items up to the next heading.
    Items are entries, list items and paragraphs (including note lines).
    """
    out: list[dict] = []
    gid, has_items, title = 0, False, ""

    def head(text: str) -> None:
        nonlocal gid, has_items, title
        if not _key(text):
            return
        if has_items:
            gid, has_items = gid + 1, False
        title = _norm(text)
        out.append({"kind": "head", "key": _key(text), "group": gid, "title": title})

    def item(text: str, kind: str) -> None:
        nonlocal has_items
        if not _key(text):
            return
        has_items = True
        out.append({"kind": kind, "key": _key(text), "group": gid, "title": title})

    for b in doc:
        kind = b[0]
        if kind in ("title", "h2", "h3"):
            head(b[1])
        elif kind == "para":
            item(b[1], "para")
        elif kind == "list":
            for x in b[1]:
                item(x, "para")
        elif kind == "entry":
            item(b[1], "entry")
        elif kind == "note":
            head(f"Notes: {b[1]}")
            for k, text in note_lines(b[2]):
                head(text) if k == "head" else item(text, "para")
    return out


def check_blocks(path: Path, doc: list[tuple], max_pages: int | None) -> tuple[list[str], list[str]]:
    """check_pages for any block list, such as an appointment sheet.

    Errors: a heading at the foot of a page, a page that opens inside a paragraph
    or an entry, a group (heading plus its items) that leaves one item alone
    on either side of a break, and text the check could not follow.
    """
    path = Path(path)
    heads, starts = _kinds(doc)

    def kind(line: str) -> str:
        if line.lower() in heads:
            return "head"
        return "start" if _key(line) in starts else "cont"

    errors: list[str] = []
    warnings: list[str] = []
    pages = _pages(path)
    if max_pages and len(pages) > max_pages:
        warnings.append(f"{path.name}: {len(pages)} pages, over max_pages {max_pages}")

    # Walk the text in order; a marker only advances when its own line turns up.
    marks = _stream(doc)
    on_page: list[int] = [-1] * len(marks)
    opens_on_mark: list[bool] = []
    j = 0
    for p, lines in enumerate(pages):
        first = True
        for line in lines:
            hit = j < len(marks) and _key(line) == marks[j]["key"]
            if first:
                opens_on_mark.append(hit)
                first = False
            if hit:
                on_page[j] = p
                j += 1
        if first:
            opens_on_mark.append(True)
    # If the walk got lost, only the pages before it are checked, and the build fails.
    last = len(pages) - 1
    if j < len(marks):
        last = on_page[j - 1] if j else 0
        errors.append(f"{path.name} page {last + 1}: could not follow the text after this page "
                      f"({len(marks) - j} heading(s) or item(s) not found); the break check is incomplete")

    groups: dict[int, list[int]] = {}
    lost = {m["group"] for m, page in zip(marks, on_page) if page < 0}
    for m, page in zip(marks, on_page):
        if m["kind"] != "head" and m["group"] not in lost:
            groups.setdefault(m["group"], []).append(page)
    titles = {m["group"]: m["title"] for m in marks}

    for i in range(1, last + 1):
        prev, cur = pages[i - 1], pages[i]
        if not prev or not cur:
            continue
        if kind(prev[-1]) == "head":
            errors.append(f"{path.name} page {i}: heading stranded at the foot of the page: {prev[-1][:50]}")
        if not opens_on_mark[i]:
            before = [m for m, page in zip(marks, on_page) if 0 <= page < i and m["kind"] != "head"]
            if before and before[-1]["kind"] == "entry":
                errors.append(f"{path.name} page {i + 1}: splits an entry: {cur[0][:60]}")
            else:
                errors.append(f"{path.name} page {i + 1}: starts mid-paragraph: {cur[0][:60]}")
        for g, item_pages in groups.items():
            k = sum(page < i for page in item_pages)
            rest = len(item_pages) - k
            if k and rest and (k < 2 or rest < 2):
                errors.append(f"{path.name} page {i}-{i + 1}: break leaves one entry alone "
                              f"({k} before, {rest} after) in: {titles[g][:50]}")
    return errors, warnings
