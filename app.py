import json
import glob
import os
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify, request
from agent import run_agent
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)


def _load_reports_in_window(hours: int | None) -> list[dict]:
    """Load all reports within the given hour window. None = all reports."""
    files = sorted(glob.glob("report_*.json"), reverse=True)
    reports = []
    cutoff = datetime.utcnow() - timedelta(hours=hours) if hours else None
    for f in files:
        try:
            with open(f) as fh:
                r = json.load(fh)
            if cutoff:
                ts = datetime.fromisoformat(r.get("timestamp", ""))
                if ts < cutoff:
                    continue
            reports.append(r)
        except Exception:
            continue
    return reports


def _merge_reports(reports: list[dict]) -> dict:
    """Merge multiple reports into one aggregated view."""
    if not reports:
        return {"error": "No reports found in this time range"}
    if len(reports) == 1:
        return reports[0]

    all_anomalies, all_recs = [], []
    seen_anomalies, seen_recs = set(), set()

    for r in reports:
        for a in r.get("anomalies", []):
            key = (a.get("metric"), a.get("detail", "")[:60])
            if key not in seen_anomalies:
                seen_anomalies.add(key)
                all_anomalies.append(a)
        for rec in r.get("recommendations", []):
            key = (rec.get("area"), rec.get("action", "")[:60])
            if key not in seen_recs:
                seen_recs.add(key)
                all_recs.append(rec)

    latest = reports[0]
    return {
        "timestamp": latest["timestamp"],
        "server": latest["server"],
        "database": latest["database"],
        "anomalies_found": len(all_anomalies),
        "anomalies": all_anomalies,
        "recommendations": all_recs,
        "raw_metrics_summary": latest.get("raw_metrics_summary", {}),
        "report_count": len(reports),
        "oldest_report": reports[-1]["timestamp"] if reports else None,
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/run", methods=["POST"])
def run():
    try:
        report = run_agent()
        return jsonify(report)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/latest")
def latest():
    reports = sorted(glob.glob("report_*.json"), reverse=True)
    if not reports:
        return jsonify({"error": "No reports found"}), 404
    with open(reports[0]) as f:
        return jsonify(json.load(f))


@app.route("/report")
def get_report():
    """Filter reports by range: 12h | 7d | 30d | outliers"""
    range_param = request.args.get("range", "latest")
    only_outliers = request.args.get("outliers", "false") == "true"

    hours_map = {"12h": 12, "7d": 168, "30d": 720}
    hours = hours_map.get(range_param)

    reports = _load_reports_in_window(hours)
    merged = _merge_reports(reports)

    if "error" in merged:
        return jsonify(merged), 404

    if only_outliers:
        merged["anomalies"] = [a for a in merged["anomalies"] if a.get("severity") == "HIGH"]
        merged["anomalies_found"] = len(merged["anomalies"])
        merged["recommendations"] = [
            r for r in merged["recommendations"]
            if r.get("area") not in ("Missing Index",)
        ]

    merged["filter_range"] = range_param
    merged["filter_outliers_only"] = only_outliers
    return jsonify(merged)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    app.run(debug=False, host="0.0.0.0", port=port)
