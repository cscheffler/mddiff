"""Tests for model properties not covered elsewhere."""

from __future__ import annotations

from mddiff.models import ChangeType, DiffLine


def test_diff_line_is_edited_true_for_edited():
    line = DiffLine(
        kind=ChangeType.EDITED,
        left_lineno=1,
        right_lineno=1,
        left_text="a\n",
        right_text="b\n",
    )
    assert line.is_edited is True


def test_diff_line_is_edited_false_for_other_kinds():
    for kind in (ChangeType.UNCHANGED, ChangeType.INSERTED, ChangeType.DELETED, ChangeType.SKIPPED):
        line = DiffLine(
            kind=kind,
            left_lineno=1,
            right_lineno=1,
            left_text="a\n",
            right_text="a\n",
        )
        assert line.is_edited is False, f"Expected is_edited=False for {kind}"
