"""Tests for render.py internals — written before fixes (TDD red phase)."""

from __future__ import annotations

import pytest

from mddiff.models import ChangeType, DiffLine, InlineDiffSegment
from mddiff.render import _render_inline_segments, _render_segment


def _edited_line(left: str, right: str, segments: tuple = ()) -> DiffLine:
    return DiffLine(
        kind=ChangeType.EDITED,
        left_lineno=1,
        right_lineno=1,
        left_text=left,
        right_text=right,
        segments=segments,
    )


def _seg(kind: ChangeType, left: str = "", right: str = "") -> InlineDiffSegment:
    return InlineDiffSegment(kind=kind, left_text=left, right_text=right)


# ---------------------------------------------------------------------------
# _render_inline_segments — kind guard must be a proper ValueError
# ---------------------------------------------------------------------------

def test_render_inline_segments_raises_value_error_for_wrong_kind():
    """_render_inline_segments should raise ValueError (not AssertionError) when
    called with a non-EDITED line.  Using assert in production code is bad
    practice because assertions can be silently disabled with python -O."""
    line = DiffLine(
        kind=ChangeType.DELETED,
        left_lineno=1,
        right_lineno=None,
        left_text="text\n",
        right_text=None,
    )
    with pytest.raises(ValueError):
        _render_inline_segments(line, side="left")


# ---------------------------------------------------------------------------
# _render_inline_segments — fallback when segments tuple is empty
# ---------------------------------------------------------------------------

def test_render_inline_segments_falls_back_to_raw_text_when_no_segments_left():
    line = _edited_line("hello\n", "world\n", segments=())
    result = _render_inline_segments(line, side="left")
    assert result == "hello\n"


def test_render_inline_segments_falls_back_to_raw_text_when_no_segments_right():
    line = _edited_line("hello\n", "world\n", segments=())
    result = _render_inline_segments(line, side="right")
    assert result == "world\n"


# ---------------------------------------------------------------------------
# _render_inline_segments — trailing newline restoration
# ---------------------------------------------------------------------------

def test_render_inline_segments_restores_trailing_newline():
    """When all segments produce text without a trailing newline but the source
    line ends with one, the newline should be re-appended."""
    # Provide a segment whose rendered text (for left side) won't end with \n
    segs = (
        _seg(ChangeType.UNCHANGED, left="hello", right="hello"),
        _seg(ChangeType.DELETED, left=" gone", right=""),
        # No newline segment, but source has \n
    )
    line = _edited_line("hello gone\n", "hello\n", segments=segs)
    result = _render_inline_segments(line, side="left")
    assert result.endswith("\n")


# ---------------------------------------------------------------------------
# _render_segment — side-specific visibility
# ---------------------------------------------------------------------------

def test_render_segment_deleted_returns_empty_for_right_side():
    seg = _seg(ChangeType.DELETED, left="gone", right="")
    assert _render_segment(seg, side="right") == ""


def test_render_segment_deleted_shows_marker_on_left():
    seg = _seg(ChangeType.DELETED, left="gone", right="")
    assert _render_segment(seg, side="left") == "[-gone-]"


def test_render_segment_inserted_returns_empty_for_left_side():
    seg = _seg(ChangeType.INSERTED, left="", right="new")
    assert _render_segment(seg, side="left") == ""


def test_render_segment_inserted_shows_marker_on_right():
    seg = _seg(ChangeType.INSERTED, left="", right="new")
    assert _render_segment(seg, side="right") == "{+new+}"


def test_render_segment_edited_left_side():
    seg = _seg(ChangeType.EDITED, left="old", right="new")
    assert _render_segment(seg, side="left") == "[-old-]"


def test_render_segment_edited_right_side():
    seg = _seg(ChangeType.EDITED, left="old", right="new")
    assert _render_segment(seg, side="right") == "{+new+}"


def test_render_segment_raises_for_unknown_kind():
    seg = _seg(ChangeType.SKIPPED, left="x", right="x")
    with pytest.raises(ValueError):
        _render_segment(seg, side="left")
