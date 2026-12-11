pipeline {
    agent any

    triggers {
        githubPush()
        pollSCM('* * * * *')
    }

    environment {
        PYTHONDONTWRITEBYTECODE = '1'
    }

    stages {
        stage('Install') {
            steps {
                sh 'python3 -m venv .venv'
                sh '.venv/bin/pip install -q -r requirements.txt -r requirements-dev.txt'
            }
        }
        stage('Lint') {
            steps {
                sh '.venv/bin/flake8'
            }
        }
        stage('Test') {
            steps {
                sh '.venv/bin/python -m unittest discover -s tests -t . -v'
            }
        }
    }

    post {
        always {
            withCredentials([
                string(credentialsId: 'webex-token', variable: 'WEBEX_TOKEN'),
                string(credentialsId: 'webex-room-id', variable: 'WEBEX_ROOM_ID')
            ]) {
                sh """
                    export COMMIT_AUTHOR="\$(git log -1 --pretty=%an)"
                    export COMMIT_MSG="\$(git log -1 --pretty=%s)"
                    .venv/bin/python -m envdash.ci_notify ${currentBuild.currentResult} || true
                """
            }
        }
    }
}
