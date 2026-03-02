"""Tests for cli.py code paths not exercised by subprocess tests."""

from __future__ import annotations

import io
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

import mddiff.cli as cli
from mddiff.cli import _load_input


# ---------------------------------------------------------------------------
# Negative context triggers ValueError → parser.error → SystemExit
# ---------------------------------------------------------------------------

def test_cli_main_negative_context_exits_with_error(tmp_path: Path) -> None:
    left = tmp_path / "left.md"
    right = tmp_path / "right.md"
    left.write_text("alpha\n", encoding="utf-8")
    right.write_text("beta\n", encoding="utf-8")

    with pytest.raises(SystemExit):
        cli.main(["--context", "-1", str(left), str(right)])


# ---------------------------------------------------------------------------
# Stdin reading path in _load_input
# ---------------------------------------------------------------------------

def test_load_input_reads_stdin_when_dash():
    fake_stdin = io.StringIO("# From stdin\n")
    with patch("mddiff.cli.sys.stdin", fake_stdin):
        text, source_id = _load_input("-")
    assert text == "# From stdin\n"
    assert source_id == "stdin"


def test_load_input_reads_file(tmp_path: Path) -> None:
    path = tmp_path / "doc.md"
    path.write_text("# File content\n", encoding="utf-8")
    text, source_id = _load_input(str(path))
    assert text == "# File content\n"
    assert source_id == str(path)
