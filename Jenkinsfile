
pipeline {
    agent any

    // ✅ DB details are defined here and passed to all stages & post
    environment {
        MYSQL_HOST     = "127.0.0.1"
        MYSQL_PORT     = "3306"
        MYSQL_DB       = "jenkins_results"
        MYSQL_USER     = "jenkins_user"
        MYSQL_PASSWORD = "StrongPassword123!"   // <-- your real password
    }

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
                rem Clean old reports to avoid stale JUnit XML
                if exist reports rmdir /S /Q reports
                if exist allure-results rmdir /S /Q allure-results

                rem Create reports folders if they don't exist
                mkdir reports
                mkdir reports\\junit
                mkdir allure-results

                rem Run tests with pytest and produce JUnit XML + Allure results
                venv\\Scripts\\python -m pytest tests ^
                    --junitxml=reports\\junit\\results.xml ^
                    --alluredir=allure-results
                """
            }
        }
    }

    post {
        always {
            // JUnit for Jenkins graphs + Test Results Analyzer
            junit allowEmptyResults: false, testResults: 'reports/junit/*.xml'

            // Allure report (path must match --alluredir above)
            allure([
                includeProperties: false,
                jdk: '',
                results: [[path: 'allure-results']],
                reportBuildPolicy: 'ALWAYS'
            ])

            // Store raw files as artifacts
            archiveArtifacts artifacts: 'reports/**/*.*, allure-results/**/*',
                             fingerprint: true, allowEmptyArchive: true

            // Capture final build result and log it
            script {
                echo "Final build result (inside pipeline): ${currentBuild.result}"
                // Expose build status as env var for Python script
                env.BUILD_STATUS = currentBuild.result ?: 'UNKNOWN'
            }

            // ✅ Call Python script to push Allure summary into MySQL
            bat """
            call venv\\Scripts\\activate
            python tools\\push_allure_to_mysql.py
            """
        }
    }
}
