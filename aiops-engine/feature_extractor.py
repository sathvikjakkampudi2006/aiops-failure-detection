import pandas as pd

from config import (
    WINDOW_SECONDS,
    MIN_REQUESTS_PER_WINDOW,
    FEATURE_COLUMNS
)


def extract_features(logs):

    output_columns = [
        "pod_name",
        "window_start"
    ] + FEATURE_COLUMNS

    if not logs:
        return pd.DataFrame(columns=output_columns)

    df = pd.DataFrame(logs)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        utc=True,
        format="mixed"
    )

    df["window_start"] = df["timestamp"].dt.floor(
        f"{WINDOW_SECONDS}s"
    )

    df["is_error"] = (
        df["status_code"] >= 500
    ).astype(int)

    features = (
        df.groupby(["pod_name", "window_start"])
        .agg(
            request_count=("status_code", "count"),
            error_rate=("is_error", "mean"),
            avg_response_time=("response_time_ms", "mean"),
            max_response_time=("response_time_ms", "max"),
            p95_response_time=(
                "response_time_ms",
                lambda x: x.quantile(0.95)
            ),
            std_response_time=(
                "response_time_ms",
                lambda x: x.std(ddof=0)
            )
        )
        .reset_index()
    )

    features = features[
        features["request_count"] >= MIN_REQUESTS_PER_WINDOW
    ]

    features = features.sort_values(
        ["window_start", "pod_name"]
    ).reset_index(drop=True)

    return features[output_columns]


if __name__ == "__main__":

    from log_collector import LogCollector

    collector = LogCollector()

    logs = collector.fetch_training_logs()

    features = extract_features(logs)

    print("Total raw logs:", len(logs))

    print("Total feature windows:", len(features))

    print("\nFeature samples:")

    print(features.head(10).to_string(index=False))

    if not features.empty:

        print("\nFeature statistics:")

        print(features[FEATURE_COLUMNS].describe())

        print("\nWindows per pod:")

        print(features.groupby("pod_name").size())
        