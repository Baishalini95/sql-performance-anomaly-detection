import json
import glob
import os
from flask import Flask, render_template, jsonify
from agent import run_agent
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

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

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    app.run(debug=False, host="0.0.0.0", port=port)
