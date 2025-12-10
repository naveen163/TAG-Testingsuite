import os
import requests
import psycopg2
import json

def get_env(name, default=None, required=True):
    value = os.getenv(name, default)
    if required and not value:
        raise RuntimeError(f"Missing required env var: {name}")
    return value

def get_allure_summary():
    """
    Use Jenkins BUILD_URL to build Allure summary URL.

    Example BUILD_URL:
      http://localhost:8081/job/TAG_Testsuite_Pipeline/35/
    Summary URL:
      http://localhost:8081/job/TAG_Testsuite_Pipeline/35/allure/widgets/summary.json
    """
    build_url = get_env("BUILD_URL")  # Jenkins sets this automatically
    if not build_url.endswith("/"):
        build_url += "/"

    allure_url = build_url + "allure/widgets/summary.json"
    print(f"[INFO] Fetching Allure summary from: {allure_url}")

    # If Jenkins has auth, set JENKINS_USER / JENKINS_TOKEN as env vars
    user = os.getenv("JENKINS_USER")
    token = os.getenv("JENKINS_TOKEN")
    auth = (user, token) if user and token else None

    try:
        resp = requests.get(allure_url, auth=auth, timeout=30)
        resp.raise_for_status()
        summary = resp.json()
        print("[INFO] Allure summary statistic:", summary.get("statistic"))
        return summary
    except requests.exceptions.HTTPError as http_err:
        print(f"[ERROR] HTTP error occurred: {http_err}")
        print(f"[ERROR] Response content: {resp.text}")
        raise
    except Exception as err:
        print(f"[ERROR] An error occurred: {err}")
        raise

def push_to_postgres(summary_json):
    stats = summary_json["statistic"]

    total   = int(stats["total"])
    passed  = int(stats["passed"])
    failed  = int(stats["failed"])
    broken  = int(stats["broken"])
    skipped = int(stats["skipped"])

    job_name  = get_env("JOB_NAME")
    build_num = int(get_env("BUILD_NUMBER"))
    build_url = get_env("BUILD_URL")
    status    = os.getenv("BUILD_STATUS", "UNKNOWN")

    print(f"[INFO] Pushing build {job_name} #{build_num} ({status}) to PostgreSQL")

    conn = psycopg2.connect(
        host=get_env("POSTGRES_HOST"),
        port=int(get_env("POSTGRES_PORT", "5432")),
        user=get_env("POSTGRES_USER"),
        password=get_env("POSTGRES_PASSWORD"),
        dbname=get_env("POSTGRES_DB"),
    )

    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO jenkins_test_runs
                (job_name, build_number, status,
                 total, passed, failed, broken, skipped, build_url)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (job_name, build_number) DO UPDATE SET
                status    = EXCLUDED.status,
                total     = EXCLUDED.total,
                passed    = EXCLUDED.passed,
                failed    = EXCLUDED.failed,
                broken    = EXCLUDED.broken,
                skipped   = EXCLUDED.skipped,
                build_url = EXCLUDED.build_url;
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
            ),
        )
        conn.commit()
        print("[INFO] ✅ Saved Allure summary to PostgreSQL successfully.")
    finally:
        conn.close()

def get_latest_build_report():
    """
    Fetch the latest build report API data.

    Example BUILD_URL:
      http://localhost:8081/job/TAG_Testsuite_Pipeline/35/
    Report API URL:
      http://localhost:8081/job/TAG_Testsuite_Pipeline/35/api/json
    """
    build_url = get_env("BUILD_URL")
    if not build_url.endswith("/"):
        build_url += "/"

    report_api_url = build_url + "api/json"
    print(f"[INFO] Fetching latest build report from: {report_api_url}")

    # If Jenkins has auth, set JENKINS_USER / JENKINS_TOKEN as env vars
    user = os.getenv("JENKINS_USER")
    token = os.getenv("JENKINS_TOKEN")
    auth = (user, token) if user and token else None

    resp = requests.get(report_api_url, auth=auth, timeout=30)
    resp.raise_for_status()
    report_data = resp.json()
    print("[INFO] Latest build report fetched successfully.")
    return report_data

def push_report_to_postgres(report_data):
    job_name  = get_env("JOB_NAME")
    build_num = int(get_env("BUILD_NUMBER"))

    print(f"[INFO] Storing latest build report for {job_name} #{build_num} in PostgreSQL")

    conn = psycopg2.connect(
        host=get_env("POSTGRES_HOST"),
        port=int(get_env("POSTGRES_PORT", "5432")),
        user=get_env("POSTGRES_USER"),
        password=get_env("POSTGRES_PASSWORD"),
        dbname=get_env("POSTGRES_DB"),
    )

    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO jenkins_build_reports
                (job_name, build_number, report_data)
            VALUES (%s, %s, %s)
            ON CONFLICT (job_name, build_number) DO UPDATE SET
                report_data = EXCLUDED.report_data;
            """,
            (
                job_name,
                build_num,
                json.dumps(report_data),
            ),
        )
        conn.commit()
        print("[INFO] ✅ Latest build report saved to PostgreSQL successfully.")
    finally:
        conn.close()

def main():
    summary = get_allure_summary()
    push_to_postgres(summary)

    report_data = get_latest_build_report()
    push_report_to_postgres(report_data)

if __name__ == "__main__":
    main()