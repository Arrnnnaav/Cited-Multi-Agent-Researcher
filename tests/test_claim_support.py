from unittest.mock import AsyncMock, patch

from backend.eval.claim_support import _parse, review
from backend.schemas import CitedSource


def _source(i: int) -> CitedSource:
    return CitedSource(
        id=i, url=f"https://x.com/{i}", title="t", snippet="s", credibility_score=0.8
    )


def test_parse_handles_clean_judge_output():
    out = _parse('[{"i": 1, "label": "supported", "reason": "ok"}]', 1)
    assert out == [{"label": "supported", "reason": "ok"}]


async def test_review_degrades_to_uncertain_on_null_i_field():
    """A judge response with "i": null (present but not a usable int) must
    degrade every claim to "uncertain", not crash review() -- it used to:
    _parse's int(d.get("i", k+1)) raises TypeError for a null/non-numeric
    "i", which the caller only caught (json.JSONDecodeError, ValueError)."""
    with patch(
        "backend.eval.claim_support.llm.generate_text",
        new_callable=AsyncMock,
        return_value='[{"i": null, "label": "supported", "reason": "x"}]',
    ):
        reviews = await review("The sky is blue [1].", [_source(1)])
    assert len(reviews) == 1
    assert reviews[0].label == "uncertain"
    assert reviews[0].reason == "unparseable judge output"


async def test_review_degrades_to_uncertain_on_no_json_array():
    with patch(
        "backend.eval.claim_support.llm.generate_text",
        new_callable=AsyncMock,
        return_value="I cannot comply with this request.",
    ):
        reviews = await review("The sky is blue [1].", [_source(1)])
    assert len(reviews) == 1
    assert reviews[0].label == "uncertain"
