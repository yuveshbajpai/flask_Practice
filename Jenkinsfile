
pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    environment {
        ACR_NAME = 'flaskcicdregistry'
        ACR_LOGIN_SERVER = 'flaskcicdregistry.azurecr.io'
        IMAGE_NAME = 'flask-student-app'
        APP_VM = 'azureadmin@10.0.2.4'
        SSH_CREDENTIAL = 'flask-app-ssh'
        CONTAINER_NAME = 'flask-student-app'
        APP_PORT = '5000'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    env.IMAGE_TAG = sh(
                        script: 'git rev-parse --short=12 HEAD',
                        returnStdout: true
                    ).trim()
                    env.GIT_BRANCH_NAME = sh(
                        script: 'git branch --show-current',
                        returnStdout: true
                    ).trim()
                }
                echo "Building commit ${env.IMAGE_TAG}"
            }
        }

        
        stage('Install Dependencies and Test') {
            steps {
                sh '''
                    set -eu

                    # Start an isolated MongoDB container for CI tests
                    docker rm -f flask-test-mongodb 2>/dev/null || true

                    docker run -d \
                    --name flask-test-mongodb \
                    -p 127.0.0.1:27018:27017 \
                    mongo:7

                    # Always remove the test database container
                    trap 'docker rm -f flask-test-mongodb >/dev/null 2>&1 || true' EXIT

                    # Wait for MongoDB to become ready
                    for attempt in $(seq 1 30); do
                        if docker exec flask-test-mongodb \
                            mongosh --quiet --eval 'db.adminCommand("ping")' >/dev/null 2>&1; then
                            break
                        fi
                        sleep 2
                    done

                    docker exec flask-test-mongodb \
                        mongosh --quiet --eval 'db.adminCommand("ping")'

                    # Configure Flask for the temporary test database
                    export MONGO_URI="mongodb://127.0.0.1:27018/student_db"
                    export SECRET_KEY="ci-test-secret"

                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install --upgrade pip
                    pip install -r requirements.txt

                    pytest -v
                '''
            }
        }


        stage('Build Docker Image') {
            steps {
                sh '''
                    docker build \
                      -t ${ACR_LOGIN_SERVER}/${IMAGE_NAME}:${IMAGE_TAG} \
                      -t ${ACR_LOGIN_SERVER}/${IMAGE_NAME}:latest .
                '''
            }
        }

        stage('Push Image to ACR') {
            steps {
                sh '''
                    az login --identity
                    az acr login --name ${ACR_NAME}
                    docker push ${ACR_LOGIN_SERVER}/${IMAGE_NAME}:${IMAGE_TAG}
                    docker push ${ACR_LOGIN_SERVER}/${IMAGE_NAME}:latest
                '''
            }
        }

        
        stage('Deploy to Application VM') {
            steps {
                withCredentials([
                    string(
                        credentialsId: 'flask-secret-key',
                        variable: 'FLASK_SECRET_KEY'
                    )
                ]) {
                    sshagent(credentials: [SSH_CREDENTIAL]) {
                        sh '''
                            set +x
                            set -eu

                            # Get a temporary ACR access token
                            ACR_TOKEN=$(az acr login \
                                --name ${ACR_NAME} \
                                --expose-token \
                                --query accessToken -o tsv)

                            # Authenticate to ACR on the application VM
                            printf '%s' "$ACR_TOKEN" | ssh \
                                -o BatchMode=yes \
                                -o StrictHostKeyChecking=yes \
                                ${APP_VM} \
                                "sudo docker login ${ACR_LOGIN_SERVER} \
                                --username 00000000-0000-0000-0000-000000000000 \
                                --password-stdin"

                            unset ACR_TOKEN

                            # Pull the new image before replacing the running container
                            ssh ${APP_VM} \
                                "sudo docker pull ${ACR_LOGIN_SERVER}/${IMAGE_NAME}:${IMAGE_TAG} &&
                                sudo docker logout ${ACR_LOGIN_SERVER}"

                            # Remove the previous application container
                            ssh ${APP_VM} \
                                "sudo docker rm -f ${CONTAINER_NAME} 2>/dev/null || true"

                            # Start Flask with MongoDB connectivity and secret key
                            
                            
                            printf 'MONGO_URI=mongodb://flask-mongodb:27017/student_db\nSECRET_KEY=%s\n' "$FLASK_SECRET_KEY" | ssh \
                                -o BatchMode=yes \
                                -o StrictHostKeyChecking=yes \
                                ${APP_VM} \
                                "umask 077; \
                                trap 'rm -f /tmp/flask-app.env' EXIT; \
                                cat > /tmp/flask-app.env; \
                                sudo docker run -d \
                                --name ${CONTAINER_NAME} \
                                --network flask-network \
                                --restart unless-stopped \
                                -p ${APP_PORT}:5000 \
                                --env-file /tmp/flask-app.env \
                                ${ACR_LOGIN_SERVER}/${IMAGE_NAME}:${IMAGE_TAG}"

                        '''
                    }
                }
            }
        }


        stage('Verify Health') {
            steps {
                sshagent(credentials: [SSH_CREDENTIAL]) {
                    sh '''
                        for attempt in $(seq 1 12); do
                            if ssh -o BatchMode=yes \
                                -o StrictHostKeyChecking=yes \
                                ${APP_VM} \
                                "curl -fsS http://localhost:${APP_PORT}/health"; then
                                exit 0
                            fi
                            sleep 5
                        done

                        echo "Application health check failed"
                        exit 1
                    '''
                }
            }
        }
    }

    
        post {
            success {
                emailext(
                    subject: "SUCCESS: ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                    body: """
        Hello,
        
        The Flask Student Registration application was successfully deployed.
        
        Build Details:
        Job: ${env.JOB_NAME}
        Build Number: ${env.BUILD_NUMBER}
        Branch: ${env.GIT_BRANCH_NAME}
        Commit SHA: ${env.IMAGE_TAG}
        Docker Image: ${env.ACR_LOGIN_SERVER}/${env.IMAGE_NAME}:${env.IMAGE_TAG}
        Deployment Target: ${env.APP_VM}
        
        Application Health Check:
        http://localhost:${env.APP_PORT}/health
        
        Jenkins Build:
        ${env.BUILD_URL}
        
        Regards,
        Jenkins CI/CD Pipeline
        """,
                    to: 'yuveshbajpai01@gmail.com',
                    mimeType: 'text/plain'
                )
            }
        
            failure {
                emailext(
                    subject: "FAILURE: ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                    body: """
        Hello,
        
        The Flask Student Registration CI/CD pipeline has failed.
        
        Build Details:
        Job: ${env.JOB_NAME}
        Build Number: ${env.BUILD_NUMBER}
        Branch: ${env.GIT_BRANCH_NAME}
        Commit SHA: ${env.IMAGE_TAG}
        Failed Stage: ${env.STAGE_NAME}
        
        Please review the Jenkins console output.
        
        Jenkins Build:
        ${env.BUILD_URL}
        
        Regards,
        Jenkins CI/CD Pipeline
        """,
                    to: 'yuveshbajpai01@gmail.com',
                    mimeType: 'text/plain'
                )
            }
        
            always {
                sh 'docker image prune -f || true'
            }
        }

}
