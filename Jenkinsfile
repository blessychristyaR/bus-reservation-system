pipeline {
    agent any

    triggers { pollSCM('H/2 * * * *') }

    environment {
        IMAGE      = "YOUR_DOCKERHUB_USERNAME/bus-reservation"
        TAG        = "${env.BUILD_NUMBER}"
        KUBECONFIG = "/var/lib/jenkins/.kube/config"
    }

    stages {
        stage('Build image') {
            steps { sh 'docker build -t $IMAGE:$TAG .' }
        }
        stage('Test') {
            steps { sh 'docker run --rm $IMAGE:$TAG python -m pytest -q -p no:cacheprovider' }
        }
        stage('Push to Docker Hub') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub',
                        usernameVariable: 'DH_USER', passwordVariable: 'DH_PASS')]) {
                    sh 'echo "$DH_PASS" | docker login -u "$DH_USER" --password-stdin'
                    sh 'docker push $IMAGE:$TAG'
                }
            }
        }
        stage('Deploy to Kubernetes') {
            steps {
                sh 'sed "s|IMAGE_PLACEHOLDER|$IMAGE:$TAG|" k8s/deployment.yaml | kubectl apply -f -'
                sh 'kubectl apply -f k8s/service.yaml'
                sh 'kubectl rollout status deployment/bus-app --timeout=120s'
            }
        }
    }

    post {
        always { sh 'docker logout || true' }
    }
}
