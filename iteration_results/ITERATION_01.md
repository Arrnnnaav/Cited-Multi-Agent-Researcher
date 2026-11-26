# Iteration 1 — Eval runner loses every query's results on one failure

Project: Cited Multi-Agent Researcher
Date: 2026-11-26

## Research

Read the agent pipeline end to end (`orchestrator.py`, `citation_agent.py`,
`search_agent.py`, `search_providers.py`, `_gemini.py`, `redis_layer.py`,
`synthesis_agent.py`, `judge_agent.py`) looking for a real bug rather than a
cosmetic one. Most of the pipeline is already careful (per-model quota
failover with Redis-shared exhaustion state, rate-limit windows, URL
dedup before citation numbering, defensive `duplicate_source`/
`unused_source` checks in `citation_checks.py` that are redundant today
given `citation_agent.run()`'s own upstream dedup but correctly defensive
for any future caller that builds a `CitedSource` list by hand).

Found a real one in `backend/eval/runner.py`: `run()` loops over the 10
`TEST_QUERIES`, and if *any single query* throws — most plausibly
`judge_agent.run()` raising on malformed JSON from the LLM (it does
`json.loads(text)` and `float(data["factuality"])` with no error handling
at all) — the exception propagates immediately out of the whole loop.
Every query's results, including the 9 that may have already succeeded,
are discarded; no `EvalResult` list is returned and no HTML report is
written, directly contradicting the module's own docstring promise
("Eval runner produces `eval/reports/YYYY-MM-DD-HH-MM.html`").

Traced the consequence further in `backend/jobs.py`: a failed job is
retried up to `MAX_ATTEMPTS = 3`, and each retry re-runs `runner.run()`
**from scratch** — all 10 queries again, each with its own live search +
synthesis + judge calls. A single consistently-flaky query (e.g. one
topic the judge model reliably mis-formats its JSON for) loses the
*entire* eval 3 times over and burns 3x the quota doing it, before
landing in the dead-letter stream with nothing to show for any of it.

## What changed

- `backend/eval/runner.py`: wrapped each query's `orchestrator.run()` +
  `judge_run()` call in `try/except Exception`, logging and skipping that
  one query rather than aborting the whole batch. If literally every
  query fails, still raises (there would be nothing to report and
  `_write_report`'s `sum(...) / len(results)` would divide by zero
  otherwise) — this is the one case where failing loudly is correct.
- `tests/test_eval_runner.py`: added
  `test_run_skips_a_failing_query_and_keeps_the_rest` (judge raises on
  query 1 of 10 via `side_effect`, asserts the other 9 still come back)
  and `test_run_raises_when_every_query_fails` (every query raises,
  asserts `run()` itself raises rather than silently returning `[]`).

## Test results

Wrote the regression test first and confirmed it reproduces the bug
against the original code:

```
pytest tests/test_eval_runner.py -q (before the fix)
  → FAILED test_run_skips_a_failing_query_and_keeps_the_rest
    (ValueError: bad json propagated out of run(), as expected)
```

After the fix:

```
pytest tests/test_eval_runner.py -q → 4 passed
pytest -q (full suite)              → 71 -> 73 passed
```

## Left for you (flagged, not guessed)

- No live Gemini/Tavily call was made this iteration — the bug and fix
  are entirely in control flow around the (already-mocked) judge/search
  calls, so a live call would have proven nothing extra. `GOOGLE_API_KEY`
  and `TAVILY_API_KEY` are both configured in `.env` if a later iteration
  needs one.
