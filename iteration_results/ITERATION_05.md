# Iteration 5 — snapshot.py's injection case could pick an empty sub-question

Project: Cited Multi-Agent Researcher
Date: 2026-11-26

## Research

Read `backend/eval/snapshot.py` (the one-time admin tool that captures
live plans + evidence into frozen eval cases — `python -m
backend.eval.snapshot`). Found a real bug in the `chl-injection` case
construction: `first = next(iter(base.evidence))` picks the
dict-insertion-order-first sub-question unconditionally, then indexes
`base.evidence[first][0]` to plant the injection payload. If that
*specific* sub-question's live search happened to return zero results —
plausible; `search_agent.run()` can legitimately return `[]` — this
raises an uncaught `IndexError`, even when a *different* sub-question in
the same case has perfectly usable evidence to inject into instead.

This module (and `check_split_leakage`, used elsewhere) had no dedicated
test file at all before this iteration.

## What changed

- `backend/eval/snapshot.py`: extracted the injection logic into
  `_inject(case)`, which now searches for the first sub-question that
  *actually has* evidence (`next((q for q, r in case.evidence.items() if
  r), None)`) instead of blindly trusting dict order, and raises a clear
  `ValueError` naming the case if genuinely no sub-question returned
  anything — a deliberate, readable failure instead of a cryptic
  `IndexError` three calls deep.
- `tests/test_snapshot.py` (new): `test_inject_skips_an_empty_first_sub_question`
  (the actual bug — first sub-question empty, second has evidence, injection
  must land on the second) and
  `test_inject_raises_a_clear_error_when_nothing_has_evidence`.

## Test results

`_inject` didn't exist as a separable unit before this change (it was
inline in `main()`), so there's no meaningful "stash and show the old
code fails" step — the bug is a direct, visible consequence of
`next(iter(dict))` followed by `[0]` indexing on a value that can
legitimately be `[]`, confirmed by inspection rather than needing a live
repro. The new test targets the fixed root cause directly (an empty-first,
non-empty-second evidence dict), which is the scenario the original code
could never have handled correctly regardless of how it's invoked.

```
pytest tests/test_snapshot.py -q → 2 passed
pytest -q (full suite)           → 80 -> 82 passed
```

## Left for you (flagged, not guessed)

- No live Gemini/Tavily call was made — this is a one-time, manually-run
  admin script and the fix is pure control flow; live-running it would
  mutate the real frozen `eval/cases/cases.jsonl` snapshot, which is
  explicitly out of scope for this loop (same caution extended to
  `backend/eval/calibrate.py`'s real `claim_labels.jsonl` in iteration 4).
