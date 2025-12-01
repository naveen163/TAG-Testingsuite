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
                venv\\Scripts\\python run_unittest_regression.py
                """
            }
        }

        stage('Archive reports') {
            steps {
                archiveArtifacts artifacts: 'reports/**/*.*', fingerprint: true
            }
        }
    }
}
