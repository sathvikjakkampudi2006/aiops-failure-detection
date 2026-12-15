# AIOps-Based Intelligent Failure Detection and Self-Healing System

## Overview

An intelligent DevOps platform integrating automated CI/CD,
centralized observability, machine learning-based anomaly detection,
Kubernetes self-healing and dynamic resource scaling.

The system continuously monitors application behaviour, detects
anomalies using Isolation Forest and automatically recovers
persistently degraded application instances.

## Course Information

- Course: CSE 816 - Software Production Engineering
- Project Type: Individual Project
- Author: Jakkampudi Sathvik
- Roll Number: IMT2023124

## Architecture

~~~mermaid
flowchart TD
    A[Developer] --> B[GitHub]
    B -->|Webhook| C[Jenkins CI/CD]
    V[HashiCorp Vault] -->|Restricted Credentials| C
    C --> D[Automated Testing]
    D --> E[Docker Images]
    E --> F[Docker Hub]
    C --> G[Ansible Roles]
    F --> G
    G --> H[Kubernetes Application Pods]
    G --> I[AIOps Engine]
    H --> J[Filebeat]
    J --> K[Logstash]
    K --> L[Elasticsearch]
    L --> M[Kibana Dashboards]
    L --> I
    I --> N[Isolation Forest]
    N --> O[Failure Classification]
    O --> P[Recovery Engine]
    P -->|Controlled Pod Eviction| H
    I -->|Incidents and Heartbeat| L
    L --> Q[Live AIOps Dashboard]
    R[Horizontal Pod Autoscaler] --> H
~~~

## Key Features

- Automated GitHub webhook-based CI/CD.
- Java and Python automated testing.
- Versioned Docker images and Docker Hub publishing.
- Ansible role-based infrastructure management.
- Kubernetes rolling updates.
- Centralized structured logging using ELK.
- Real-time Isolation Forest anomaly detection.
- Intelligent failure classification.
- Automated recovery of degraded application pods.
- Kubernetes horizontal autoscaling.
- HashiCorp Vault credential management.
- Namespace-scoped RBAC and Pod Disruption Budget.
- Live application and incident monitoring dashboards.
- Controlled error, latency and CPU failure simulation.

## Technology Stack

| Layer | Technology |
|---|---|
| Application | Java 17, Javalin |
| Frontend | HTML, CSS, JavaScript |
| Build | Maven |
| Testing | JUnit, Pytest |
| Machine Learning | Python, Scikit-learn |
| Source Control | Git, GitHub |
| CI/CD | Jenkins |
| Containerization | Docker, Docker Compose |
| Container Registry | Docker Hub |
| Configuration Management | Ansible |
| Orchestration | Kubernetes, Minikube |
| Log Collection | Filebeat |
| Log Processing | Logstash |
| Storage | Elasticsearch |
| Visualization | Kibana |
| Secret Management | HashiCorp Vault |

## Repository Structure

~~~text
aiops-failure-detection/
├── application/
│   ├── src/
│   ├── Dockerfile
│   └── pom.xml
├── aiops-engine/
│   ├── anomaly_detector.py
│   ├── feature_extractor.py
│   ├── log_collector.py
│   ├── incident_logger.py
│   ├── recovery_engine.py
│   ├── train_model.py
│   ├── main.py
│   ├── tests/
│   └── Dockerfile
├── ansible/
│   ├── inventory.ini
│   ├── playbook.yml
│   ├── group_vars/
│   └── roles/
│       ├── configuration/
│       ├── monitoring/
│       └── deployment/
├── kubernetes/
├── monitoring/
│   ├── elasticsearch/
│   ├── filebeat/
│   ├── logstash/
│   └── kibana/
├── scripts/
├── vault/
│   ├── setup.sh
│   ├── docker-login.py
│   └── jenkins-policy.hcl
├── docker-compose.yml
├── Jenkinsfile
└── README.md
~~~

## Machine Learning Methodology

The AIOps engine uses an unsupervised Isolation Forest model
trained on normal application behaviour.

Request logs are aggregated into 15-second windows for each
application pod.

### Input Features

1. Request count.
2. Error rate.
3. Average response time.
4. Maximum response time.
5. 95th percentile response time.
6. Standard deviation of response time.

### Model Configuration

| Parameter | Value |
|---|---|
| Algorithm | Isolation Forest |
| Number of estimators | 200 |
| Contamination | 0.03 |
| Random state | 42 |
| Monitoring window | 15 seconds |
| Minimum requests per window | 5 |
| Polling interval | 5 seconds |
| Training lookback | 48 hours |
| Training-validation split | Chronological 80:20 |

Negative Isolation Forest decision scores indicate model-detected
anomalies. The engine combines model predictions with operational
thresholds to classify application failures.

### Failure Categories

- HIGH_ERROR_RATE
- HIGH_LATENCY
- UNUSUAL_BEHAVIOUR

### Recovery Configuration

| Parameter | Value |
|---|---|
| Error-rate threshold | 20% |
| Latency threshold | 500 ms |
| Consecutive degradation windows | 3 |
| Recovery cooldown | 120 seconds |
| Minimum application replicas | 2 |
| Maximum application replicas | 5 |
| HPA CPU utilization target | 60% |

Automated recovery requires persistent actionable failures
confirmed by both machine learning and operational rules.

Unusual behaviour alone does not trigger pod eviction.

The recovery engine verifies healthy alternative replicas,
requests controlled eviction and waits for replacement readiness.

## CI/CD Pipeline

1. Checkout Source
2. Verify Environment
3. Compile Application
4. Java Automated Tests
5. Package Application
6. Prepare ML Model
7. Build Docker Images
8. Python ML Automated Tests
9. Push Images Using Vault
10. Validate Ansible Playbook
11. Deploy Using Ansible
12. Verify Kubernetes Deployment
13. Application Smoke Tests
14. AIOps Engine Smoke Tests
15. Declarative Post Actions

Application versions and Docker image tags are generated using
Jenkins build numbers and Git commit identifiers.

## Prerequisites

- Linux environment
- Git
- Java 17 and Maven
- Docker Engine and Docker Compose
- Jenkins with required pipeline and credential plugins
- Ansible
- Minikube and Kubernetes CLI
- Python 3.11 recommended for ML training
- OpenSSL
- Docker Hub account and write-capable access token
- Sufficient CPU, memory and disk space

The Jenkins agent must have access to Docker, Minikube,
Ansible and the trained ML model artifact.

## Infrastructure Setup

~~~bash
git clone https://github.com/sathvikjakkampudi2006/aiops-failure-detection.git
cd aiops-failure-detection

minikube start
minikube addons enable metrics-server

export MINIKUBE_GATEWAY="$(docker network inspect minikube \
    --format '{{(index .IPAM.Config 0).Gateway}}')"

docker compose up -d elasticsearch logstash kibana
~~~

Check Elasticsearch health:

~~~bash
curl -fsS http://localhost:9200/_cluster/health?pretty
~~~

Register the operational index template before creating the
incident and heartbeat indices:

~~~bash
curl -fsS -X PUT \
"http://localhost:9200/_index_template/aiops-operational-indices" \
-H "Content-Type: application/json" \
--data-binary @monitoring/elasticsearch/aiops-index-template.json
~~~

The template configures zero replicas for operational indices
in the single-node Elasticsearch environment.

Local Docker Compose bindings and Kubernetes monitoring
configuration must match the Minikube network.

## Vault Setup

Initialize a fresh Vault instance:

~~~bash
./vault/setup.sh init
~~~

Enter the Docker Hub username and access token when prompted.

The script creates a local Vault development instance,
stores credentials and generates a restricted Jenkins token.

Verify Vault and permissions:

~~~bash
./vault/setup.sh status
~~~

Expected permissions:

- Docker Hub secret: read
- Unrelated secret: deny

Create a Jenkins Secret Text credential with ID:

    aiops-vault-token

Use the restricted token stored in:

    vault/.jenkins-vault-token

Never use the Vault root token as the Jenkins credential.

Generate a replacement restricted token:

~~~bash
./vault/setup.sh renew
~~~

Update the Jenkins credential after issuing the replacement token.
The previous token remains valid until expiry or revocation.

The generated token has a 24-hour lifetime.

Vault development mode uses in-memory storage.
Reinitialization is required after loss of Vault state.

## Model Preparation

The trained model artifact is intentionally excluded from Git.

The current Jenkins configuration expects the model at:

    /home/sathvik/.aiops-artifacts/models/isolation_forest.joblib

Update MODEL_ARTIFACT in Jenkinsfile for other environments.

Before training, deploy the application and collect sufficient
normal request logs through Filebeat and Elasticsearch.

Train the model using a compatible Python environment:

~~~bash
cd aiops-engine

python3.11 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt

export ELASTICSEARCH_URL=http://127.0.0.1:9200

python train_model.py
~~~

Training requires at least 50 training windows after the
chronological training-validation split.

Copy the trained model to the Jenkins artifact directory:

~~~bash
mkdir -p ~/.aiops-artifacts/models

cp models/isolation_forest.joblib \
    ~/.aiops-artifacts/models/

deactivate
cd ..
~~~

A first-time installation requires an application-only bootstrap
and normal-log collection before enabling the ML engine.
Alternatively, use a trusted compatible trained model.

## Jenkins Configuration

Create a Pipeline job named:

    AIOps-CI-CD-Pipeline

Configure the job to use the repository Jenkinsfile.

Configure a Jenkins agent labelled:

    aiops-local

The agent must have access to the local Docker and Minikube
environment.

Configure GitHub push webhooks to trigger the pipeline.

The local implementation uses ngrok and a webhook proxy
to forward authenticated GitHub webhook events to Jenkins.

Store webhook signing secrets outside Git.

Update environment-specific Jenkinsfile settings, including
the Docker Hub repository and model artifact location.

## Deployment

Jenkins automatically executes the Ansible playbook using
the newly built application and AIOps engine images.

For manual deployment, provide valid image references for
application_image and aiops_engine_image, along with the
corresponding application_version as Ansible extra variables.

Validate the playbook:

~~~bash
cd ansible
ansible-playbook playbook.yml --syntax-check
cd ..
~~~

Verify Kubernetes resources:

~~~bash
minikube kubectl -- get pods -n aiops
minikube kubectl -- get deployments -n aiops
minikube kubectl -- get services -n aiops
minikube kubectl -- get hpa -n aiops
minikube kubectl -- get pdb -n aiops
~~~

## Application Access

~~~bash
APP_URL="http://$(minikube ip):30081"
xdg-open "$APP_URL"
~~~

| Service | Address |
|---|---|
| Application | Minikube IP, port 30081 |
| Jenkins | localhost:8080 |
| Elasticsearch | localhost:9200 |
| Kibana | localhost:5601 |
| Vault | localhost:8200 |

## Application API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Application health |
| GET | /api/version | Deployed version |
| GET | /api/status | Application statistics |
| GET | /api/process | Request processing |
| GET | /api/aiops | ML and recovery statistics |
| POST | /api/simulate/error | Inject HTTP 500 failures |
| POST | /api/simulate/latency | Inject high latency |
| POST | /api/simulate/load | Inject CPU load |
| POST | /api/simulate/reset | Restore normal mode |

Failure simulation is intended for controlled testing only.

## Monitoring Dashboards

The exported Kibana dashboards are available at:

    monitoring/kibana/aiops-dashboard.ndjson
    monitoring/kibana/aiops-incident-dashboard.ndjson

Import both files using Kibana Saved Objects management.

The application dashboard displays request counts, error rates,
response times and traffic trends.

The incident dashboard displays anomaly classifications,
affected pods, anomaly scores and recovery outcomes.

The application frontend additionally displays live ML heartbeat,
recovery status, anomaly counts and recent incidents.

## Automated Testing

Java tests:

~~~bash
cd application
mvn clean test
cd ..
~~~

Python tests using the configured Python environment:

~~~bash
cd aiops-engine
python -m pytest tests/ -v
cd ..
~~~

Application smoke tests:

~~~bash
APP_URL="http://$(minikube ip):30081"

curl -fsS "$APP_URL/api/health"
curl -fsS "$APP_URL/api/version"
curl -fsS "$APP_URL/api/process"
curl -fsS "$APP_URL/api/aiops"
~~~

## Traffic Generation

Generate continuous application traffic:

~~~bash
APP_URL="http://$(minikube ip):30081"

python scripts/generate_traffic.py "$APP_URL" 2 2
~~~

Generate concurrent load:

~~~bash
python scripts/load_test.py "$APP_URL" 16 180
~~~

Monitor the ML engine:

~~~bash
minikube kubectl -- logs -n aiops \
deployment/aiops-engine -f
~~~

Observe Kubernetes recovery and scaling:

~~~bash
minikube kubectl -- get pods -n aiops -w
~~~

## Experimental Results

Observed results from the local implementation:

| Experiment | Result |
|---|---|
| Java automated tests | 9/9 passed |
| Jenkins Build 6 | All pipeline stages successful |
| Verified application version | 1.0.6 |
| Normal response time | Approximately 20-80 ms |
| Recorded anomalous windows | 111 |
| Automated recovery requests | 2 |
| Successful automated recoveries | 2 |
| Observed recovery success rate | 100% (2/2 trials) |
| Latest replacement pod startup | Approximately 6 seconds |
| Post-recovery requests | 20/20 HTTP 200 |
| HPA scaling | 2 to 5 replicas and back to 2 |
| CPU load experiment | 7,959 successful requests, 0 failures |
| Elasticsearch health | Green |

Anomaly counts represent anomalous monitoring windows,
not necessarily distinct failures.

Replacement pod startup time excludes anomaly detection time.

## Innovation

Conventional CI/CD pipelines automate software delivery.

This project extends the deployed application lifecycle with
operational intelligence, unsupervised anomaly detection,
automated failure recovery and real-time incident visualization.

The system can detect logical application failures even when
the standard Kubernetes health endpoint continues reporting UP.

## Security

- Docker Hub credentials stored in Vault.
- Restricted Jenkins Vault policy.
- Docker authentication through password-stdin.
- Temporary Docker authentication configuration.
- Local token files excluded from Git.
- Namespace-scoped Kubernetes recovery permissions.
- Controlled recovery using the eviction API.
- Pod Disruption Budget protecting minimum availability.
- Non-root application and ML containers.

## Limitations

- Vault runs in development mode with in-memory storage.
- Vault tokens require periodic replacement.
- Elasticsearch is configured for a single-node environment.
- Monitoring services lack production-grade authentication and TLS.
- The ML model requires representative normal training data.
- Changes in normal traffic can produce false positives.
- Recovery success statistics are based on two completed trials.
- Application counters are instance-specific.
- Rolling updates do not guarantee zero failed requests.
- HPA and automated recovery were tested separately.
- Jenkins agent and model paths are environment-specific.
- Vault initialization and renewal paths require further testing.
- A completely fresh installation has not been verified.

## Conclusion

This project demonstrates an integrated Software Production
Engineering workflow covering source control, automated testing,
continuous delivery, containerization, configuration management,
Kubernetes orchestration, centralized observability, secret
management and intelligent automated failure recovery.
