import pandas as pd

from anomaly_detector import AnomalyDetector


samples = pd.DataFrame([
    {
        "scenario": "Normal operation",
        "request_count": 8,
        "error_rate": 0.0,
        "avg_response_time": 50,
        "max_response_time": 78,
        "p95_response_time": 75,
        "std_response_time": 16
    },
    {
        "scenario": "Repeated HTTP failures",
        "request_count": 8,
        "error_rate": 1.0,
        "avg_response_time": 2,
        "max_response_time": 5,
        "p95_response_time": 4,
        "std_response_time": 1
    },
    {
        "scenario": "Abnormal latency",
        "request_count": 6,
        "error_rate": 0.0,
        "avg_response_time": 2200,
        "max_response_time": 2900,
        "p95_response_time": 2800,
        "std_response_time": 450
    },
    {
        "scenario": "High traffic",
        "request_count": 100,
        "error_rate": 0.0,
        "avg_response_time": 55,
        "max_response_time": 80,
        "p95_response_time": 78,
        "std_response_time": 17
    }
])

detector = AnomalyDetector()

detector.load()

results = detector.predict(samples)

print(
    results[
        [
            "scenario",
            "ml_prediction",
            "anomaly_score",
            "ml_anomaly",
            "rule_anomaly",
            "is_anomaly",
            "anomaly_type"
        ]
    ].to_string(index=False)
)
