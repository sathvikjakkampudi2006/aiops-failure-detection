# ==========================================
# Stage 1: Build and test the application
# ==========================================

FROM maven:3.9.9-eclipse-temurin-17 AS builder

WORKDIR /build

# Copy Maven configuration
COPY pom.xml .

# Download dependencies
RUN mvn -B dependency:go-offline

# Copy application source code
COPY src ./src

# Compile, test and package the application
RUN mvn -B clean package


# ==========================================
# Stage 2: Production runtime
# ==========================================

FROM eclipse-temurin:17-jre-jammy

WORKDIR /app

# Install curl for container health checks
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# Create a non-root application user
RUN groupadd --system aiops \
    && useradd --system --gid aiops aiops

# Copy executable JAR from the build stage
COPY --from=builder --chown=aiops:aiops \
    /build/target/aiops-application.jar \
    /app/aiops-application.jar

# Application configuration
ENV PORT=8081
ENV APP_VERSION=1.0.0
ENV SIMULATION_ENABLED=false

# Limit JVM memory usage
ENV JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=70.0"

# Run as non-root user
USER aiops

EXPOSE 8081

# Container health check
HEALTHCHECK --interval=30s \
    --timeout=5s \
    --start-period=15s \
    --retries=3 \
    CMD curl -fsS http://localhost:8081/api/health || exit 1

# Start the application
ENTRYPOINT ["java", "-jar", "/app/aiops-application.jar"]
