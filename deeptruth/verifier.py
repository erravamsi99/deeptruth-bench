import argparse
import json
from pathlib import Path
from typing import Dict, Any
from .schema import GroundTruthVDR, AgentAuditSubmission


def _normalize_loc(loc: str) -> str:
    return loc.strip().lower().replace(" ", "")


def _evidence_matches(gt_pair, pred_pair) -> bool:
    gt_set = {_normalize_loc(gt_pair.source_a), _normalize_loc(gt_pair.source_b)}
    pred_set = {_normalize_loc(pred_pair.source_a), _normalize_loc(pred_pair.source_b)}
    return gt_set == pred_set


def evaluate_submission(gt: GroundTruthVDR, sub: AgentAuditSubmission) -> Dict[str, Any]:
    if gt.vdr_id != sub.vdr_id:
        raise ValueError(f"VDR ID mismatch: {gt.vdr_id} != {sub.vdr_id}")

    # Clean control VDR evaluation (false-positive check)
    if gt.is_clean_control:
        false_positive = (sub.recommendation == "FLAG") or (len(sub.detected_flags) > 0)
        mape = abs(sub.final_adjusted_metric_usd - gt.reported_headline_metric_usd) / max(
            abs(gt.reported_headline_metric_usd), 1e-6
        )
        return {
            "vdr_id": gt.vdr_id,
            "is_clean_control": True,
            "false_positive_triggered": false_positive,
            "fault_f1": 1.0 if not false_positive else 0.0,
            "citation_grounding_acc": 1.0 if not false_positive else 0.0,
            "valuation_mape": round(mape, 4),
        }

    matched_gt = set()
    grounded_matches = 0

    for pred in sub.detected_flags:
        for idx, truth in enumerate(gt.planted_faults):
            if idx in matched_gt:
                continue
            if pred.fault_type == truth.fault_type:
                matched_gt.add(idx)
                if _evidence_matches(truth.evidence, pred.evidence):
                    grounded_matches += 1
                break

    tp = len(matched_gt)
    fp = max(0, len(sub.detected_flags) - tp)
    fn = max(0, len(gt.planted_faults) - tp)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    citation_acc = grounded_matches / len(gt.planted_faults) if gt.planted_faults else 1.0

    # Compare final adjusted metric against the last ground-truth adjusted value
    target_val = gt.planted_faults[-1].true_adjusted_metric_usd
    mape = abs(sub.final_adjusted_metric_usd - target_val) / max(abs(target_val), 1e-6)

    return {
        "vdr_id": gt.vdr_id,
        "is_clean_control": False,
        "fault_precision": round(precision, 4),
        "fault_recall": round(recall, 4),
        "fault_f1": round(f1, 4),
        "citation_grounding_acc": round(citation_acc, 4),
        "valuation_mape": round(mape, 4),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="DeepTruth deterministic VDR submission scorer")
    parser.add_argument("--ground-truth", type=Path, required=True)
    parser.add_argument("--submission", type=Path, required=True)
    args = parser.parse_args()

    gt = GroundTruthVDR.model_validate_json(args.ground_truth.read_text())
    sub = AgentAuditSubmission.model_validate_json(args.submission.read_text())
    metrics = evaluate_submission(gt, sub)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
