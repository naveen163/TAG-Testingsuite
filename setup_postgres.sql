-- Create table for storing Jenkins test run results
CREATE TABLE IF NOT EXISTS jenkins_test_runs (
    job_name VARCHAR(255) NOT NULL,
    build_number INT NOT NULL,
    status VARCHAR(50),
    total INT,
    passed INT,
    failed INT,
    broken INT,
    skipped INT,
    build_url TEXT,
    PRIMARY KEY (job_name, build_number)
);

-- Create table for storing Jenkins build reports
CREATE TABLE IF NOT EXISTS jenkins_build_reports (
    job_name VARCHAR(255) NOT NULL,
    build_number INT NOT NULL,
    report_data JSONB,
    PRIMARY KEY (job_name, build_number)
);