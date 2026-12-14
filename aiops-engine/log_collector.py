import requests

from config import (
    ELASTICSEARCH_URL,
    LOG_INDEX,
    TRAINING_LOOKBACK_HOURS
)


class LogCollector:

    def __init__(self):
        self.session = requests.Session()

    def check_connection(self):

        response = self.session.get(
            f"{ELASTICSEARCH_URL}/_cluster/health",
            timeout=15
        )

        response.raise_for_status()

        return response.json()

    def fetch_logs(
        self,
        start_time,
        end_time="now",
        normal_only=False
    ):

        filters = [
            {
                "term": {
                    "deployment_environment.keyword": "kubernetes"
                }
            },
            {
                "term": {
                    "app.path.keyword": "/api/process"
                }
            },
            {
                "range": {
                    "@timestamp": {
                        "gte": start_time,
                        "lt": end_time
                    }
                }
            },
            {
                "exists": {
                    "field": "app.response_time_ms"
                }
            },
            {
                "exists": {
                    "field": "app.status_code"
                }
            },
            {
                "exists": {
                    "field": "app.pod_name"
                }
            }
        ]

        if normal_only:
            filters.extend([
                {
                    "term": {
                        "app.mode.keyword": "NORMAL"
                    }
                },
                {
                    "range": {
                        "app.status_code": {
                            "gte": 200,
                            "lt": 400
                        }
                    }
                }
            ])

        query = {
            "size": 1000,
            "sort": ["_doc"],
            "_source": [
                "@timestamp",
                "app.pod_name",
                "app.status_code",
                "app.response_time_ms"
            ],
            "query": {
                "bool": {
                    "filter": filters
                }
            }
        }

        logs = []
        scroll_id = None

        try:

            response = self.session.post(
                f"{ELASTICSEARCH_URL}/{LOG_INDEX}/_search",
                params={"scroll": "1m"},
                json=query,
                timeout=30
            )

            response.raise_for_status()

            result = response.json()

            while True:

                scroll_id = result.get(
                    "_scroll_id",
                    scroll_id
                )

                hits = result["hits"]["hits"]

                if not hits:
                    break

                for hit in hits:

                    source = hit["_source"]
                    app = source["app"]

                    logs.append({
                        "timestamp": source["@timestamp"],
                        "pod_name": app["pod_name"],
                        "status_code": int(app["status_code"]),
                        "response_time_ms": float(
                            app["response_time_ms"]
                        )
                    })

                response = self.session.post(
                    f"{ELASTICSEARCH_URL}/_search/scroll",
                    json={
                        "scroll": "1m",
                        "scroll_id": scroll_id
                    },
                    timeout=30
                )

                response.raise_for_status()

                result = response.json()

        finally:

            if scroll_id:

                self.session.delete(
                    f"{ELASTICSEARCH_URL}/_search/scroll",
                    json={"scroll_id": [scroll_id]},
                    timeout=15
                )

        return logs

    def fetch_training_logs(self):

        return self.fetch_logs(
            start_time=f"now-{TRAINING_LOOKBACK_HOURS}h",
            normal_only=True
        )


if __name__ == "__main__":

    collector = LogCollector()

    health = collector.check_connection()

    print("Elasticsearch status:", health["status"])

    logs = collector.fetch_training_logs()

    print("Training logs collected:", len(logs))

    for log in logs[:5]:
        print(log)
        