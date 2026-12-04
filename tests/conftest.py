"""Shared test helpers. All data is fictional."""

import shutil
from pathlib import Path

import pytest
import yaml

DEMO = Path(__file__).parent / "fixtures" / "demo"
MARKERS = ("ZZ-PRIVATE-NOTE-MARKER", "ZZ-NOTES-MARKER", "ZZ-HIDDEN-ITEM-MARKER")


@pytest.fixture
def demo(tmp_path):
    """A writable copy of the demo fixture."""
    root = tmp_path / "demo"
    shutil.copytree(DEMO, root)
    return root


def edit(root: Path, rel: str, change) -> None:
    """Load a YAML file, let `change` mutate it, write it back."""
    path = root / rel
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    change(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False))
