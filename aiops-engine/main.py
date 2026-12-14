import time
import pandas as pd

from config import (
    WINDOW_SECONDS,
    POLL_INTERVAL_SECONDS,
    INGESTION_DELAY_SECONDS,
    MONITORING_LOOKBACK_SECONDS,
    CONSECUTIVE_ANOMALIES,
    RECOVERY_ENABLED
)

from log_collector import LogCollector
from feature_extractor import extract_features
from anomaly_detector import AnomalyDetector
from incident_logger import IncidentLogger


class AIOpsEngine:

    def __init__(self):

        self.collector = LogCollector()

        self.detector = AnomalyDetector()

        self.incident_logger = IncidentLogger()

        self.last_processed = {}

        self.anomaly_counts = {}

        self.monitoring_start = pd.Timestamp.now(
            tz="UTC"
        ).ceil(f"{WINDOW_SECONDS}s")

    def initialize(self):

        print("=" * 70)
        print("AIOps Intelligent Failure Detection Engine")
        print("=" * 70)

        health = self.collector.check_connection()

        print(
            f"Elasticsearch status: {health['status']}"
        )

        self.detector.load()

        print("Isolation Forest model loaded")

        self.incident_logger.initialize_index()

        print(
            f"Monitoring window: {WINDOW_SECONDS}s"
        )

        print(
            f"Polling interval: {POLL_INTERVAL_SECONDS}s"
        )

        print(
            f"Automated recovery: {RECOVERY_ENABLED}"
        )

        print(
            f"Monitoring started at: "
            f"{self.monitoring_start}"
        )

        print("=" * 70)

    def process_window(self, row):

        pod = row["pod_name"]

        window = row["window_start"]

        previous_window = self.last_processed.get(pod)

        if (
            previous_window is not None
            and window <= previous_window
        ):
            return

        if (
            previous_window is not None
            and window - previous_window
            != pd.Timedelta(seconds=WINDOW_SECONDS)
        ):
            self.anomaly_counts[pod] = 0

        if row["is_anomaly"]:

            consecutive = (
                self.anomaly_counts.get(pod, 0) + 1
            )

            print(
                f"[ANOMALY] "
                f"pod={pod} | "
                f"type={row['anomaly_type']} | "
                f"requests={row['request_count']} | "
                f"error_rate={row['error_rate']:.2%} | "
                f"latency={row['avg_response_time']:.2f}ms | "
                f"score={row['anomaly_score']:.4f} | "
                f"consecutive={consecutive}"
            )

            self.incident_logger.log_anomaly(
                row,
                consecutive
            )

            self.anomaly_counts[pod] = consecutive

            if consecutive >= CONSECUTIVE_ANOMALIES:

                print(
                    f"[PERSISTENT ANOMALY] "
                    f"{pod} | "
                    f"Recovery not implemented yet"
                )

        else:

            self.anomaly_counts[pod] = 0

            print(
                f"[NORMAL] "
                f"pod={pod} | "
                f"requests={row['request_count']} | "
                f"error_rate={row['error_rate']:.2%} | "
                f"latency={row['avg_response_time']:.2f}ms | "
                f"score={row['anomaly_score']:.4f}"
            )

        self.last_processed[pod] = window

    def monitor(self):

        now = pd.Timestamp.now(tz="UTC")

        end_time = (
            now - pd.Timedelta(
                seconds=INGESTION_DELAY_SECONDS
            )
        ).floor(f"{WINDOW_SECONDS}s")

        start_time = max(
            self.monitoring_start,
            end_time - pd.Timedelta(
                seconds=MONITORING_LOOKBACK_SECONDS
            )
        )

        if start_time >= end_time:
            return

        logs = self.collector.fetch_logs(
            start_time=start_time.isoformat(),
            end_time=end_time.isoformat(),
            normal_only=False
        )

        features = extract_features(logs)

        if features.empty:
            return

        predictions = self.detector.predict(features)

        predictions = predictions.sort_values(
            ["window_start", "pod_name"]
        )

        for _, row in predictions.iterrows():

            self.process_window(row)

    def run(self):

        self.initialize()

        while True:

            try:

                self.monitor()

            except KeyboardInterrupt:

                print("\nMonitoring stopped")

                break

            except Exception as error:

                print(f"[MONITORING ERROR] {error}")

            time.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":

    engine = AIOpsEngine()

    engine.run()
    