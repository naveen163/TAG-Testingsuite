pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                // Pull code from this Git repo/branch
                checkout scm
            }
        }

        stage('Set up Python env') {
            steps {
                // If Jenkins runs on Windows, use bat.
                // If it’s Linux, change 'bat' to 'sh' and adjust paths.
                bat '''
                python -m venv venv
                venv\\Scripts\\pip install --upgrade pip
                venv\\Scripts\\pip install -r requirements.txt
                '''
            }
        }

        stage('Run Selenium / Pytest suite') {
            steps {
                // Run your main test runner script
                bat '''
                venv\\Scripts\\python run_unittest_regression.py
                '''
            }
        }

        stage('Archive reports') {
            steps {
                // Save any reports so you can download/view from Jenkins
                archiveArtifacts artifacts: 'reports/**/*.*', fingerprint: true
            }
        }
    }
}
