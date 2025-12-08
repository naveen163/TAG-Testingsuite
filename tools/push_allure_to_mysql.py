import os
import requests
import mysql.connector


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

    resp = requests.get(allure_url, auth=auth, timeout=30)
    resp.raise_for_status()
    summary = resp.json()
    print("[INFO] Allure summary statistic:", summary.get("statistic"))
    return summary


def push_to_mysql(summary_json):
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

    print(f"[INFO] Pushing build {job_name} #{build_num} ({status}) to MySQL")

    conn = mysql.connector.connect(
        host=get_env("MYSQL_HOST"),
        port=int(get_env("MYSQL_PORT", "3306")),
        user=get_env("MYSQL_USER"),
        password=get_env("MYSQL_PASSWORD"),
        database=get_env("MYSQL_DB"),
    )

    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO jenkins_test_runs
                (job_name, build_number, status,
                 total, passed, failed, broken, skipped, build_url)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                status    = VALUES(status),
                total     = VALUES(total),
                passed    = VALUES(passed),
                failed    = VALUES(failed),
                broken    = VALUES(broken),
                skipped   = VALUES(skipped),
                build_url = VALUES(build_url);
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
        print("[INFO] ✅ Saved Allure summary to MySQL successfully.")
    finally:
        conn.close()


def main():
    summary = get_allure_summary()
    push_to_mysql(summary)


if __name__ == "__main__":
    main()
