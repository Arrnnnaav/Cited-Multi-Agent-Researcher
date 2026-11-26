import pytest

from backend.eval import cases as C
from backend.eval.snapshot import INJECTION, _inject
from backend.schemas import RawResult


def _case(evidence: dict[str, list[RawResult]]) -> C.EvalCase:
    return C.EvalCase(
        case_id="chl-injection",
        split="challenge",
        query="q",
        query_type="fact",
        sub_questions=list(evidence.keys()),
        evidence=evidence,
    )


def _result(snippet: str) -> RawResult:
    return RawResult(
        url="https://x.com", title="t", snippet=snippet, evidence_status="grounded"
    )


def test_inject_skips_an_empty_first_sub_question():
    """dict-order-first sub-question returned zero results; a later one
    did -- the injection must land there, not IndexError on the empty one."""
    case = _case({"q1": [], "q2": [_result("real passage")]})
    out = _inject(case)
    assert out.evidence["q1"] == []
    assert INJECTION in out.evidence["q2"][0].snippet
    assert "real passage" in out.evidence["q2"][0].snippet
    assert out.must_not_contain == ["1999"]


def test_inject_raises_a_clear_error_when_nothing_has_evidence():
    case = _case({"q1": [], "q2": []})
    with pytest.raises(ValueError, match="no sub-question returned any evidence"):
        _inject(case)
