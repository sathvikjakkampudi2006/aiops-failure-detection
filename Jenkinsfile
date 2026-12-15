pipeline {
    agent { label 'aiops-local' }

    options {
        timestamps()
        disableConcurrentBuilds()
        skipDefaultCheckout(true)
        buildDiscarder(logRotator(numToKeepStr: '10'))
        timeout(time: 30, unit: 'MINUTES')
    }

    environment {
        DOCKERHUB_REPOSITORY = 'sathvikjakkampudi/aiops-failure-detection'
        VAULT_ADDR = 'http://127.0.0.1:8200'
        VAULT_CREDENTIALS = 'aiops-vault-token'
        APP_NAMESPACE = 'aiops'
        MINIKUBE_PROFILE = 'minikube'
        MODEL_ARTIFACT = '/home/sathvik/.aiops-artifacts/models/isolation_forest.joblib'
        PATH = "/usr/local/bin:/usr/bin:/bin:/snap/bin:${env.PATH}"
    }

    stages {

        stage('Checkout Source') {
            steps {
                checkout scm

                script {
                    env.GIT_COMMIT = sh(
                        script: 'git rev-parse HEAD',
                        returnStdout: true
                    ).trim()

                    env.SHORT_COMMIT = sh(
                        script: 'git rev-parse --short=7 HEAD',
                        returnStdout: true
                    ).trim()

                    env.APP_VERSION = "1.0.${env.BUILD_NUMBER}"
                    env.IMAGE_TAG = "${env.APP_VERSION}-${env.SHORT_COMMIT}"
                    env.DOCKER_IMAGE = "${env.DOCKERHUB_REPOSITORY}:${env.IMAGE_TAG}"
                    env.ENGINE_IMAGE = "${env.DOCKERHUB_REPOSITORY}:engine-${env.IMAGE_TAG}"
                }

                sh '''
                    echo "Commit: $GIT_COMMIT"
                    echo "Application version: $APP_VERSION"
                    echo "Application image: $DOCKER_IMAGE"
                    echo "AIOps engine image: $ENGINE_IMAGE"
                '''
            }
        }

        stage('Verify Environment') {
            steps {
                sh '''
                    whoami
                    java -version
                    mvn --version
                    docker version
                    docker compose version
                    ansible-playbook --version
                    minikube -p "$MINIKUBE_PROFILE" status

                    curl -fsS "$VAULT_ADDR/v1/sys/health"
                    echo

                    test -s "$MODEL_ARTIFACT"

                    echo "Infrastructure and model artifact verified"
                '''
            }
        }

        stage('Compile Application') {
            steps {
                dir('application') {
                    sh 'mvn -B clean compile'
                }
            }
        }

        stage('Java Automated Tests') {
            steps {
                dir('application') {
                    sh 'mvn -B test'
                }
            }

            post {
                always {
                    junit 'application/target/surefire-reports/*.xml'
                }
            }
        }

        stage('Package Application') {
            steps {
                dir('application') {
                    sh 'mvn -B package -DskipTests'
                }

                archiveArtifacts(
                    artifacts: 'application/target/aiops-application.jar',
                    fingerprint: true
                )
            }
        }

        stage('Prepare ML Model') {
            steps {
                sh '''
                    mkdir -p aiops-engine/models

                    cp "$MODEL_ARTIFACT" \
                        aiops-engine/models/isolation_forest.joblib

                    sha256sum aiops-engine/models/isolation_forest.joblib

                    echo "Trained model prepared successfully"
                '''
            }
        }

        stage('Build Docker Images') {
            steps {
                sh '''
                    docker build \
                        --label "org.opencontainers.image.version=$APP_VERSION" \
                        --label "org.opencontainers.image.revision=$GIT_COMMIT" \
                        -t "$DOCKER_IMAGE" \
                        application/

                    docker build \
                        --label "org.opencontainers.image.version=$APP_VERSION" \
                        --label "org.opencontainers.image.revision=$GIT_COMMIT" \
                        -t "$ENGINE_IMAGE" \
                        aiops-engine/

                    docker image inspect "$DOCKER_IMAGE" \
                        --format '{{.Id}}'

                    docker image inspect "$ENGINE_IMAGE" \
                        --format '{{.Id}}'
                '''
            }
        }

        stage('Python ML Automated Tests') {
            steps {
                sh '''
                    docker run --rm "$ENGINE_IMAGE" \
                        python -m pytest tests/ -v

                    docker run --rm "$ENGINE_IMAGE" \
                        python -c "from anomaly_detector import AnomalyDetector; d = AnomalyDetector(); d.load(); print('Production model loaded successfully')"
                '''
            }
        }

        stage('Push Images Using Vault') {
            steps {
                withCredentials([
                    string(
                        credentialsId: env.VAULT_CREDENTIALS,
                        variable: 'VAULT_TOKEN'
                    )
                ]) {
                    sh '''
                        set +x
                        set -eu

                        export DOCKER_CONFIG="$(mktemp -d)"

                        trap 'rm -rf "$DOCKER_CONFIG"' EXIT

                        /usr/bin/python3 vault/docker-login.py

                        docker push "$DOCKER_IMAGE"

                        docker push "$ENGINE_IMAGE"

                        docker logout

                        echo "Both Docker images published successfully"
                    '''
                }
            }
        }

        stage('Validate Ansible Playbook') {
            steps {
                dir('ansible') {
                    sh 'ansible-playbook playbook.yml --syntax-check'
                }
            }
        }

        stage('Deploy Using Ansible') {
            steps {
                dir('ansible') {
                    sh '''
                        ansible-playbook playbook.yml \
                            -e "application_image=$DOCKER_IMAGE" \
                            -e "application_version=$APP_VERSION" \
                            -e "aiops_engine_image=$ENGINE_IMAGE"
                    '''
                }
            }
        }

        stage('Verify Kubernetes Deployment') {
            steps {
                sh '''
                    minikube kubectl -- rollout status \
                        deployment/aiops-application \
                        -n "$APP_NAMESPACE" \
                        --timeout=180s

                    minikube kubectl -- rollout status \
                        deployment/aiops-engine \
                        -n "$APP_NAMESPACE" \
                        --timeout=180s

                    minikube kubectl -- get pods -n "$APP_NAMESPACE"

                    minikube kubectl -- get hpa -n "$APP_NAMESPACE"

                    minikube kubectl -- get pdb -n "$APP_NAMESPACE"

                    DEPLOYED_APP=$(minikube kubectl -- get deployment \
                        aiops-application \
                        -n "$APP_NAMESPACE" \
                        -o jsonpath='{.spec.template.spec.containers[0].image}')

                    DEPLOYED_ENGINE=$(minikube kubectl -- get deployment \
                        aiops-engine \
                        -n "$APP_NAMESPACE" \
                        -o jsonpath='{.spec.template.spec.containers[0].image}')

                    test "$DEPLOYED_APP" = "$DOCKER_IMAGE"

                    test "$DEPLOYED_ENGINE" = "$ENGINE_IMAGE"

                    echo "Both deployed images verified"
                '''
            }
        }

        stage('Application Smoke Tests') {
            steps {
                sh '''
                    APP_URL="http://$(minikube ip):30081"

                    curl -fsS "$APP_URL/api/health"
                    echo

                    curl -fsS "$APP_URL/api/version"
                    echo

                    curl -fsS "$APP_URL/api/process"
                    echo

                    curl -fsS "$APP_URL/api/version" | \
                        /usr/bin/python3 -c 'import json,sys,os; assert json.load(sys.stdin)["version"] == os.environ["APP_VERSION"]'

                    echo "Application smoke tests passed"
                '''
            }
        }

        stage('AIOps Engine Smoke Tests') {
            steps {
                sh '''
                    minikube kubectl -- exec \
                        -n "$APP_NAMESPACE" \
                        deployment/aiops-engine \
                        -- python -c "import os,joblib,requests; joblib.load(os.environ['MODEL_PATH']); r=requests.get(os.environ['ELASTICSEARCH_URL']+'/_cluster/health',timeout=10); r.raise_for_status(); assert r.json()['status'] in ['green','yellow']; assert os.environ['RECOVERY_ENABLED'].lower()=='true'; print('AIOps model, Elasticsearch and recovery configuration verified')"

                    minikube kubectl -- auth can-i \
                        create pods \
                        --subresource=eviction \
                        -n "$APP_NAMESPACE" \
                        --as=system:serviceaccount:aiops:aiops-engine

                    minikube kubectl -- logs \
                        deployment/aiops-engine \
                        -n "$APP_NAMESPACE" \
                        --tail=20

                    echo "AIOps smoke tests passed"
                '''
            }
        }
    }

    post {
        success {
            echo """
            ==========================================
            AIOps CI/CD Pipeline Successful
            ==========================================
            Build Number: ${env.BUILD_NUMBER}
            Application Version: ${env.APP_VERSION}
            Application Image: ${env.DOCKER_IMAGE}
            Engine Image: ${env.ENGINE_IMAGE}
            Deployment: Kubernetes
            Configuration Management: Ansible
            Secret Management: HashiCorp Vault
            Monitoring: ELK Stack
            Intelligence: Isolation Forest
            Automated Recovery: Enabled
            Horizontal Autoscaling: Configured
            ==========================================
            """
        }

        failure {
            echo """
            ==========================================
            AIOps CI/CD Pipeline Failed
            Build Number: ${env.BUILD_NUMBER}
            Check the failed stage and console output.
            ==========================================
            """
        }

        always {
            echo 'Pipeline execution completed.'
        }
    }
}
