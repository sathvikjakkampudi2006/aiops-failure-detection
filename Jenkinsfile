pipeline {
    agent {
        label 'aiops-local'
    }

    options {
        timestamps()
        disableConcurrentBuilds()
        skipDefaultCheckout(true)
        buildDiscarder(logRotator(numToKeepStr: '10'))
        timeout(time: 30, unit: 'MINUTES')
    }

    environment {
        DOCKERHUB_REPOSITORY = 'sathvikjakkampudi/aiops-failure-detection'
        DOCKERHUB_CREDENTIALS = 'aiops-dockerhub-credentials'
        APP_NAMESPACE = 'aiops'
        MINIKUBE_PROFILE = 'minikube'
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
                }

                sh '''
                    echo "Commit: $GIT_COMMIT"
                    echo "Short commit: $SHORT_COMMIT"
                    echo "Application version: $APP_VERSION"
                    echo "Docker image: $DOCKER_IMAGE"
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
                    ansible-playbook --version
                    minikube -p "$MINIKUBE_PROFILE" status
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

        stage('Automated Tests') {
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

        stage('Build Docker Image') {
            steps {
                sh '''
                    docker build \
                        --label "org.opencontainers.image.version=$APP_VERSION" \
                        --label "org.opencontainers.image.revision=$GIT_COMMIT" \
                        -t "$DOCKER_IMAGE" \
                        application/

                    docker image inspect "$DOCKER_IMAGE"
                '''
            }
        }

        stage('Push to Docker Hub') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: env.DOCKERHUB_CREDENTIALS,
                        usernameVariable: 'DOCKER_USERNAME',
                        passwordVariable: 'DOCKER_TOKEN'
                    )
                ]) {
                    sh '''
                        set +x

                        export DOCKER_CONFIG="$(mktemp -d)"

                        trap 'rm -rf "$DOCKER_CONFIG"' EXIT

                        printf '%s' "$DOCKER_TOKEN" | docker login \
                            --username "$DOCKER_USERNAME" \
                            --password-stdin

                        docker push "$DOCKER_IMAGE"

                        docker logout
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
                            -e "application_version=$APP_VERSION"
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

                    minikube kubectl -- get pods \
                        -n "$APP_NAMESPACE" \
                        -o wide

                    minikube kubectl -- get deployment \
                        aiops-application \
                        -n "$APP_NAMESPACE"

                    DEPLOYED_IMAGE=$(minikube kubectl -- get deployment \
                        aiops-application \
                        -n "$APP_NAMESPACE" \
                        -o jsonpath='{.spec.template.spec.containers[0].image}')

                    echo "Expected image: $DOCKER_IMAGE"
                    echo "Deployed image: $DEPLOYED_IMAGE"

                    test "$DEPLOYED_IMAGE" = "$DOCKER_IMAGE"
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

                    echo "All application smoke tests passed."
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
            Docker Image: ${env.DOCKER_IMAGE}
            Deployment: Kubernetes
            Monitoring: ELK Stack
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
