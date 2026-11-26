# Iteration 2 — claim_support.review() crashes on malformed judge JSON

Project: Cited Multi-Agent Researcher
Date: 2026-11-26

## Research

Investigated `backend/improvement/` first (traces.py's derived-signal
citation counter has a real off-by-one that zeroes out single-digit
citation counts — confirmed with a repro, `[1][2]` counted as 0 citations
instead of 2). Did **not** commit that fix: `backend/improvement/` is
entirely gitignored, with the comment "Earlier self-improvement draft
(local only, superseded by backend/selfimprove)" — it's dead/superseded
code, not the real self-improvement path, so a fix there would never be
committed and isn't real value. Left the local file edited (harmless,
untracked either way) and moved to the actual current module.

`backend/selfimprove/proposals.py`, `backend/eval/compare.py`, and
`backend/eval/cases.py` are well-engineered (CAS checks on promotion,
content-hash immutability, A/A noise-floor gating) — read them end to end
looking for a real gap and found the actual bug one level over, in
`backend/eval/claim_support.py`'s `review()`: its fallback for
unparseable judge output only catches `(json.JSONDecodeError, ValueError)`
around `_parse()`. But `_parse()` does `int(d.get("i", k + 1))` — `.get`'s
default only applies when the key is *missing*, not when it's present
with value `None` — so a judge response like `{"i": null, "label": ...}`
(a plausible LLM schema slip, not a hypothetical) raises `TypeError`,
which isn't caught, and crashes `review()` entirely instead of degrading
to "uncertain" the way every other malformed-output path is designed to.
This propagates straight into `backend/eval/compare.py`'s `run_case()`,
used by both `evaluate()` (candidate-vs-baseline promotion gate) and
`proposals.analyze_failures()` — the exact same failure class as
Iteration 1's eval-runner bug, different call site, same root cause
(narrow except clause around LLM-output parsing).

## What changed

- `backend/eval/claim_support.py`: broadened the except clause from
  `(json.JSONDecodeError, ValueError)` to `Exception` around `_parse()`'s
  call, since the intent is clearly "any shape the judge can emit that
  isn't a clean per-claim list degrades to uncertain" — `TypeError` (null
  `"i"`), `KeyError`, `AttributeError` (a dict-shaped claim missing
  expected fields) are all equally "unparseable," not special cases to
  enumerate individually.
- `tests/test_claim_support.py` (new — no test file existed for this
  module at all): `test_parse_handles_clean_judge_output` (happy path),
  `test_review_degrades_to_uncertain_on_null_i_field` (the actual bug),
  `test_review_degrades_to_uncertain_on_no_json_array` (judge refuses/
  rambles, no JSON at all — already worked, kept as a regression guard).

## Test results

Stashed the fix, confirmed the new test reproduces the original bug:

```
pytest tests/test_claim_support.py -q (fix stashed)
  → FAILED test_review_degrades_to_uncertain_on_null_i_field
    (TypeError: int() argument must be ... not 'NoneType', raised from
     claim_support.py:60, uncaught by review()'s except clause)
```

Restored the fix:

```
pytest tests/test_claim_support.py -q → 3 passed
pytest -q (full suite)                → 73 -> 76 passed
```

## Left for you (flagged, not guessed)

- No live Gemini/Tavily call was made — the bug and fix are entirely
  about exception handling around an already-mocked judge call; a live
  call couldn't trigger this specific malformed-JSON shape on demand
  anyway (it depends on the model occasionally emitting `"i": null`,
  which is exactly the kind of rare noise this fallback exists for).
- `backend/improvement/traces.py`'s single-digit citation-count bug
  (described above) was left fixed locally but **uncommitted** — it's
  gitignored/superseded code. If that module is actually still relied on
  anywhere outside git's view, say so and I'll redo the fix as a real
  commit; otherwise it's probably a candidate for deletion rather than
  further maintenance.
