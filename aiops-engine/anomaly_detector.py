import joblib
import pandas as pd

from sklearn.ensemble import IsolationForest

from config import (
    FEATURE_COLUMNS,
    CONTAMINATION,
    N_ESTIMATORS,
    RANDOM_STATE,
    MODEL_PATH,
    MIN_TRAINING_WINDOWS
)


class AnomalyDetector:

    def __init__(self):

        self.model = IsolationForest(
            n_estimators=N_ESTIMATORS,
            contamination=CONTAMINATION,
            random_state=RANDOM_STATE,
            n_jobs=2
        )

    def train(self, features):

        if len(features) < MIN_TRAINING_WINDOWS:
            raise ValueError(
                f"Insufficient training windows: {len(features)}"
            )

        self.model.fit(features[FEATURE_COLUMNS])

    def save(self):

        MODEL_PATH.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        joblib.dump(self.model, MODEL_PATH)

    def load(self):

        self.model = joblib.load(MODEL_PATH)

    def predict(self, features):

        result = features.copy()

        if result.empty:
            return result

        X = result[FEATURE_COLUMNS]

        result["ml_prediction"] = self.model.predict(X)

        result["anomaly_score"] = (
            self.model.decision_function(X)
        )

        result["ml_anomaly"] = (
            result["ml_prediction"] == -1
        )

        result["rule_anomaly"] = (
            (result["error_rate"] >= 0.20)
            |
            (result["avg_response_time"] >= 500)
        )

        result["is_anomaly"] = (
            result["ml_anomaly"]
            |
            result["rule_anomaly"]
        )

        result["anomaly_type"] = result.apply(
            self.classify_anomaly,
            axis=1
        )

        return result

    @staticmethod
    def classify_anomaly(row):

        if not row["is_anomaly"]:
            return "NORMAL"

        if row["error_rate"] >= 0.20:
            return "HIGH_ERROR_RATE"

        if row["avg_response_time"] >= 500:
            return "HIGH_LATENCY"

        return "UNUSUAL_BEHAVIOUR"
    