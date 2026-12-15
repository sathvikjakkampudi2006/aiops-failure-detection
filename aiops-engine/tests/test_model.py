import numpy as np
import pandas as pd
import pytest

import anomaly_detector

from anomaly_detector import AnomalyDetector
from feature_extractor import extract_features
from config import FEATURE_COLUMNS, MIN_TRAINING_WINDOWS


@pytest.fixture(scope="module")
def normal_features():
    rng = np.random.default_rng(42)

    return pd.DataFrame({
        "request_count": rng.integers(5, 20, 200),
        "error_rate": np.zeros(200),
        "avg_response_time": rng.uniform(30, 60, 200),
        "max_response_time": rng.uniform(65, 80, 200),
        "p95_response_time": rng.uniform(60, 65, 200),
        "std_response_time": rng.uniform(5, 15, 200)
    })


@pytest.fixture(scope="module")
def detector(normal_features):
    model = AnomalyDetector()
    model.train(normal_features)
    return model


def make_logs(count=10, errors=0, pod="test-pod"):
    return [
        {
            "timestamp": f"2026-12-15T10:00:{i:02d}Z",
            "pod_name": pod,
            "status_code": 500 if i < errors else 200,
            "response_time_ms": 50
        }
        for i in range(count)
    ]


def test_empty_logs():
    features = extract_features([])
    assert features.empty
    assert list(features.columns) == [
        "pod_name", "window_start"
    ] + FEATURE_COLUMNS


def test_feature_extraction():
    features = extract_features(make_logs())
    assert len(features) == 1

    row = features.iloc[0]

    assert row["request_count"] == 10
    assert row["error_rate"] == 0
    assert row["avg_response_time"] == 50
    assert row["max_response_time"] == 50
    assert row["p95_response_time"] == 50
    assert row["std_response_time"] == 0


def test_error_rate_calculation():
    features = extract_features(make_logs(errors=4))
    assert features.iloc[0]["error_rate"] == pytest.approx(0.4)


def test_insufficient_requests():
    features = extract_features(make_logs(count=2))
    assert features.empty


def test_pod_isolation():
    logs = make_logs(pod="pod-a") + make_logs(pod="pod-b")
    features = extract_features(logs)

    assert len(features) == 2
    assert set(features["pod_name"]) == {"pod-a", "pod-b"}


def test_insufficient_training_data(normal_features):
    model = AnomalyDetector()

    with pytest.raises(ValueError):
        model.train(
            normal_features.head(MIN_TRAINING_WINDOWS - 1)
        )


def test_model_training(detector):
    assert hasattr(detector.model, "estimators_")
    assert len(detector.model.estimators_) == 200


def test_normal_predictions(detector, normal_features):
    results = detector.predict(normal_features)

    normal_ratio = (
        results["anomaly_type"] == "NORMAL"
    ).mean()

    assert normal_ratio >= 0.90


def test_high_error_rate(detector):
    features = pd.DataFrame([{
        "request_count": 15,
        "error_rate": 0.8,
        "avg_response_time": 45,
        "max_response_time": 75,
        "p95_response_time": 65,
        "std_response_time": 10
    }])

    result = detector.predict(features).iloc[0]

    assert result["is_anomaly"]
    assert result["rule_anomaly"]
    assert result["anomaly_type"] == "HIGH_ERROR_RATE"


def test_high_latency(detector):
    features = pd.DataFrame([{
        "request_count": 15,
        "error_rate": 0,
        "avg_response_time": 2000,
        "max_response_time": 3000,
        "p95_response_time": 2800,
        "std_response_time": 500
    }])

    result = detector.predict(features).iloc[0]

    assert result["is_anomaly"]
    assert result["rule_anomaly"]
    assert result["anomaly_type"] == "HIGH_LATENCY"


def test_unusual_behaviour_classification():
    row = {
        "is_anomaly": True,
        "error_rate": 0,
        "avg_response_time": 50
    }

    assert AnomalyDetector.classify_anomaly(
        row
    ) == "UNUSUAL_BEHAVIOUR"


def test_empty_prediction(detector, normal_features):
    result = detector.predict(normal_features.iloc[:0])
    assert result.empty


def test_model_save_and_load(
    detector, normal_features, tmp_path, monkeypatch
):
    model_path = tmp_path / "test_model.joblib"

    monkeypatch.setattr(
        anomaly_detector,
        "MODEL_PATH",
        model_path
    )

    detector.save()

    assert model_path.exists()

    restored = AnomalyDetector()
    restored.load()

    original = detector.predict(normal_features)
    loaded = restored.predict(normal_features)

    np.testing.assert_array_equal(
        original["ml_prediction"],
        loaded["ml_prediction"]
    )

    np.testing.assert_allclose(
        original["anomaly_score"],
        loaded["anomaly_score"]
    )
