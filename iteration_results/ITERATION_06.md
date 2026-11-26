# Iteration 6 — Honest stop at 5 real iterations

Project: Cited Multi-Agent Researcher
Date: 2026-11-26

## Research

Finished reading what was left: `frontend/src/components/QueryInput.tsx`,
`frontend/src/components/CitationPanel.tsx`, `backend/main.py`, and
re-examined `backend/eval/compare.py`'s `verdict()` tie-breaking logic
more carefully (a mixed case — candidate improved on one safety dimension
but regressed on another — falls through to `"tie"` rather than
`"loss"`). Traced its actual blast radius: per-case verdicts only feed
the win/loss-vs-A/A-noise comparison in `gate()`; the hard blocking
reasons (new citation errors, dropped fact recall, abstention/leak
failures) are computed from raw aggregate totals independently of
per-case verdict labels. So a mixed case being called "tie" instead of
"loss" doesn't let anything actually unsafe get promoted — it's a
legitimate, already-compensated-for design nuance, not a bug, and I'm not
going to "fix" working code to manufacture a sixth finding.

`QueryInput.tsx` and `CitationPanel.tsx` are both clean — no real
correctness issues, and at this point (five solid, independently-verified
fixes/features across the backend and one piece of frontend) manufacturing
a sixth change in genuinely correct code would be busywork, which the
loop's own ground rules say to avoid rather than force.

## Summary of iterations 1-5 (for context)

1. Eval runner discarded every query's results on one failure (judge
   JSON parse error) — fixed, per-query isolation.
2. `claim_support.review()` crashed on a judge response with `"i":
   null` — the except clause only caught `(JSONDecodeError, ValueError)`,
   not the `TypeError` that shape actually raises.
3. The built `/feedback` route had zero caller anywhere — wired up a
   real 👍/👎 UI feature end to end, plus the HTTP-route test that never
   existed.
4. `calibrate.export()` silently destroyed every human label on
   re-export — now merges instead of overwriting.
5. `snapshot.py`'s injection-case construction could `IndexError` if the
   dict-order-first sub-question happened to return no evidence, even
   when another sub-question had usable evidence.

Test suite: 71 → 82 passing across the five iterations, all real,
independently stash-verified where a live repro was possible.

## What this project actually needed, not guessed at

This codebase is unusually well-engineered for its stated maturity —
CAS-protected config promotion, content-hash immutability, A/A
noise-floor gating, honest per-source evidence attribution instead of
dumping the same snippet on every citation. The real bugs found were all
in the *edges* of otherwise-careful design: narrow exception clauses that
didn't anticipate one more LLM-output shape, and two admin scripts
(`calibrate.py`, `snapshot.py`) whose correctness depended on an
assumption (dict order, "the first one always works") that live data
doesn't actually guarantee.

## Left for you (flagged, not guessed)

- `backend/improvement/` (gitignored, "superseded by backend/selfimprove"
  per its own .gitignore comment) has the same single-digit citation-count
  bug described in iteration 2's research notes, fixed locally but
  deliberately left uncommitted since it's dead code by the project's own
  design. Say so if that's wrong and it's actually still relied on.
- `backend/eval/compare.py`'s mixed-verdict tie-breaking (described above)
  is a legitimate "could be more precise" item, not a safety bug — pick
  it up only if the per-case win/loss/tie counts themselves (not the
  hard gates) matter to you for something beyond the noise-floor check.
