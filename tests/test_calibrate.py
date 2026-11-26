import json
from unittest.mock import AsyncMock, patch

from backend.eval import calibrate


def _case(case_id: str, split: str):
    return type("C", (), {"case_id": case_id, "split": split})()


def _run_case_result(claim: str) -> dict:
    return {
        "reviews": [{"claim": claim, "cited": [1], "label": "supported"}],
        "passages": {1: "passage text"},
    }


async def test_export_preserves_existing_human_labels(tmp_path):
    """Re-running export (e.g. after adding more dev cases) must not
    discard human_label values already filled in -- it used to always
    write human_label: '' for every row, unconditionally overwriting the
    file."""
    labels_path = tmp_path / "claim_labels.jsonl"
    labels_path.write_text(
        json.dumps(
            {
                "case_id": "c1",
                "claim": "The sky is blue [1].",
                "cited": [1],
                "passages": {"1": "old passage"},
                "model_label": "supported",
                "human_label": "supported",
            }
        )
        + "\n"
    )

    with patch.object(calibrate, "LABELS", labels_path):
        with patch(
            "backend.eval.calibrate.C.load",
            side_effect=lambda split: [_case("c1", split)] if split == "dev" else [],
        ):
            with patch(
                "backend.eval.calibrate.run_case",
                new_callable=AsyncMock,
                return_value=_run_case_result("The sky is blue [1]."),
            ):
                with patch(
                    "backend.eval.calibrate.versioning.active", return_value="v1"
                ):
                    n = await calibrate.export()

    assert n == 1
    rows = [json.loads(l) for l in labels_path.read_text().splitlines() if l.strip()]
    assert rows[0]["human_label"] == "supported"


async def test_export_leaves_new_rows_unlabelled(tmp_path):
    labels_path = tmp_path / "claim_labels.jsonl"

    with patch.object(calibrate, "LABELS", labels_path):
        with patch(
            "backend.eval.calibrate.C.load",
            side_effect=lambda split: [_case("c2", split)] if split == "dev" else [],
        ):
            with patch(
                "backend.eval.calibrate.run_case",
                new_callable=AsyncMock,
                return_value=_run_case_result("A new claim [1]."),
            ):
                with patch(
                    "backend.eval.calibrate.versioning.active", return_value="v1"
                ):
                    await calibrate.export()

    rows = [json.loads(l) for l in labels_path.read_text().splitlines() if l.strip()]
    assert rows[0]["human_label"] == ""
