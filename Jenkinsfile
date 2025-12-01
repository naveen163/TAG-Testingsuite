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
                venv\\Scripts\\python -m pip install --upgrade pip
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
                if not exist allure-results mkdir allure-results

                rem Run tests with pytest and produce JUnit XML + Allure results
                venv\\Scripts\\python -m pytest tests ^
                    --junitxml=reports\\junit\\results.xml ^
                    --alluredir=allure-results
                """
            }
        }
    }

    post {
        // This block runs AFTER the stages, even if tests failed
        always {
            // JUnit for Jenkins graphs + Test Results Analyzer
            junit 'reports/junit/*.xml'

            // Allure report (path must match --alluredir above)
            allure([
                includeProperties: false,
                jdk: '',
                results: [[path: 'allure-results']],
                reportBuildPolicy: 'ALWAYS'
            ])

            // Optional: store raw files as artifacts
            archiveArtifacts artifacts: 'reports/**/*.* , allure-results/**/*', fingerprint: true
        }
    }
}
