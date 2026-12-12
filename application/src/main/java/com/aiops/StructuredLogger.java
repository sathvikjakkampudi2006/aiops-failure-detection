package com.aiops;

import com.fasterxml.jackson.databind.ObjectMapper;

import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;

public class StructuredLogger {

    private static final ObjectMapper mapper =
            new ObjectMapper();

    private static final String podName =
            System.getenv().getOrDefault(
                    "HOSTNAME", "local-instance"
            );

    public static void logRequest(
            String method,
            String path,
            int status,
            long responseTime,
            String mode) {

        Map<String, Object> log =
                new LinkedHashMap<>();

        log.put("timestamp", Instant.now().toString());

        log.put("service", "aiops-application");

        log.put("event_type", "http_request");

        log.put("pod_name", podName);

        log.put("method", method);

        log.put("path", path);

        log.put("status_code", status);

        log.put("response_time_ms", responseTime);

        log.put("mode", mode);

        log.put("level", status >= 500 ? "ERROR" : "INFO");

        write(log);
    }

    public static void logEvent(
            String eventType,
            String message,
            String level) {

        Map<String, Object> log =
                new LinkedHashMap<>();

        log.put("timestamp", Instant.now().toString());

        log.put("service", "aiops-application");

        log.put("pod_name", podName);

        log.put("event_type", eventType);

        log.put("message", message);

        log.put("level", level);

        write(log);
    }

    private static void write(Map<String, Object> log) {

        try {

            System.out.println(
                    mapper.writeValueAsString(log)
            );

        } catch (Exception e) {

            System.err.println(
                    "Failed to serialize application log"
            );
        }
    }
}
