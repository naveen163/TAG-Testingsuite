# import os
# import json
# import mysql.connector


# def get_env(name, default=None, required=True):
#     value = os.getenv(name, default)
#     if required and not value:
#         raise RuntimeError(f"Missing required env var: {name}")
#     return value


# def get_allure_summary():
#     """
#     Read Allure summary.json from the workspace after Allure has generated the report.

#     From your Jenkins log:
#       Workspace: C:\ProgramData\Jenkins\.jenkins\workspace\TAG_Testsuite_Pipeline
#       Allure report: C:\ProgramData\Jenkins\.jenkins\workspace\TAG_Testsuite_Pipeline\allure-report

#     So the summary file is:
#       <WORKSPACE>\allure-report\widgets\summary.json
#     """

#     # Jenkins sets WORKSPACE; use it. Fallback to current dir just in case.
#     workspace = os.getenv("WORKSPACE", os.getcwd())
#     summary_path = os.path.join(workspace, "allure-report", "widgets", "summary.json")

#     print(f"[INFO] Reading Allure summary from file: {summary_path}")

#     if not os.path.exists(summary_path):
#         raise FileNotFoundError(f"Allure summary.json not found at: {summary_path}")

#     with open(summary_path, "r", encoding="utf-8") as f:
#         summary = json.load(f)

#     print("[INFO] Allure summary statistic:", summary.get("statistic"))
#     return summary


# def push_to_mysql(summary_json):
#     stats = summary_json["statistic"]

#     total   = int(stats["total"])
#     passed  = int(stats["passed"])
#     failed  = int(stats["failed"])
#     broken  = int(stats["broken"])
#     skipped = int(stats["skipped"])

#     # These come from Jenkins automatically for the current build
#     job_name  = get_env("JOB_NAME")
#     build_num = int(get_env("BUILD_NUMBER"))
#     build_url = get_env("BUILD_URL")
#     status    = os.getenv("BUILD_STATUS", "UNKNOWN")

#     print(f"[INFO] Pushing build {job_name} #{build_num} ({status}) to MySQL")

#     conn = mysql.connector.connect(
#         host=get_env("MYSQL_HOST"),
#         port=int(get_env("MYSQL_PORT", "3306")),
#         user=get_env("MYSQL_USER"),
#         password=get_env("MYSQL_PASSWORD"),
#         database=get_env("MYSQL_DB"),
#     )

#     try:
#         cur = conn.cursor()
#         cur.execute(
#             """
#             INSERT INTO jenkins_test_runs
#                 (job_name, build_number, status,
#                  total, passed, failed, broken, skipped, build_url)
#             VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
#             ON DUPLICATE KEY UPDATE
#                 status    = VALUES(status),
#                 total     = VALUES(total),
#                 passed    = VALUES(passed),
#                 failed    = VALUES(failed),
#                 broken    = VALUES(broken),
#                 skipped   = VALUES(skipped),
#                 build_url = VALUES(build_url);
#             """,
#             (
#                 job_name,
#                 build_num,
#                 status,
#                 total,
#                 passed,
#                 failed,
#                 broken,
#                 skipped,
#                 build_url,
#             ),
#         )
#         conn.commit()
#         print("[INFO]  Saved Allure summary to MySQL successfully.")
#     finally:
#         conn.close()


# def main():
#     summary = get_allure_summary()
#     push_to_mysql(summary)


# if __name__ == "__main__":
#     main()



import os
import json
import psycopg2


def get_env(name, default=None, required=True):
    value = os.getenv(name, default)
    if required and not value:
        raise RuntimeError(f"Missing required env var: {name}")
    return value


def get_allure_summary():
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
    stats = summary_json["statistic"]

    total = int(stats["total"])
    passed = int(stats["passed"])
    failed = int(stats["failed"])
    broken = int(stats["broken"])
    skipped = int(stats["skipped"])

    # Jenkins env vars
    job_name = get_env("JOB_NAME")
    build_num = int(get_env("BUILD_NUMBER"))
    build_url = get_env("BUILD_URL")
    status = os.getenv("BUILD_STATUS", "UNKNOWN")

    # NEW COLUMN → job_api
    job_api = os.getenv("JOB_API", "N/A")
    # You can set JOB_API in Jenkins if needed

    print(f"[INFO] Pushing build {job_name} #{build_num} ({status}) to PostgreSQL")

    conn = psycopg2.connect(
        host=get_env("POSTGRES_HOST", "localhost", required=False),
        port=get_env("POSTGRES_PORT", "5432", required=False),
        dbname=get_env("POSTGRES_DB", "QA-Jenkins", required=False),
        user=get_env("POSTGRES_USER", "postgres", required=False),
        password=get_env("POSTGRES_PASSWORD", "Naveen@123", required=False),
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
