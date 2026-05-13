# SQL Server Performance Anomaly Detection Agent

Detects outliers in latency, QPS, locks, I/O, buffer cache, and waits. Drafts diagnostics, action plans, index recommendations, and parameter tuning suggestions.

## Setup

```bash
pip install -r requirements.txt
```

Requires **ODBC Driver 17 for SQL Server** installed on the host.

## Configuration

Set environment variables before running:

```bash
set SQL_SERVER=<your_server>
set SQL_DATABASE=<your_database>
set SQL_USERNAME=<sa_or_service_account>
set SQL_PASSWORD=<password>
```

Or edit `config.py` directly (not recommended for production).

The service account needs at minimum:
```sql
GRANT VIEW SERVER STATE TO [<service_account>];
GRANT SELECT ON sys.master_files TO [<service_account>];
```

## Run

```bash
python agent.py
```

Outputs anomalies and recommendations to console and saves a timestamped JSON report.

## Files

| File | Purpose |
|---|---|
| `agent.py` | Main orchestrator — connect, collect, detect, recommend, report |
| `collectors.py` | DMV queries: waits, locks, I/O, CPU, top queries, missing indexes |
| `anomaly_detector.py` | Z-score + threshold-based outlier detection |
| `recommender.py` | Maps anomalies to tuning actions and index DDL |
| `config.py` | Connection config and thresholds |

## Scheduling

Run via Windows Task Scheduler or SQL Server Agent Job on daily/weekly cadence as required.
