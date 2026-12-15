const latencyHistory = [];

let trafficRunning = false;
let trafficTimer = null;
let trafficGeneration = 0;
let statusLoading = false;
let requestInProgress = false;

function updateText(id, value) {
    document.getElementById(id).textContent = value;
}

function formatUptime(seconds) {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const remaining = seconds % 60;

    return `${hours}h ${minutes}m ${remaining}s`;
}

// Refresh application metrics
async function refreshStatus() {

    if (statusLoading) return;

    statusLoading = true;

    try {
        const [statusResponse, healthResponse] = await Promise.all([
            fetch("/api/status", {
                signal: AbortSignal.timeout(5000)
            }),
            fetch("/api/health", {
                signal: AbortSignal.timeout(5000)
            })
        ]);

        if (!statusResponse.ok || !healthResponse.ok) {
            throw new Error("Status endpoint unavailable");
        }

        const data = await statusResponse.json();
        const health = await healthResponse.json();

        updateText("health", health.status);
        updateText("mode", data.mode);
        updateText("total", data.total_requests);
        updateText("failed", data.failed_requests);

        updateText(
            "successful",
            data.total_requests - data.failed_requests
        );

        updateText(
            "errorRate",
            data.error_rate.toFixed(2) + "%"
        );

        updateText("version", data.version);
        updateText("pod", data.pod);
        updateText("uptime", formatUptime(data.uptime_seconds));

        updateText("connection", "● Connected");

        document.getElementById("connection").className =
            "badge online";

        document.getElementById("health").style.color =
            health.status === "UP" ? "#34d399" : "#f87171";

        document.getElementById("mode").style.color =
            data.mode === "NORMAL" ? "#34d399" : "#fbbf24";

        document.getElementById("errorRate").style.color =
            data.error_rate > 0 ? "#f87171" : "#34d399";

    } catch (error) {

        updateText("connection", "● Disconnected");
        updateText("health", "UNREACHABLE");

        document.getElementById("connection").className =
            "badge offline";

        document.getElementById("health").style.color =
            "#f87171";

    } finally {
        statusLoading = false;
    }
}

// Generate a processing request
async function sendRequest() {

    if (requestInProgress) return;

    requestInProgress = true;

    const start = performance.now();

    try {

        const response = await fetch("/api/process", {
            signal: AbortSignal.timeout(10000)
        });

        const data = await response.json();

        const duration = Math.round(performance.now() - start);

        updateText("latency", `${duration} ms`);

        latencyHistory.push({
            value: duration,
            success: response.ok
        });

        if (latencyHistory.length > 30) {
            latencyHistory.shift();
        }

        addEvent(
            "Application Request",
            response.status,
            `${duration} ms | ${data.message}`,
            response.ok ? "online" : "offline"
        );

        drawChart();

    } catch (error) {

        addEvent(
            "Connection Failure",
            "ERROR",
            error.message,
            "offline"
        );

    } finally {

        requestInProgress = false;
        await refreshStatus();

    }
}

// Inject or reset application failures
async function simulate(type) {

    try {

        const response = await fetch(
            `/api/simulate/${type}`,
            {
                method: "POST",
                signal: AbortSignal.timeout(5000)
            }
        );

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const data = await response.json();

        addEvent(
            type === "reset" ? "Manual Recovery" : "Failure Injection",
            data.mode,
            data.message,
            type === "reset" ? "online" : "pending"
        );

        await refreshStatus();

    } catch (error) {

        addEvent(
            "Simulation Failure",
            "ERROR",
            error.message,
            "offline"
        );

    }
}

// Continuous traffic generation
function startTraffic() {

    if (trafficRunning) return;

    trafficRunning = true;

    const generation = ++trafficGeneration;

    updateText("trafficStatus", "Traffic generator: Running");

    addEvent(
        "Traffic Generator",
        "STARTED",
        "Continuous requests enabled",
        "online"
    );

    async function loop() {

        if (!trafficRunning || generation !== trafficGeneration) {
            return;
        }

        await sendRequest();

        if (trafficRunning && generation === trafficGeneration) {

            const interval = Number(
                document.getElementById("interval").value
            );

            trafficTimer = setTimeout(loop, interval);
        }
    }

    loop();
}

function stopTraffic() {

    if (!trafficRunning) return;

    trafficRunning = false;
    trafficGeneration++;

    clearTimeout(trafficTimer);

    updateText("trafficStatus", "Traffic generator: Stopped");

    addEvent(
        "Traffic Generator",
        "STOPPED",
        "Continuous requests disabled",
        "pending"
    );
}

// Add an activity event
function addEvent(event, status, details, style) {

    const table = document.getElementById("events");
    const row = document.createElement("tr");

    const values = [
        new Date().toLocaleTimeString(),
        event,
        status,
        details
    ];

    values.forEach((value, index) => {

        const cell = document.createElement("td");

        cell.textContent = value;

        if (index === 2) {
            cell.className = style;
        }

        row.appendChild(cell);
    });

    table.prepend(row);

    while (table.children.length > 50) {
        table.lastElementChild.remove();
    }
}

function clearEvents() {
    document.getElementById("events").replaceChildren();
}

// Draw the response time graph
function drawChart() {

    const canvas = document.getElementById("latencyChart");

    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    const ratio = window.devicePixelRatio || 1;

    canvas.width = width * ratio;
    canvas.height = height * ratio;

    const ctx = canvas.getContext("2d");

    ctx.scale(ratio, ratio);
    ctx.clearRect(0, 0, width, height);

    const left = 65;
    const right = 20;
    const top = 20;
    const bottom = 35;

    const graphWidth = width - left - right;
    const graphHeight = height - top - bottom;

    const maxValue = Math.max(
        100,
        ...latencyHistory.map(item => item.value)
    );

    const maxY = Math.ceil(maxValue / 100) * 100;

    ctx.font = "11px Arial";
    ctx.lineWidth = 1;

    // Grid lines and Y-axis labels
    for (let i = 0; i <= 5; i++) {

        const y = top + (graphHeight * i / 5);
        const value = Math.round(maxY * (1 - i / 5));

        ctx.strokeStyle = "#25344b";

        ctx.beginPath();
        ctx.moveTo(left, y);
        ctx.lineTo(width - right, y);
        ctx.stroke();

        ctx.fillStyle = "#94a3b8";
        ctx.fillText(`${value} ms`, 5, y + 4);
    }

    if (latencyHistory.length === 0) {

        ctx.fillStyle = "#94a3b8";
        ctx.fillText(
            "Generate requests to display response times",
            left + 10,
            height / 2
        );

        return;
    }

    const getX = index =>
        left + index * graphWidth /
        Math.max(latencyHistory.length - 1, 1);

    const getY = value =>
        top + graphHeight * (1 - value / maxY);

    // Response time line
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 2;

    ctx.beginPath();

    latencyHistory.forEach((item, index) => {

        const x = getX(index);
        const y = getY(item.value);

        if (index === 0) {
            ctx.moveTo(x, y);
        } else {
            ctx.lineTo(x, y);
        }
    });

    ctx.stroke();

    // Successful and failed request markers
    latencyHistory.forEach((item, index) => {

        ctx.beginPath();

        ctx.arc(
            getX(index),
            getY(item.value),
            4,
            0,
            Math.PI * 2
        );

        ctx.fillStyle =
            item.success ? "#34d399" : "#f87171";

        ctx.fill();
    });

    ctx.fillStyle = "#94a3b8";

    ctx.fillText(
        "Recent requests →",
        left,
        height - 10
    );
}

// Initial dashboard setup
refreshStatus();
drawChart();

setInterval(refreshStatus, 3000);

window.addEventListener("resize", drawChart);

addEvent(
    "Dashboard",
    "READY",
    "Application monitoring initialized",
    "online"
);

let aiopsLoading = false;

async function refreshAiops() {

    if (aiopsLoading) return;

    aiopsLoading = true;

    try {

        const response = await fetch("/api/aiops", {
            cache: "no-store",
            signal: AbortSignal.timeout(7000)
        });

        if (!response.ok) {
            throw new Error("Incident service unavailable");
        }

        const data = await response.json();

        updateText("mlStatus", data.engine_status);
        updateText("recoveryStatus", data.recovery_status);
        updateText("anomalyCount", data.anomalies);
        updateText("recoveryCount", data.requested);
        updateText("recoverySuccess", data.successful);

        updateText(
            "recoveryRate",
            data.completed
                ? (100 * data.successful / data.completed).toFixed(1) + "%"
                : "N/A"
        );

        updateText(
            "latestAnomaly",
            data.latest_anomaly || "None recorded"
        );

        document.getElementById("mlStatus").className =
            data.engine_status === "Active" ? "online" : "pending";

        document.getElementById("recoveryStatus").className =
            data.recovery_status === "Enabled" ? "online" : "pending";

        updateText(
            "aiopsNote",
            "All retained incident records across pods. Updated " +
            new Date().toLocaleTimeString()
        );

        const rows = document.getElementById("incidentRows");

        rows.replaceChildren();

        for (const incident of data.incidents) {

            const row = rows.insertRow();

            const values = [
                incident["@timestamp"],
                incident.pod_name,
                incident.event_type,
                incident.anomaly_type,
                incident.severity,
                incident.recovery_action
            ];

            for (const value of values) {
                row.insertCell().textContent = value ?? "--";
            }
        }

    } catch (error) {

        updateText("mlStatus", "Unknown");
        updateText("recoveryStatus", "Unknown");

        document.getElementById("mlStatus").className = "pending";
        document.getElementById("recoveryStatus").className = "pending";

        for (const id of [
            "anomalyCount",
            "recoveryCount",
            "recoverySuccess",
            "recoveryRate",
            "latestAnomaly"
        ]) {
            updateText(id, "--");
        }

        document.getElementById("incidentRows").replaceChildren();

        updateText("aiopsNote", "Incident service unavailable.");

    } finally {

        aiopsLoading = false;
    }
}

refreshAiops();

setInterval(refreshAiops, 10000);
