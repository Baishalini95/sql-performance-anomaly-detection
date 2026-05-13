import json
import pyodbc
from datetime import datetime

from config import DB_CONFIG
from collectors import collect_all
from anomaly_detector import detect
from recommender import build_recommendations


def connect() -> pyodbc.Connection:
    conn_str = (
        f"DRIVER={DB_CONFIG['driver']};"
        f"SERVER={DB_CONFIG['server']};"
        f"DATABASE={DB_CONFIG['database']};"
        f"UID={DB_CONFIG['username']};"
        f"PWD={DB_CONFIG['password']};"
        f"Connection Timeout={DB_CONFIG['timeout']};"
        f"TrustServerCertificate={DB_CONFIG['trust_cert']};"
    )
    return pyodbc.connect(conn_str)


def run_agent() -> dict:
    print(f"[{datetime.utcnow().isoformat()}] Connecting to {DB_CONFIG['server']}...")
    conn = connect()

    print("Collecting metrics...")
    metrics = collect_all(conn)
    conn.close()

    print("Detecting anomalies...")
    anomalies = detect(metrics)

    print("Building recommendations...")
    missing_indexes = metrics.get("missing_indexes", [])
    recommendations = build_recommendations(anomalies, missing_indexes)

    report = {
        "timestamp": datetime.utcnow().isoformat(),
        "server": DB_CONFIG["server"],
        "database": DB_CONFIG["database"],
        "anomalies_found": len(anomalies),
        "anomalies": anomalies,
        "recommendations": recommendations,
        "raw_metrics_summary": {
            k: len(v) if isinstance(v, list) else v
            for k, v in metrics.items()
        },
    }

    _print_report(report)
    _save_report(report)
    return report


def _print_report(report: dict):
    print("\n" + "=" * 60)
    print(f"SQL Server Performance Anomaly Report")
    print(f"Server   : {report['server']} / {report['database']}")
    print(f"Timestamp: {report['timestamp']}")
    print(f"Anomalies: {report['anomalies_found']}")
    print("=" * 60)

    if not report["anomalies"]:
        print("No anomalies detected.")
    else:
        for a in report["anomalies"]:
            print(f"  [{a['severity']}] {a['metric']}: {a['detail']}")

    print("\n--- Recommendations ---")
    if not report["recommendations"]:
        print("No recommendations.")
    else:
        for r in report["recommendations"]:
            print(f"  [{r['area']}] {r['action']}")
            if r.get("query"):
                print(f"    Query: {r['query'][:120]}...")
    print("=" * 60 + "\n")


def _save_report(report: dict):
    filename = f"report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
    with open(filename, "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"Report saved to {filename}")


if __name__ == "__main__":
    run_agent()
