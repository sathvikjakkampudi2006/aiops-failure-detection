import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

ELASTICSEARCH_URL = os.getenv(
    "ELASTICSEARCH_URL",
    "http://127.0.0.1:9200"
).rstrip("/")

LOG_INDEX = os.getenv(
    "LOG_INDEX",
    "aiops-logs-*"
)

INCIDENT_INDEX = "aiops-incidents"

WINDOW_SECONDS = int(
    os.getenv("WINDOW_SECONDS", "15")
)

MIN_REQUESTS_PER_WINDOW = int(
    os.getenv("MIN_REQUESTS_PER_WINDOW", "5")
)

TRAINING_LOOKBACK_HOURS = int(
    os.getenv("TRAINING_LOOKBACK_HOURS", "48")
)

MIN_TRAINING_WINDOWS = 50

CONTAMINATION = 0.03

N_ESTIMATORS = 200

RANDOM_STATE = 42

MODEL_PATH = Path(
    os.getenv(
        "MODEL_PATH",
        str(BASE_DIR / "models" / "isolation_forest.joblib")
    )
)

FEATURE_COLUMNS = [
    "request_count",
    "error_rate",
    "avg_response_time",
    "max_response_time",
    "p95_response_time",
    "std_response_time"
]

KUBERNETES_NAMESPACE = "aiops"

APPLICATION_LABEL = "app=aiops-application"

CONSECUTIVE_ANOMALIES = 3

RECOVERY_COOLDOWN_SECONDS = 120

RECOVERY_ENABLED = (
    os.getenv("RECOVERY_ENABLED", "false").lower() == "true"
)
POLL_INTERVAL_SECONDS = 5

INGESTION_DELAY_SECONDS = 10

MONITORING_LOOKBACK_SECONDS = 120

ERROR_RATE_THRESHOLD = 0.20

LATENCY_THRESHOLD_MS = 500
