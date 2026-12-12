package com.aiops;

import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.atomic.AtomicReference;

public class ApplicationState {

    public enum Mode {
        NORMAL,
        ERROR,
        LATENCY,
        HIGH_CPU
    }

    private final AtomicReference<Mode> mode =
            new AtomicReference<>(Mode.NORMAL);

    private final AtomicLong totalRequests =
            new AtomicLong(0);

    private final AtomicLong failedRequests =
            new AtomicLong(0);

    private final long startTime =
            System.currentTimeMillis();

    public Mode getMode() {
        return mode.get();
    }

    public void setMode(Mode newMode) {
        mode.set(newMode);
    }

    public void reset() {
        mode.set(Mode.NORMAL);
    }

    public void recordRequest(boolean success) {

        totalRequests.incrementAndGet();

        if (!success) {
            failedRequests.incrementAndGet();
        }
    }

    public long getTotalRequests() {
        return totalRequests.get();
    }

    public long getFailedRequests() {
        return failedRequests.get();
    }

    public double getErrorRate() {

        long total = totalRequests.get();

        if (total == 0) {
            return 0.0;
        }

        return 100.0 * failedRequests.get() / total;
    }

    public long getUptimeSeconds() {

        return (System.currentTimeMillis() - startTime)
                / 1000;
    }
}
