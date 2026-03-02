"""Tests for render_html.py internals — written in TDD red/green style."""

from __future__ import annotations

import pytest

from mddiff import HtmlRenderOptions, diff, render_html
from mddiff.render_html import (
    _ClassRegistry,
    _normalize_prefix,
    _normalize_unified_text,
    _render_combined_segments,
    _render_gutter,
    _render_side_content,
    _segment_text,
)
from mddiff.models import ChangeType, DiffLine, InlineDiffSegment


def _seg(kind: ChangeType, left: str = "", right: str = "") -> InlineDiffSegment:
    return InlineDiffSegment(kind=kind, left_text=left, right_text=right)


# ---------------------------------------------------------------------------
# render_html — invalid layout raises ValueError
# ---------------------------------------------------------------------------

def test_render_html_invalid_layout_raises():
    result = diff("a\n", "b\n")
    # HtmlRenderOptions accepts any str at runtime (Literal not enforced)
    opts = HtmlRenderOptions(layout="bogus")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="bogus"):
        render_html(result, opts)


# ---------------------------------------------------------------------------
# render_html — unified layout with pure insertions and deletions
# (covers _render_unified_line_html non-EDITED branches and
#  _render_unified_content DELETED/INSERTED/UNCHANGED paths)
# ---------------------------------------------------------------------------

def test_render_html_unified_deleted_line():
    result = diff("alpha\nbeta\n", "alpha\n")
    html = render_html(result, HtmlRenderOptions(layout="unified"))
    assert "mddiff-line--deleted" in html
    assert "mddiff-line--unchanged" in html


def test_render_html_unified_inserted_line():
    result = diff("alpha\n", "alpha\nbeta\n")
    html = render_html(result, HtmlRenderOptions(layout="unified"))
    assert "mddiff-line--inserted" in html
    assert "mddiff-line--unchanged" in html


def test_render_html_unified_unchanged_line_content():
    """Unchanged lines in unified mode should have their text rendered."""
    result = diff("same\nold\n", "same\nnew\n")
    html = render_html(result, HtmlRenderOptions(layout="unified"))
    assert "same" in html


# ---------------------------------------------------------------------------
# render_html — unified layout with show_line_numbers=False
# ---------------------------------------------------------------------------

def test_render_html_unified_no_line_numbers():
    result = diff("a\n", "b\n")
    html = render_html(result, HtmlRenderOptions(layout="unified", show_line_numbers=False))
    assert "mddiff-gutter--hidden" in html


# ---------------------------------------------------------------------------
# render_html — empty line in unified (covers content_empty branch)
# ---------------------------------------------------------------------------

def test_render_html_unified_empty_line_gets_content_empty_class():
    """An empty line (blank line diff) should carry the content--empty class."""
    result = diff("a\n\nb\n", "a\n\nc\n", context=1)
    html = render_html(result, HtmlRenderOptions(layout="unified"))
    assert "mddiff-content--empty" in html


# ---------------------------------------------------------------------------
# _render_combined_segments — DELETED inline segment
# ---------------------------------------------------------------------------

def test_render_combined_segments_deleted_inline_segment():
    """A line where text was deleted (not replaced) should emit a deleted span."""
    classes = _ClassRegistry("mddiff")
    segs = (
        _seg(ChangeType.UNCHANGED, left="hello", right="hello"),
        _seg(ChangeType.DELETED, left=" world", right=""),
    )
    line = DiffLine(
        kind=ChangeType.EDITED,
        left_lineno=1,
        right_lineno=1,
        left_text="hello world\n",
        right_text="hello\n",
        segments=segs,
    )
    html = _render_combined_segments(line, classes)
    assert "mddiff-segment--deleted" in html
    assert "world" in html


def test_render_combined_segments_inserted_inline_segment():
    """A line where text was inserted should emit an inserted span."""
    classes = _ClassRegistry("mddiff")
    segs = (
        _seg(ChangeType.UNCHANGED, left="hello", right="hello"),
        _seg(ChangeType.INSERTED, left="", right=" world"),
    )
    line = DiffLine(
        kind=ChangeType.EDITED,
        left_lineno=1,
        right_lineno=1,
        left_text="hello\n",
        right_text="hello world\n",
        segments=segs,
    )
    html = _render_combined_segments(line, classes)
    assert "mddiff-segment--inserted" in html
    assert "world" in html


def test_render_combined_segments_skips_newline_only_inserted():
    """An INSERTED segment whose entire text is a newline should be omitted
    from the unified single-row rendering (newlines would break the layout)."""
    classes = _ClassRegistry("mddiff")
    segs = (
        _seg(ChangeType.UNCHANGED, left="text", right="text"),
        _seg(ChangeType.INSERTED, left="", right="\n"),
    )
    line = DiffLine(
        kind=ChangeType.EDITED,
        left_lineno=1,
        right_lineno=1,
        left_text="text",
        right_text="text\n",
        segments=segs,
    )
    html = _render_combined_segments(line, classes)
    # The \n-only INSERTED segment must not appear as raw newline content
    assert "\n" not in html


# ---------------------------------------------------------------------------
# _segment_text — INSERTED on left side returns None
# ---------------------------------------------------------------------------

def test_segment_text_inserted_on_left_returns_none():
    seg = _seg(ChangeType.INSERTED, left="", right="added")
    assert _segment_text(seg, "left") is None


def test_segment_text_deleted_on_right_returns_none():
    seg = _seg(ChangeType.DELETED, left="gone", right="")
    assert _segment_text(seg, "right") is None


def test_segment_text_unchanged_returns_correct_side():
    seg = _seg(ChangeType.UNCHANGED, left="L", right="R")
    assert _segment_text(seg, "left") == "L"
    assert _segment_text(seg, "right") == "R"


# ---------------------------------------------------------------------------
# _render_gutter — hidden flag
# ---------------------------------------------------------------------------

def test_render_gutter_hidden_adds_hidden_class():
    classes = _ClassRegistry("mddiff")
    html = _render_gutter(None, "left", classes, hidden=True)
    assert "mddiff-gutter--hidden" in html


def test_render_gutter_with_lineno():
    classes = _ClassRegistry("mddiff")
    html = _render_gutter(42, "right", classes)
    assert "42" in html
    assert 'data-lineno="42"' in html


def test_render_gutter_none_lineno_no_data_attr():
    classes = _ClassRegistry("mddiff")
    html = _render_gutter(None, "left", classes)
    assert "data-lineno" not in html
    assert "mddiff-gutter--empty" in html


# ---------------------------------------------------------------------------
# _normalize_prefix — edge cases
# ---------------------------------------------------------------------------

def test_normalize_prefix_whitespace_only_falls_back():
    """A prefix of only spaces should fall back to 'mddiff'."""
    assert _normalize_prefix("   ") == "mddiff"


def test_normalize_prefix_all_invalid_chars_falls_back():
    """A prefix with no alphanumeric or -/_ chars should fall back to 'mddiff'."""
    assert _normalize_prefix("@#$%!") == "mddiff"


def test_normalize_prefix_empty_string_falls_back():
    assert _normalize_prefix("") == "mddiff"


def test_normalize_prefix_valid_chars_preserved():
    assert _normalize_prefix("my-prefix") == "my-prefix"


def test_normalize_prefix_strips_invalid_chars():
    assert _normalize_prefix("my@prefix") == "myprefix"


# ---------------------------------------------------------------------------
# render_html — split layout with INSERTED-only inline segment (covers
# _render_inline_segments "return None" branch in HTML renderer)
# ---------------------------------------------------------------------------

def test_render_html_split_inline_inserted_segment():
    """Split layout left-side cell should omit INSERTED inline segments."""
    # "hello" → "hello world" produces an INSERTED inline segment
    result = diff("hello\n", "hello world\n")
    html = render_html(result, HtmlRenderOptions(layout="split"))
    # Left side should not contain "world" (it was only inserted)
    # Right side should contain "world" with inserted class
    assert "mddiff-segment--inserted" in html


# ---------------------------------------------------------------------------
# _render_side_content — fallback when all segments produce no output
# (covers lines 416-417: the else branch after _render_inline_segments returns "")
# ---------------------------------------------------------------------------

def test_render_side_content_falls_back_to_raw_text_when_segments_empty_for_side():
    """When every inline segment is invisible on one side (e.g. all are INSERTED),
    _render_side_content should fall back to the raw line text."""
    classes = _ClassRegistry("mddiff")
    # All segments are INSERTED → nothing visible on the left side
    segs = (
        _seg(ChangeType.INSERTED, left="", right="hello"),
        _seg(ChangeType.INSERTED, left="", right=" world"),
    )
    line = DiffLine(
        kind=ChangeType.EDITED,
        left_lineno=1,
        right_lineno=1,
        left_text="hello world\n",
        right_text="hello world\n",
        segments=segs,
    )
    html = _render_side_content(line, "left", classes)
    # The raw left_text must appear because segments produced nothing
    assert "hello world" in html


# ---------------------------------------------------------------------------
# _render_combined_segments — DELETED segment with empty-after-strip text
# (covers line 502: the continue for empty DELETED text)
# ---------------------------------------------------------------------------

def test_render_combined_segments_skips_newline_only_deleted():
    """A DELETED segment whose text is only a newline should be omitted."""
    classes = _ClassRegistry("mddiff")
    segs = (
        _seg(ChangeType.UNCHANGED, left="text", right="text"),
        _seg(ChangeType.DELETED, left="\n", right=""),
    )
    line = DiffLine(
        kind=ChangeType.EDITED,
        left_lineno=1,
        right_lineno=1,
        left_text="text\n",
        right_text="text",
        segments=segs,
    )
    html = _render_combined_segments(line, classes)
    assert "\n" not in html


# ---------------------------------------------------------------------------
# _normalize_unified_text — empty-string fast path
# (covers line 520: return "" for empty input)
# ---------------------------------------------------------------------------

def test_normalize_unified_text_empty_string():
    assert _normalize_unified_text("") == ""


def test_normalize_unified_text_strips_newlines():
    assert _normalize_unified_text("hello\nworld") == "helloworld"
