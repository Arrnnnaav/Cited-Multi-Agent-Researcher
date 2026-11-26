# Iteration 3 — Wire up the dead `/feedback` feature end to end

Project: Cited Multi-Agent Researcher
Date: 2026-11-26

## Research

Read `backend/api/routes.py` end to end. `POST /feedback` and
`records.add_feedback()` are fully built and already unit-tested at the
storage layer (`tests/test_m0_m1.py`), but tracing the actual call chain
from the frontend found the route is **never called by anything**:

- `frontend/src/useResearch.ts`'s SSE handler drops `run_id` from the
  `"sources"` event when building `meta` (the type already carries it
  optionally — `types.ts`'s `SSEEvent` — it's just discarded).
- No component anywhere calls `fetch(.../feedback)`.
- `tests/test_routes.py` had zero coverage of the `/feedback` HTTP route
  itself (only the storage function underneath it).

So a fully working backend feature (rating a run 👍/👎, which
`backend/records.py`'s own docstring says is "the raw material for
measuring and later improving citation quality") had no way to actually
be triggered. This is the "genuinely useful feature" category the loop
asks for, not a bug fix.

Also found and fixed a small, real doc inaccuracy while in this area:
`CLAUDE.md`'s Conventions section said "Frontend SSE consumer in
`ResearchStream.tsx`" — that file doesn't exist; the real consumer is
`useResearch.ts`, and it also handles a `"done"` event type CLAUDE.md
didn't mention.

## What changed

- `frontend/src/types.ts`: `ResearchMeta` now carries `run_id?: string`.
- `frontend/src/useResearch.ts`: keeps `run_id` from the `"sources"`
  event; added `sendFeedback(runId, rating)` that POSTs to `/feedback`
  and records locally that feedback was sent (so the UI doesn't offer to
  rate twice). A failed POST is swallowed, not surfaced as a page error —
  feedback is best-effort and must never disrupt an answer already shown.
- `frontend/src/components/AnswerView.tsx`: when a run is `"done"` and has
  a `run_id`, shows "Was this answer helpful?" with 👍/👎 buttons;
  swaps to "Thanks for the feedback." once sent.
- `frontend/src/App.tsx`: wires `feedbackSent`/`sendFeedback` through.
- `tests/test_routes.py`: added `test_feedback_for_unknown_run_id_is_404`
  and `test_feedback_for_known_run_id_is_recorded` — the HTTP route
  itself had no test before this, only the storage layer underneath it.
- `CLAUDE.md`: corrected the stale `ResearchStream.tsx` reference and
  added the undocumented `"done"` event type.

## Test results

```
pytest tests/test_routes.py -q → 6 passed (2 new)
pytest -q (full backend suite) → 76 -> 78 passed
```

Frontend has no test framework configured (no vitest/jest in
`package.json` — `tsc -b && vite build` and `eslint .` are the only
existing checks). Relied on those as the verification bar here, same as
the project's own existing standard:

```
cd frontend && npm run build → tsc -b succeeded, vite build succeeded
cd frontend && npm run lint  → clean, no errors
```

This is a real limitation worth naming honestly: the conditional logic in
`useResearch.ts`'s `sendFeedback` (disable-after-send, swallow network
errors) is verified by type-checking and manual trace through the code,
not by a runnable unit test, because no frontend test tooling exists in
this repo to add one to without introducing a new dependency for a single
feature (would be disproportionate — YAGNI).

## Left for you (flagged, not guessed)

- If frontend test coverage becomes a priority, vitest + @testing-library/react
  would be the natural next addition — not added here since this is the
  first piece of frontend logic complex enough to actually need it.
