"""The medication tracker page must match what was last published as a Claude artifact."""

import hashlib
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
PAGE = ROOT / "tools" / "medication-tracker.html"
RECORD = ROOT / "tools" / "medication-tracker.published"


def test_tracker_page_matches_published_artifact():
    # tools/ is private and is not copied into the public template, which runs this test too.
    if not (PAGE.exists() and RECORD.exists()):
        pytest.skip("no tools/ folder in this tree")
    recorded = RECORD.read_text().split()[0]
    actual = hashlib.sha256(PAGE.read_bytes()).hexdigest()
    assert actual == recorded, (
        "tools/medication-tracker.html has changed since the artifact was published. "
        "Republish the artifact (ask Claude: 'republish the medication tracker'), then put "
        f"{actual} at the top of tools/medication-tracker.published."
    )
