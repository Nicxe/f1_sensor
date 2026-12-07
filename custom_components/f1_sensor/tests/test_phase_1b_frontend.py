"""Verify the bundled card entry point parses in Node."""

from pathlib import Path
import shutil
import subprocess

import pytest


def test_bundled_card_is_valid_javascript(bundled_card_path: Path) -> None:
    """The shipped card must parse in the same Node runtime used by CI."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is required for frontend syntax validation")
    subprocess.run(
        [node, "--check", str(bundled_card_path)],
        check=True,
        capture_output=True,
        text=True,
    )
