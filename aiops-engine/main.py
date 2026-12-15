import time
import requests
import pandas as pd

from config import (
    ELASTICSEARCH_URL,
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
from recovery_engine import RecoveryEngine


class AIOpsEngine:

    def __init__(self):

        self.collector = LogCollector()
        self.detector = AnomalyDetector()
        self.incident_logger = IncidentLogger()

        self.recovery_engine = (
            RecoveryEngine()
            if RECOVERY_ENABLED
            else None
        )

        self.last_processed = {}
        self.anomaly_counts = {}
        self.degradation_counts = {}
        self.last_failure_type = {}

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

        print(f"Monitoring window: {WINDOW_SECONDS}s")
        print(f"Polling interval: {POLL_INTERVAL_SECONDS}s")
        print(f"Automated recovery: {RECOVERY_ENABLED}")

        print(
            f"Monitoring started at: "
            f"{self.monitoring_start}"
        )

        print("=" * 70)

    def reset_counters(self, pod):

        self.anomaly_counts[pod] = 0
        self.degradation_counts[pod] = 0
        self.last_failure_type.pop(pod, None)

    def process_window(
        self,
        row,
        healthy_pods,
        latest_window
    ):

        pod = row["pod_name"]
        window = row["window_start"]
        anomaly_type = row["anomaly_type"]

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
            self.reset_counters(pod)

        actionable = (
            anomaly_type in (
                "HIGH_ERROR_RATE",
                "HIGH_LATENCY"
            )
            and bool(row["ml_anomaly"])
            and bool(row["rule_anomaly"])
        )

        if row["is_anomaly"]:

            consecutive = (
                self.anomaly_counts.get(pod, 0) + 1
            )

            self.incident_logger.log_anomaly(
                row,
                consecutive
            )

            self.anomaly_counts[pod] = consecutive

            if actionable:

                if (
                    self.last_failure_type.get(pod)
                    == anomaly_type
                ):

                    self.degradation_counts[pod] = (
                        self.degradation_counts.get(pod, 0)
                        + 1
                    )

                else:

                    self.degradation_counts[pod] = 1

                self.last_failure_type[pod] = anomaly_type

            else:

                self.degradation_counts[pod] = 0
                self.last_failure_type.pop(pod, None)

            degradation = self.degradation_counts.get(
                pod, 0
            )

            print(
                f"[ANOMALY] "
                f"pod={pod} | "
                f"type={anomaly_type} | "
                f"requests={row['request_count']} | "
                f"error_rate={row['error_rate']:.2%} | "
                f"latency={row['avg_response_time']:.2f}ms | "
                f"score={row['anomaly_score']:.4f} | "
                f"consecutive={consecutive} | "
                f"degradation={degradation}",
                flush=True
            )

        else:

            self.reset_counters(pod)

            print(
                f"[NORMAL] "
                f"pod={pod} | "
                f"requests={row['request_count']} | "
                f"error_rate={row['error_rate']:.2%} | "
                f"latency={row['avg_response_time']:.2f}ms | "
                f"score={row['anomaly_score']:.4f}",
                flush=True
            )

        self.last_processed[pod] = window

        if (
            actionable
            and self.degradation_counts.get(pod, 0)
            >= CONSECUTIVE_ANOMALIES
        ):

            print(
                f"[PERSISTENT DEGRADATION] "
                f"{pod} | {anomaly_type}",
                flush=True
            )

            if not RECOVERY_ENABLED:
                print("[RECOVERY DISABLED]")
                return

            if window != latest_window:
                print("[RECOVERY SKIPPED] Historical window")
                return

            age = (
                pd.Timestamp.now(tz="UTC") - window
            ).total_seconds()

            if age > (
                WINDOW_SECONDS
                + INGESTION_DELAY_SECONDS
                + 2 * POLL_INTERVAL_SECONDS
            ):
                print("[RECOVERY SKIPPED] Stale observation")
                return

            ready_pods = {
                item.metadata.name
                for item in
                self.recovery_engine.get_application_pods()
                if self.recovery_engine.is_ready(item)
            }

            healthy_alternatives = (
                healthy_pods & ready_pods
            ) - {pod}

            if not healthy_alternatives:

                print(
                    "[RECOVERY SKIPPED] "
                    "No recently verified healthy alternative"
                )

                return

            self.incident_logger.log_recovery(
                row,
                "REQUESTED",
                "Persistent service degradation confirmed"
            )

            status, message = self.recovery_engine.recover(
                pod,
                anomaly_type
            )

            print(
                f"[RECOVERY {status}] {message}",
                flush=True
            )

            self.incident_logger.log_recovery(
                row,
                status,
                message
            )

            if status == "SUCCESS":
                self.reset_counters(pod)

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

        latest_window = end_time - pd.Timedelta(
            seconds=WINDOW_SECONDS
        )

        latest_predictions = predictions[
            predictions["window_start"] == latest_window
        ]

        healthy_pods = set(
            latest_predictions.loc[
                ~latest_predictions["rule_anomaly"],
                "pod_name"
            ]
        )

        for _, row in predictions.iterrows():

            self.process_window(
                row,
                healthy_pods,
                latest_window
            )

    def publish_heartbeat(self):

        try:
            response = requests.put(
                f"{ELASTICSEARCH_URL}/aiops-engine-status/_doc/current",
                json={
                    "@timestamp": pd.Timestamp.now(tz="UTC").isoformat(),
                    "status": "ACTIVE",
                    "model": "Isolation Forest",
                    "recovery_enabled": RECOVERY_ENABLED,
                    "poll_interval_seconds": POLL_INTERVAL_SECONDS
                },
                timeout=5
            )
            response.raise_for_status()

        except requests.RequestException as error:
            print(f"[HEARTBEAT ERROR] {error}", flush=True)

    def run(self):

        self.initialize()

        while True:

            try:

                self.monitor()
                self.publish_heartbeat()

                time.sleep(POLL_INTERVAL_SECONDS)

            except KeyboardInterrupt:

                print("\nMonitoring stopped")
                break

            except Exception as error:

                print(
                    f"[MONITORING ERROR] {error}",
                    flush=True
                )

                time.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":

    engine = AIOpsEngine()
    engine.run()
    