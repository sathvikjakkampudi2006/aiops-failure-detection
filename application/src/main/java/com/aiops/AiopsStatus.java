package com.aiops;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.time.Instant;
import java.util.Map;
import java.util.LinkedHashMap;
import java.util.ArrayList;

public final class AiopsStatus {

    private static final ObjectMapper JSON = new ObjectMapper();

    private static final HttpClient HTTP = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(2)).build();

    private static final String BASE =
            System.getenv().getOrDefault("ELASTICSEARCH_URL", "");

    private static JsonNode query(String path, String body)
            throws Exception {

        if (BASE.isBlank()) {
            throw new IllegalStateException("Elasticsearch not configured");
        }

        var request = HttpRequest.newBuilder(
                URI.create(BASE.replaceAll("/+$", "") + path))
                .timeout(Duration.ofSeconds(2))
                .header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(body))
                .build();

        var response = HTTP.send(
                request, HttpResponse.BodyHandlers.ofString());

        if (response.statusCode() != 200) {
            throw new IllegalStateException("Search unavailable");
        }

        return JSON.readTree(response.body());
    }

    public static Map<String, Object> read() throws Exception {

        JsonNode result = query("/aiops-incidents/_search", """
            {
              "size": 10,
              "sort": [{"@timestamp": "desc"}],
              "aggs": {
                "anomalies": {
                  "filter": {"term": {"event_type": "anomaly_detected"}},
                  "aggs": {
                    "latest": {
                      "top_hits": {
                        "size": 1,
                        "sort": [{"@timestamp": "desc"}]
                      }
                    }
                  }
                },
                "requested": {
                  "filter": {
                    "bool": {
                      "filter": [
                        {"term": {"event_type": "recovery_result"}},
                        {"term": {"recovery_action": "REQUESTED"}}
                      ]
                    }
                  }
                },
                "successful": {
                  "filter": {
                    "bool": {
                      "filter": [
                        {"term": {"event_type": "recovery_result"}},
                        {"term": {"recovery_action": "SUCCESS"}}
                      ]
                    }
                  }
                },
                "completed": {
                  "filter": {
                    "bool": {
                      "filter": [
                        {"term": {"event_type": "recovery_result"}},
                        {"terms": {"recovery_action": ["SUCCESS", "FAILED", "TIMEOUT"]}}
                      ]
                    }
                  }
                }
              }
            }
            """);

        var aggs = result.path("aggregations");

        var rows = new ArrayList<JsonNode>();

        for (JsonNode hit : result.path("hits").path("hits")) {
            rows.add(hit.path("_source"));
        }

        var latest = aggs.path("anomalies")
                .path("latest").path("hits")
                .path("hits").path(0).path("_source");

        var output = new LinkedHashMap<String, Object>();

        output.put("anomalies",
                aggs.path("anomalies").path("doc_count").asLong());

        output.put("requested",
                aggs.path("requested").path("doc_count").asLong());

        output.put("successful",
                aggs.path("successful").path("doc_count").asLong());

        output.put("completed",
                aggs.path("completed").path("doc_count").asLong());

        output.put("incidents", rows);

        output.put("latest_anomaly",
                latest.isMissingNode() ? "" :
                latest.path("anomaly_type").asText() + " - " +
                latest.path("pod_name").asText());

        output.put("engine_status", "Unknown");
        output.put("recovery_status", "Unknown");

        try {

            var heartbeat = query(
                    "/aiops-engine-status/_search",
                    "{\"size\":1,\"sort\":[{\"@timestamp\":\"desc\"}]}")
                    .path("hits").path("hits")
                    .path(0).path("_source");

            long age = Duration.between(
                    Instant.parse(heartbeat.path("@timestamp").asText()),
                    Instant.now()).toSeconds();

            if (age >= -5 && age <= 180) {

                output.put("engine_status", "Active");

                output.put("recovery_status",
                        heartbeat.path("recovery_enabled").asBoolean()
                                ? "Enabled" : "Disabled");

            } else {
                output.put("engine_status", "Heartbeat stale");
            }

        } catch (Exception ignored) {
        }

        return output;
    }
}
