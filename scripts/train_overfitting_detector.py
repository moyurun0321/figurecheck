from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score

from figurecheck.ml.overfitting_features import FEATURE_NAMES, RISKY_OVERFIT_MODELS
from figurecheck.ml.synthetic_overfitting_data import FIT_CLASS_NAMES, make_training_table


def _metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(y_true, y_pred, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_true, y_pred, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=[0, 1, 2]).tolist(),
    }


def _choose_thresholds(y_true: np.ndarray, signal: np.ndarray) -> dict[str, float]:
    high_threshold = 0.74
    for threshold in np.linspace(0.55, 0.90, 36):
        pred = signal >= threshold
        precision = precision_score(y_true, pred, zero_division=0)
        recall = recall_score(y_true, pred, zero_division=0)
        if precision >= 0.82 and recall >= 0.25:
            high_threshold = float(threshold)
            break

    moderate_threshold = 0.46
    for threshold in np.linspace(0.25, high_threshold - 0.05, 30):
        pred = signal >= threshold
        recall = recall_score(y_true, pred, zero_division=0)
        if recall >= 0.75:
            moderate_threshold = float(threshold)
            break

    return {"moderate_risk": moderate_threshold, "high_risk": high_threshold}


def main() -> None:
    parser = argparse.ArgumentParser(description="Train FigureCheck overfitting detector.")
    parser.add_argument("--train-samples", type=int, default=50_000)
    parser.add_argument("--validation-samples", type=int, default=10_000)
    parser.add_argument("--test-samples", type=int, default=10_000)
    parser.add_argument("--trees", type=int, default=280)
    parser.add_argument("--random-state", type=int, default=42)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("src/figurecheck/ml/models"),
    )
    args = parser.parse_args()

    import joblib

    x_train, y_train, train_meta = make_training_table(args.train_samples, args.random_state)
    x_validation, y_validation, validation_meta = make_training_table(
        args.validation_samples,
        args.random_state + 1,
    )
    x_test, y_test, test_meta = make_training_table(args.test_samples, args.random_state + 2)

    model = RandomForestClassifier(
        n_estimators=args.trees,
        random_state=args.random_state,
        class_weight="balanced",
        min_samples_leaf=3,
        n_jobs=-1,
    )
    model.fit(x_train, y_train)

    validation_signal = model.predict_proba(x_validation)[:, 2]
    thresholds = _choose_thresholds(y_validation == 2, validation_signal)
    validation_pred = model.predict(x_validation)
    test_pred = model.predict(x_test)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    model_path = args.output_dir / "overfitting_detector.joblib"
    metadata_path = args.output_dir / "overfitting_detector_metadata.json"
    # Prediction is one row per request; never fan out across all host CPUs.
    model.n_jobs = 1
    joblib.dump(model, model_path, compress=3)

    metadata = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "model_type": "RandomForestClassifier",
        "trees": args.trees,
        "seed": args.random_state,
        "labels": "Prediction error on an independent synthetic grid: clean-fit bias versus sensitivity to noise.",
        "validation": "Two repeated five-fold splits grouped by X, plus a separate endpoint check.",
        "risky_models": sorted(RISKY_OVERFIT_MODELS),
        "class_names": {str(key): value for key, value in FIT_CLASS_NAMES.items()},
        "feature_names": FEATURE_NAMES,
        "sample_counts": {
            "train": args.train_samples,
            "validation": args.validation_samples,
            "test": args.test_samples,
        },
        "thresholds": thresholds,
        "validation_metrics": _metrics(y_validation, validation_pred),
        "test_metrics": _metrics(y_test, test_pred),
        "class_counts": {
            "train": np.bincount(y_train, minlength=3).tolist(),
            "validation": np.bincount(y_validation, minlength=3).tolist(),
            "test": np.bincount(y_test, minlength=3).tolist(),
        },
        "metadata_preview": {
            "train_first": train_meta[:3],
            "validation_first": validation_meta[:3],
            "test_first": test_meta[:3],
        },
        "ml_signal_note": "Random forest signal; not presented as a calibrated probability.",
    }
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print(f"Saved model: {model_path}")
    print(f"Saved metadata: {metadata_path}")
    print(json.dumps(metadata["test_metrics"], indent=2))


if __name__ == "__main__":
    main()
