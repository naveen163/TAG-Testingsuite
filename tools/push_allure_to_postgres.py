import os
import json
import psycopg2


def get_env(name, default=None, required=True):
    """
    Helper to read environment variables with optional defaults.
    If required=True and value is missing/empty => raises RuntimeError.
    """
    value = os.getenv(name, default)
    if required and not value:
        raise RuntimeError(f"Missing required env var: {name}")
    return value


def get_allure_summary():
    """
    Read Allure summary.json from the workspace after Allure has generated the report.

    From your Jenkins log:
      Workspace: C:\ProgramData\Jenkins\.jenkins\workspace\TAG_Testsuite_Pipeline
      Allure report: C:\ProgramData\Jenkins\.jenkins\workspace\TAG_Testsuite_Pipeline\allure-report

    So the summary file is:
      <WORKSPACE>\allure-report\widgets\summary.json
    """

    # Jenkins sets WORKSPACE; use it. Fallback to current dir just in case.
    workspace = os.getenv("WORKSPACE", os.getcwd())
    summary_path = os.path.join(workspace, "allure-report", "widgets", "summary.json")

    print(f"[INFO] Reading Allure summary from file: {summary_path}")

    if not os.path.exists(summary_path):
        raise FileNotFoundError(f"Allure summary.json not found at: {summary_path}")

    with open(summary_path, "r", encoding="utf-8") as f:
        summary = json.load(f)

    print("[INFO] Allure summary statistic:", summary.get("statistic"))
    return summary


def push_to_postgres(summary_json):
    """
    Take the loaded Allure summary JSON and push core stats into PostgreSQL.
    Expects the table 'jenkins_test_runs' with columns:
      job_name, build_number, status, total, passed, failed,
      broken, skipped, build_url, job_api
    and PRIMARY KEY (job_name, build_number)
    """
    stats = summary_json["statistic"]

    total   = int(stats["total"])
    passed  = int(stats["passed"])
    failed  = int(stats["failed"])
    broken  = int(stats["broken"])
    skipped = int(stats["skipped"])

    # These come from Jenkins automatically for the current build
    job_name  = get_env("JOB_NAME")
    build_num = int(get_env("BUILD_NUMBER"))
    build_url = get_env("BUILD_URL")
    status    = os.getenv("BUILD_STATUS", "UNKNOWN")  # set in Jenkins post block

    # New column -> job_api (optional; default to empty string if not set)
    job_api   = os.getenv("JOB_API", "")

    print(f"[INFO] Pushing build {job_name} #{build_num} ({status}) to PostgreSQL")

    # PostgreSQL connection details (from Jenkins environment, with defaults)
    conn = psycopg2.connect(
        host=get_env("POSTGRES_HOST", "localhost", required=False),
        port=get_env("POSTGRES_PORT", "5432", required=False),
        dbname=get_env("POSTGRES_DB", "QA-Jenkins", required=False),
        user=get_env("POSTGRES_USER", "postgres", required=False),
        password=get_env("POSTGRES_PASSWORD", "postgres", required=False),
    )

    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO jenkins_test_runs
                (job_name, build_number, status,
                 total, passed, failed, broken, skipped,
                 build_url, job_api)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (job_name, build_number) DO UPDATE
                SET status    = EXCLUDED.status,
                    total     = EXCLUDED.total,
                    passed    = EXCLUDED.passed,
                    failed    = EXCLUDED.failed,
                    broken    = EXCLUDED.broken,
                    skipped   = EXCLUDED.skipped,
                    build_url = EXCLUDED.build_url,
                    job_api   = EXCLUDED.job_api;
            """,
            (
                job_name,
                build_num,
                status,
                total,
                passed,
                failed,
                broken,
                skipped,
                build_url,
                job_api,
            ),
        )
        conn.commit()
        print("[INFO] Saved Allure summary to PostgreSQL successfully.")
    finally:
        conn.close()


def main():
    summary = get_allure_summary()
    push_to_postgres(summary)


if __name__ == "__main__":
    main()
