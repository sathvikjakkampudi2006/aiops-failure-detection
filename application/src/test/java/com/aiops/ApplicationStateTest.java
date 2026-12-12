package com.aiops;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class ApplicationStateTest {

    @Test
    void applicationStartsInNormalMode() {

        ApplicationState state =
                new ApplicationState();

        assertEquals(
                ApplicationState.Mode.NORMAL,
                state.getMode()
        );
    }

    @Test
    void errorModeCanBeEnabled() {

        ApplicationState state =
                new ApplicationState();

        state.setMode(ApplicationState.Mode.ERROR);

        assertEquals(
                ApplicationState.Mode.ERROR,
                state.getMode()
        );
    }

    @Test
    void latencyModeCanBeEnabled() {

        ApplicationState state =
                new ApplicationState();

        state.setMode(ApplicationState.Mode.LATENCY);

        assertEquals(
                ApplicationState.Mode.LATENCY,
                state.getMode()
        );
    }

    @Test
    void cpuModeCanBeEnabled() {

        ApplicationState state =
                new ApplicationState();

        state.setMode(ApplicationState.Mode.HIGH_CPU);

        assertEquals(
                ApplicationState.Mode.HIGH_CPU,
                state.getMode()
        );
    }

    @Test
    void resetRestoresNormalMode() {

        ApplicationState state =
                new ApplicationState();

        state.setMode(ApplicationState.Mode.ERROR);

        state.reset();

        assertEquals(
                ApplicationState.Mode.NORMAL,
                state.getMode()
        );
    }

    @Test
    void successfulRequestIsRecorded() {

        ApplicationState state =
                new ApplicationState();

        state.recordRequest(true);

        assertEquals(1, state.getTotalRequests());

        assertEquals(0, state.getFailedRequests());
    }

    @Test
    void failedRequestIsRecorded() {

        ApplicationState state =
                new ApplicationState();

        state.recordRequest(false);

        assertEquals(1, state.getTotalRequests());

        assertEquals(1, state.getFailedRequests());
    }

    @Test
    void errorRateIsCalculatedCorrectly() {

        ApplicationState state =
                new ApplicationState();

        state.recordRequest(true);
        state.recordRequest(false);

        assertEquals(
                50.0,
                state.getErrorRate(),
                0.001
        );
    }

    @Test
    void initialErrorRateIsZero() {

        ApplicationState state =
                new ApplicationState();

        assertEquals(
                0.0,
                state.getErrorRate(),
                0.001
        );
    }
}
