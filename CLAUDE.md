# mddiff — Agent Guidelines

## Workflow: red/green TDD

1. **Write a failing test first.** Before touching production code, add a test
   that asserts the desired behaviour and confirm it fails (red).
2. **Write the minimum code to make it pass** (green). Do not add untested
   behaviour at this stage.
3. **Refactor** once green: remove duplication, dead code, and misleading
   signatures. Re-run the suite after every change.

Do not skip the red phase. If every new test passes on the first run, the test
is either trivially correct (fine) or is not actually exercising the intended
behaviour (investigate).

## Test organisation

| File | What belongs there |
|------|--------------------|
| `tests/test_<module>.py` | Public-API behaviour of `<module>` |
| `tests/test_<module>_internals.py` | Private-function unit tests where the internal logic is non-trivial enough to warrant direct coverage |
| `tests/test_<module>_regressions.py` | Bug-fix tests tied to a specific fixture or previously failing case |
| `tests/test_performance.py` | Timing assertions (marked `@pytest.mark.performance`) |

Rules:
- One concern per test function. Long tests with many unrelated assertions
  belong in separate functions.
- Use `pytest.raises(SomeError, match="keyword")` — never a bare
  `try/except/else` block.
- Prefer direct assertions over snapshot strings for structural properties.
  Reserve exact-string snapshots (like those in `test_diff_regressions.py`)
  for round-trip / rendering correctness where the full output is the spec.
- Helper factories (e.g. `_doc(lines)`, `_seg(kind, left, right)`) live at
  the top of the test file that uses them, not in `conftest.py`, unless they
  are shared across multiple files.

## Coverage

The suite is configured to fail below **95 %** (`--cov-fail-under=95` in
`pyproject.toml`). Aim for **100 %** — the current baseline is 100 %.

When a line is genuinely unreachable (defensive guard, dead branch), **remove
the dead code** rather than annotating it `# pragma: no cover`. A
`# pragma: no cover` comment is a signal that the code path cannot be tested,
which usually means it should not exist.

## Production code standards

### No bare `assert` for guards
`assert` is disabled by `python -O` and raises `AssertionError`, which is
indistinguishable from a programming mistake. Use an explicit `raise
ValueError(...)` for invariant checks in production functions.

```python
# Wrong
assert line.kind is ChangeType.EDITED

# Right
if line.kind is not ChangeType.EDITED:
    raise ValueError(f"Expected EDITED line, got {line.kind!r}")
```

### Accurate return-type annotations
If a function's return type includes `| None`, there must be a reachable code
path that returns `None`. Remove the `| None` (and any callers' null-checks)
when the function always returns a value.

### No dead parameters
Remove keyword arguments that are accepted but never read inside the function
body. They mislead callers and make the signature a lie. The same applies to
parameters that only feed dead branches.

### Dead code must be deleted
Do not leave unreachable branches in place "just in case". They:
- reduce readability
- prevent 100 % coverage
- suggest wrong design intent to future readers

When a refactor makes a branch unreachable, delete the branch and the tests
that were covering it (if any).

## conftest.py

`conftest.py` contains **only**:
- `pytest_collection_modifyitems` — skips `@pytest.mark.performance` tests
  when `--cov` is active (timing assertions are unreliable under coverage
  instrumentation).

Do not add a custom coverage plugin here. `pytest-cov` is a declared
dependency (`[project.optional-dependencies] test`) and handles all coverage
reporting natively via `pyproject.toml`:

```toml
[tool.pytest.ini_options]
addopts = ["--cov=mddiff", "--cov-report=term-missing", "--cov-fail-under=95"]
```

## Module map

```
src/mddiff/
  models.py       — frozen dataclasses: NormalizedDocument, DiffResult, DiffLine,
                    InlineDiffSegment, ChangeType, InlineDiffConfig
  normalize.py    — text → NormalizedDocument (block + inline Markdown canonicalisation)
  diff.py         — NormalizedDocument × 2 → DiffResult (line-level SequenceMatcher)
  inline.py       — str × 2 → tuple[InlineDiffSegment] (token-level SequenceMatcher)
  render.py       — DiffResult → unified-text string  ([-del-] / {+ins+} markers)
  render_html.py  — DiffResult → HTML string (split or unified layout)
  cli.py          — argparse entry point; thin wrapper over diff + render
```

Dependencies between modules flow strictly downward in the list above.
`models.py` imports nothing from the package; `cli.py` imports everything.

## Extending the renderer

`render_html.py` has two layout paths:

- **split** — `_render_split_line_html` renders each `DiffLine` as a single
  `<div>` with two content cells (left / right).
- **unified** — `_render_unified_line_html` renders each `DiffLine` as a
  single row; EDITED lines use `_render_combined_segments` to show deletions
  and insertions inline in one pass.

`_render_unified_content` dispatches on `entry_kind` only. There is
intentionally **no** side-specific rendering path for unified EDITED lines —
`_render_combined_segments` handles both sides in a single pass. Do not
reintroduce a `side` parameter or an `include_newline` flag; the previous
design that had those was removed because it created an unreachable branch.

## Git

- All work goes on a branch named `claude/<task>-<session-id>`.
- Commit messages: imperative present tense subject line, blank line, then a
  brief body explaining *why* (not *what*). Include the session URL as the
  final line.
- Do not push to `main` / `master` directly.
