import pandas as pd

from config import (
    FEATURE_COLUMNS,
    MODEL_PATH,
    MIN_TRAINING_WINDOWS
)

from log_collector import LogCollector
from feature_extractor import extract_features
from anomaly_detector import AnomalyDetector


def main():

    print("=" * 65)
    print("AIOps Isolation Forest Model Training")
    print("=" * 65)

    collector = LogCollector()

    logs = collector.fetch_training_logs()

    print(f"\nRaw training logs: {len(logs)}")

    features = extract_features(logs)

    print(f"Available feature windows: {len(features)}")

    if features.empty:
        raise RuntimeError("No usable feature windows")

    features = features.sort_values(
        "window_start"
    ).reset_index(drop=True)

    timestamps = features["window_start"].unique()

    split_index = int(len(timestamps) * 0.8)

    cutoff = timestamps[split_index]

    train_features = features[
        features["window_start"] < cutoff
    ].copy()

    validation_features = features[
        features["window_start"] >= cutoff
    ].copy()

    print(f"Training windows: {len(train_features)}")
    print(f"Validation windows: {len(validation_features)}")

    if len(train_features) < MIN_TRAINING_WINDOWS:
        raise RuntimeError("Insufficient training windows")

    detector = AnomalyDetector()

    detector.train(train_features)

    print("\nModel trained successfully")

    train_results = detector.predict(train_features)

    validation_results = detector.predict(
        validation_features
    )

    train_anomalies = int(
        train_results["is_anomaly"].sum()
    )

    validation_anomalies = int(
        validation_results["is_anomaly"].sum()
    )

    print("\nTraining Results")
    print("-" * 65)

    print(f"Total windows: {len(train_results)}")
    print(f"Anomalies: {train_anomalies}")

    print(
        f"Anomaly rate: "
        f"{100 * train_anomalies / len(train_results):.2f}%"
    )

    print("\nNormal Validation Results")
    print("-" * 65)

    print(f"Total windows: {len(validation_results)}")

    print(f"False positives: {validation_anomalies}")

    print(
        f"False positive rate: "
        f"{100 * validation_anomalies / len(validation_results):.2f}%"
    )

    print("\nValidation Predictions:")

    print(
        validation_results[
            [
                "pod_name",
                "window_start",
                "request_count",
                "error_rate",
                "avg_response_time",
                "anomaly_score",
                "anomaly_type"
            ]
        ].head(10).to_string(index=False)
    )

    detector.save()

    print(f"\nModel saved to: {MODEL_PATH}")

    output_path = MODEL_PATH.parent / "training_features.csv"

    features.to_csv(output_path, index=False)

    print(f"Feature dataset saved to: {output_path}")

    validation_results.to_csv(
        MODEL_PATH.parent / "validation_results.csv",
        index=False
    )

    print("\nTraining completed successfully")


if __name__ == "__main__":
    main()
    