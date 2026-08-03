from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score

from figurecheck.ml.synthetic_overfitting_data import make_training_table


def _bucket_points(n_points: int) -> str:
    if n_points < 18:
        return "small"
    if n_points < 60:
        return "medium"
    return "large"


def _metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    return {
        "count": int(len(y_true)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(y_true, y_pred, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_true, y_pred, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=[0, 1, 2]).tolist(),
        "underfit_false_negatives": int(np.sum((y_true == 1) & (y_pred != 1))),
        "overfit_false_negatives": int(np.sum((y_true == 2) & (y_pred != 2))),
        "good_false_alarms": int(np.sum((y_true == 0) & (y_pred != 0))),
    }


def _group_report(y_true: np.ndarray, y_pred: np.ndarray, metadata: list[dict], key: str) -> dict:
    report: dict[str, dict] = {}
    values = sorted({str(item[key]) for item in metadata})
    for value in values:
        mask = np.array([str(item[key]) == value for item in metadata])
        report[value] = _metrics(y_true[mask], y_pred[mask])
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate saved FigureCheck overfitting detector.")
    parser.add_argument("--samples", type=int, default=10_000)
    parser.add_argument("--random-state", type=int, default=2026)
    parser.add_argument("--model-path", type=Path, default=Path("src/figurecheck/ml/models/overfitting_detector.joblib"))
    parser.add_argument(
        "--metadata-path",
        type=Path,
        default=Path("src/figurecheck/ml/models/overfitting_detector_metadata.json"),
    )
    parser.add_argument("--output-json", type=Path, default=Path("overfitting_detector_report.json"))
    parser.add_argument("--output-csv", type=Path, default=Path("overfitting_detector_report.csv"))
    args = parser.parse_args()

    import joblib

    model = joblib.load(args.model_path)
    saved_metadata = {}
    if args.metadata_path.exists():
        saved_metadata = json.loads(args.metadata_path.read_text(encoding="utf-8"))

    x_test, y_test, metadata = make_training_table(args.samples, args.random_state)
    y_pred = model.predict(x_test)

    for item in metadata:
        item["point_bucket"] = _bucket_points(int(item["n_points"]))

    report = {
        "class_names": saved_metadata.get("class_names", {"0": "good", "1": "underfit", "2": "overfit"}),
        "overall": _metrics(y_test, y_pred),
        "by_model": _group_report(y_test, y_pred, metadata, "model"),
        "by_point_bucket": _group_report(y_test, y_pred, metadata, "point_bucket"),
        "by_noise_level": _group_report(y_test, y_pred, metadata, "noise_level"),
    }
    args.output_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

    with args.output_csv.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["group", "name", "count", "accuracy", "precision_macro", "recall_macro", "f1_macro", "good_false_alarms", "underfit_false_negatives", "overfit_false_negatives"])
        writer.writerow(["overall", "all", *[
            report["overall"][key]
            for key in ["count", "accuracy", "precision_macro", "recall_macro", "f1_macro", "good_false_alarms", "underfit_false_negatives", "overfit_false_negatives"]
        ]])
        for group_name in ["by_model", "by_point_bucket", "by_noise_level"]:
            for name, metrics in report[group_name].items():
                writer.writerow([group_name, name, *[
                    metrics[key]
                    for key in ["count", "accuracy", "precision_macro", "recall_macro", "f1_macro", "good_false_alarms", "underfit_false_negatives", "overfit_false_negatives"]
                ]])

    print(json.dumps(report["overall"], indent=2))
    print(f"Saved JSON report: {args.output_json}")
    print(f"Saved CSV report: {args.output_csv}")


if __name__ == "__main__":
    main()
