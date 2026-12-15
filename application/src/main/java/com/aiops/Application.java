package com.aiops;

import io.javalin.Javalin;
import io.javalin.http.staticfiles.Location;

import java.util.Map;
import java.util.concurrent.ThreadLocalRandom;

public class Application {

    private static final String VERSION =
            System.getenv().getOrDefault(
                    "APP_VERSION", "1.0.0"
            );

    private static final String POD_NAME =
            System.getenv().getOrDefault(
                    "HOSTNAME", "local-instance"
            );

    private static final boolean SIMULATION_ENABLED =
            Boolean.parseBoolean(
                    System.getenv().getOrDefault(
                            "SIMULATION_ENABLED", "false"
                    )
            );

    public static Javalin createApp(ApplicationState state) {

        Javalin app = Javalin.create(config -> {

            config.staticFiles.add(
                    "/public",
                    Location.CLASSPATH
            );

        });

        // Record request start time
        app.before(ctx -> {

            ctx.attribute(
                    "startTime",
                    System.nanoTime()
            );

            if (ctx.path().startsWith("/api/simulate/")
                    && !SIMULATION_ENABLED) {

                throw new io.javalin.http.ForbiddenResponse(
                        "Failure simulation is disabled"
                );
            }
        });

        // Record structured request logs
        app.after(ctx -> {

            Long startTime =
                    ctx.attribute("startTime");

            if (startTime != null) {

                long duration =
                        (System.nanoTime() - startTime)
                                / 1_000_000;

                if (ctx.path().equals("/api/process")) {

                    state.recordRequest(
                            ctx.status().getCode() < 500
                    );
                }

                StructuredLogger.logRequest(
                        ctx.method().name(),
                        ctx.path(),
                        ctx.status().getCode(),
                        duration,
                        state.getMode().name()
                );
            }
        });

        // Health check
        app.get("/api/health", ctx -> {

            ctx.json(Map.of(
                    "status", "UP",
                    "pod", POD_NAME
            ));
        });

        // Application version
        app.get("/api/version", ctx -> {

            ctx.json(Map.of(
                    "version", VERSION
            ));
        });

        // Application status
        app.get("/api/status", ctx -> {

            ctx.json(Map.of(
                    "service", "AIOps Application",
                    "version", VERSION,
                    "pod", POD_NAME,
                    "mode", state.getMode().name(),
                    "total_requests", state.getTotalRequests(),
                    "failed_requests", state.getFailedRequests(),
                    "error_rate", state.getErrorRate(),
                    "uptime_seconds", state.getUptimeSeconds()
            ));
        });

        // Main application processing endpoint
        app.get("/api/aiops", ctx -> {
            ctx.header("Cache-Control", "no-store");

            try {
                ctx.json(AiopsStatus.read());
            } catch (Exception e) {
                ctx.status(503).json(
                    Map.of("status", "UNAVAILABLE")
                );
            }
        });

        app.get("/api/process", ctx -> {

            ApplicationState.Mode mode = state.getMode();

            switch (mode) {

                case ERROR:

                    ctx.status(500).json(Map.of(
                            "status", "ERROR",
                            "message", "Simulated internal failure",
                            "pod", POD_NAME
                    ));

                    return;

                case LATENCY:

                    Thread.sleep(
                            ThreadLocalRandom.current()
                                    .nextLong(1500, 3001)
                    );

                    break;

                case HIGH_CPU:

                    simulateCpuLoad(500);

                    break;

                case NORMAL:

                    Thread.sleep(
                            ThreadLocalRandom.current()
                                    .nextLong(20, 81)
                    );

                    break;
            }

            ctx.json(Map.of(
                    "status", "SUCCESS",
                    "message", "Request processed successfully",
                    "mode", mode.name(),
                    "pod", POD_NAME,
                    "version", VERSION
            ));
        });

        // Enable error simulation
        app.post("/api/simulate/error", ctx -> {

            state.setMode(ApplicationState.Mode.ERROR);

            StructuredLogger.logEvent(
                    "failure_injected",
                    "Persistent error mode enabled",
                    "WARN"
            );

            ctx.json(Map.of(
                    "mode", "ERROR",
                    "message", "Error simulation enabled"
            ));
        });

        // Enable latency simulation
        app.post("/api/simulate/latency", ctx -> {

            state.setMode(ApplicationState.Mode.LATENCY);

            StructuredLogger.logEvent(
                    "failure_injected",
                    "Abnormal latency mode enabled",
                    "WARN"
            );

            ctx.json(Map.of(
                    "mode", "LATENCY",
                    "message", "Latency simulation enabled"
            ));
        });

        // Enable high CPU simulation
        app.post("/api/simulate/load", ctx -> {

            state.setMode(ApplicationState.Mode.HIGH_CPU);

            StructuredLogger.logEvent(
                    "failure_injected",
                    "High CPU mode enabled",
                    "WARN"
            );

            ctx.json(Map.of(
                    "mode", "HIGH_CPU",
                    "message", "CPU load simulation enabled"
            ));
        });

        // Reset application state
        app.post("/api/simulate/reset", ctx -> {

            state.reset();

            StructuredLogger.logEvent(
                    "manual_recovery",
                    "Application restored to normal mode",
                    "INFO"
            );

            ctx.json(Map.of(
                    "mode", "NORMAL",
                    "message", "Application restored"
            ));
        });

        return app;
    }

    private static void simulateCpuLoad(long milliseconds) {

        long endTime = System.nanoTime()
                + milliseconds * 1_000_000L;

        double result = 0;

        while (System.nanoTime() < endTime) {

            result += Math.sqrt(
                    ThreadLocalRandom.current().nextDouble()
            );
        }

        if (result < 0) {
            System.out.println(result);
        }
    }

    public static void main(String[] args) {

        int port = Integer.parseInt(
                System.getenv().getOrDefault(
                        "PORT", "8081"
                )
        );

        ApplicationState state = new ApplicationState();

        createApp(state).start(port);

        StructuredLogger.logEvent(
                "application_started",
                "Application started on port " + port,
                "INFO"
        );
    }
}
