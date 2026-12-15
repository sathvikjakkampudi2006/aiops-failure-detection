import hashlib
import requests

from datetime import datetime, timezone

from config import ELASTICSEARCH_URL, INCIDENT_INDEX


class IncidentLogger:

    def __init__(self):
        self.session = requests.Session()

    def initialize_index(self):

        url = f"{ELASTICSEARCH_URL}/{INCIDENT_INDEX}"

        response = self.session.head(url, timeout=15)

        if response.status_code == 200:
            return

        if response.status_code != 404:
            response.raise_for_status()

        mapping = {
            "mappings": {
                "properties": {
                    "@timestamp": {"type": "date"},
                    "window_start": {"type": "date"},
                    "pod_name": {"type": "keyword"},
                    "event_type": {"type": "keyword"},
                    "anomaly_type": {"type": "keyword"},
                    "severity": {"type": "keyword"},
                    "anomaly_score": {"type": "float"},
                    "ml_anomaly": {"type": "boolean"},
                    "rule_anomaly": {"type": "boolean"},
                    "request_count": {"type": "integer"},
                    "error_rate": {"type": "float"},
                    "avg_response_time": {"type": "float"},
                    "max_response_time": {"type": "float"},
                    "p95_response_time": {"type": "float"},
                    "consecutive_anomalies": {"type": "integer"},
                    "recovery_action": {"type": "keyword"},
                    "message": {"type": "text"}
                }
            }
        }

        response = self.session.put(
            url,
            json=mapping,
            timeout=15
        )

        response.raise_for_status()

        print("Incident index initialized")

    def log_anomaly(self, row, consecutive_anomalies):

        anomaly_type = row["anomaly_type"]

        severity = (
            "CRITICAL"
            if anomaly_type == "HIGH_ERROR_RATE"
            else "WARNING"
        )

        if anomaly_type == "HIGH_LATENCY":
            severity = "HIGH"

        document = {
            "@timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "window_start": row["window_start"].isoformat(),
            "pod_name": row["pod_name"],
            "event_type": "anomaly_detected",
            "anomaly_type": anomaly_type,
            "severity": severity,
            "anomaly_score": float(row["anomaly_score"]),
            "ml_anomaly": bool(row["ml_anomaly"]),
            "rule_anomaly": bool(row["rule_anomaly"]),
            "request_count": int(row["request_count"]),
            "error_rate": float(row["error_rate"]),
            "avg_response_time": float(row["avg_response_time"]),
            "max_response_time": float(row["max_response_time"]),
            "p95_response_time": float(row["p95_response_time"]),
            "consecutive_anomalies": int(consecutive_anomalies),
            "recovery_action": "NONE",
            "message": (
                f"{anomaly_type} detected on "
                f"{row['pod_name']}"
            )
        }

        key = (
            f"{row['pod_name']}:"
            f"{row['window_start'].isoformat()}"
        )

        document_id = hashlib.sha256(
            key.encode()
        ).hexdigest()

        response = self.session.put(
            f"{ELASTICSEARCH_URL}/{INCIDENT_INDEX}"
            f"/_create/{document_id}",
            json=document,
            timeout=15
        )

        if response.status_code == 409:
            return

        response.raise_for_status()

        print(
            f"Incident recorded: "
            f"{anomaly_type} | {row['pod_name']}",
            flush=True
        )

    def log_recovery(self, row, status, message):

        document = {
            "@timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "window_start": row["window_start"].isoformat(),
            "pod_name": row["pod_name"],
            "event_type": "recovery_result",
            "anomaly_type": row["anomaly_type"],

            "severity": (
                "INFO"
                if status in ("REQUESTED", "SUCCESS")
                else "WARNING"
            ),

            "anomaly_score": float(row["anomaly_score"]),
            "ml_anomaly": bool(row["ml_anomaly"]),
            "rule_anomaly": bool(row["rule_anomaly"]),
            "request_count": int(row["request_count"]),
            "error_rate": float(row["error_rate"]),
            "avg_response_time": float(row["avg_response_time"]),
            "max_response_time": float(row["max_response_time"]),
            "p95_response_time": float(row["p95_response_time"]),
            "recovery_action": status,
            "message": message
        }

        key = (
            f"recovery:{row['pod_name']}:"
            f"{row['window_start'].isoformat()}:"
            f"{status}"
        )

        document_id = hashlib.sha256(
            key.encode()
        ).hexdigest()

        response = self.session.put(
            f"{ELASTICSEARCH_URL}/{INCIDENT_INDEX}"
            f"/_create/{document_id}",
            json=document,
            timeout=15
        )

        if response.status_code == 409:
            return

        response.raise_for_status()

        print(
            f"[RECOVERY RECORDED] "
            f"{status} | {message}",
            flush=True
        )
        