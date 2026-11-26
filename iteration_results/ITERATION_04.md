# Iteration 4 — calibrate.export() wiped prior human labels on re-export

Project: Cited Multi-Agent Researcher
Date: 2026-11-26

## Research

Read `backend/eval/calibrate.py` end to end (the human-calibration tool
for the LLM-as-judge claim reviewer — `python -m backend.eval.calibrate
export` writes claims for a human to label, `score` computes Cohen's
kappa against those labels). The kappa math itself is correct (verified
by hand: `chance = sum(pm[k]*ph[k])/(n*n)` is exactly
`sum(p_model(k)*p_human(k))`, the standard chance-agreement term).

The real bug is in `export()`: it always writes
`"human_label": ""` for every row and unconditionally overwrites
`eval/cases/claim_labels.jsonl` with `LABELS.write_text(...)`. Running
`export` a second time — the obvious thing to do after adding more
dev/regression cases, which the docstring's own workflow invites — wipes
out every human label collected so far, with no warning and no merge.
Calibration progress is silently destroyed by the tool's own normal use.
Zero test coverage existed for this module.

Confirmed the bug is real before touching the actual data file (writing
to the real `eval/cases/claim_labels.jsonl` directly to probe it was
correctly blocked as a destructive action outside test isolation) — wrote
the regression test with `LABELS` monkeypatched to a tmp path instead,
which is also the correct way to test this going forward.

## What changed

- `backend/eval/calibrate.py`: added `_existing_human_labels()`, reading
  any current `LABELS` file into a `(case_id, claim) -> human_label` map
  (only rows whose label is actually one of the `VALID` values). `export()`
  now looks up each new row's label there before defaulting to `""`, so a
  re-export preserves every label a human already filled in and only
  leaves genuinely new rows unlabelled.
- `tests/test_calibrate.py` (new — no test file existed for this module):
  `test_export_preserves_existing_human_labels` (the bug, reproduced then
  fixed) and `test_export_leaves_new_rows_unlabelled` (confirms the merge
  doesn't accidentally mark new claims as pre-labelled).

## Test results

Stashed the fix, confirmed the new test reproduces the original bug:

```
pytest tests/test_calibrate.py -q (fix stashed)
  → FAILED test_export_preserves_existing_human_labels
    (AssertionError: assert '' == 'supported' -- the prior label was gone)
```

Restored the fix:

```
pytest tests/test_calibrate.py -q → 2 passed
pytest -q (full suite)            → 78 -> 80 passed
```

## Left for you (flagged, not guessed)

- No live Gemini/Tavily call was made — the bug and fix are in file
  read/merge logic around an already-mocked `run_case`/`versioning.active`
  call.
- If `eval/cases/claim_labels.jsonl` already exists on disk with real
  human labels from before this fix, nothing here recovers labels that
  were already lost by a prior re-export — this only stops it from
  happening again.
