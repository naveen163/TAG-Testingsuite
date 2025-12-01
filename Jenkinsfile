pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Set up Python env') {
            steps {
                bat """
                "C:\\Users\\ASUS\\AppData\\Local\\Programs\\Python\\Python311\\python.exe" -m venv venv
                venv\\Scripts\\pip install --upgrade pip
                venv\\Scripts\\pip install -r requirements.txt
                """
            }
        }

        stage('Run Selenium / Pytest suite') {
            steps {
                bat """
                rem Create reports folders if they don't exist
                if not exist reports mkdir reports
                if not exist reports\\junit mkdir reports\\junit

                rem Run tests with pytest and produce JUnit XML
                venv\\Scripts\\python -m pytest tests ^
                    --junitxml=reports\\junit\\results.xml
                """
            }
        }

        stage('Archive reports') {
            steps {
                // Load test results into Jenkins (needed for graphs + Test Results Analyzer)
                junit 'reports/junit/*.xml'

                // Keep all report files as artifacts
                archiveArtifacts artifacts: 'reports/**/*.*', fingerprint: true
            }
        }
    }
}
