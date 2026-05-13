import statistics
from config import THRESHOLDS


def _zscore_outliers(values: list[float], cutoff: float) -> list[int]:
    if len(values) < 3:
        return []
    mean = statistics.mean(values)
    stdev = statistics.stdev(values)
    if stdev == 0:
        return []
    return [i for i, v in enumerate(values) if abs((v - mean) / stdev) > cutoff]


def detect(metrics: dict) -> list[dict]:
    anomalies = []
    cutoff = THRESHOLDS["zscore_cutoff"]

    # Buffer cache hit ratio
    bc = metrics.get("buffer_cache", [])
    if bc and not isinstance(bc, dict):
        ratio = bc[0].get("buffer_cache_hit_ratio", 100)
        if ratio is not None and ratio < THRESHOLDS["buffer_cache_hit_ratio"]:
            anomalies.append({
                "metric": "buffer_cache_hit_ratio",
                "value": round(ratio, 2),
                "threshold": THRESHOLDS["buffer_cache_hit_ratio"],
                "severity": "HIGH",
                "detail": f"Buffer cache hit ratio {ratio:.1f}% is below {THRESHOLDS['buffer_cache_hit_ratio']}%",
            })

    # Wait stats
    waits = metrics.get("wait_stats", [])
    if waits and not isinstance(waits, dict):
        wait_times = [r.get("avg_wait_ms") or 0 for r in waits]
        outlier_idxs = _zscore_outliers(wait_times, cutoff)
        for i in outlier_idxs:
            row = waits[i]
            anomalies.append({
                "metric": "wait_stats",
                "wait_type": row.get("wait_type"),
                "value": row.get("avg_wait_ms"),
                "severity": "HIGH" if row.get("avg_wait_ms", 0) > THRESHOLDS["avg_wait_ms"] else "MEDIUM",
                "detail": f"Wait type {row.get('wait_type')} avg {row.get('avg_wait_ms')} ms is an outlier",
            })

    # Top queries — latency and logical reads
    queries = metrics.get("top_queries", [])
    if queries and not isinstance(queries, dict):
        elapsed_vals = [r.get("avg_elapsed_ms") or 0 for r in queries]
        reads_vals = [r.get("avg_logical_reads") or 0 for r in queries]
        for i in _zscore_outliers(elapsed_vals, cutoff):
            row = queries[i]
            anomalies.append({
                "metric": "query_latency",
                "value": row.get("avg_elapsed_ms"),
                "severity": "HIGH",
                "detail": f"Query avg elapsed {row.get('avg_elapsed_ms'):.1f} ms is an outlier",
                "query_text": (row.get("query_text") or "")[:200],
            })
        for i in _zscore_outliers(reads_vals, cutoff):
            row = queries[i]
            if row.get("avg_logical_reads", 0) > THRESHOLDS["logical_reads"]:
                anomalies.append({
                    "metric": "logical_reads",
                    "value": row.get("avg_logical_reads"),
                    "severity": "MEDIUM",
                    "detail": f"Query avg logical reads {row.get('avg_logical_reads')} is an outlier",
                    "query_text": (row.get("query_text") or "")[:200],
                })

    # Locks
    locks = metrics.get("locks", [])
    if locks and not isinstance(locks, dict):
        for row in locks:
            wait_ms = row.get("request_wait_time_ms", 0) or 0
            if wait_ms > THRESHOLDS["lock_wait_ms"]:
                anomalies.append({
                    "metric": "lock_wait",
                    "session_id": row.get("request_session_id"),
                    "value": wait_ms,
                    "severity": "HIGH",
                    "detail": f"Session {row.get('request_session_id')} blocked for {wait_ms} ms",
                })

    # I/O stall
    io = metrics.get("io_stats", [])
    if io and not isinstance(io, dict):
        read_vals = [r.get("avg_read_ms") or 0 for r in io]
        for i in _zscore_outliers(read_vals, cutoff):
            row = io[i]
            anomalies.append({
                "metric": "io_read_stall",
                "file": row.get("physical_name"),
                "value": row.get("avg_read_ms"),
                "severity": "MEDIUM",
                "detail": f"File {row.get('physical_name')} avg read stall {row.get('avg_read_ms')} ms is an outlier",
            })

    # CPU
    cpu = metrics.get("cpu_usage", [])
    if cpu and not isinstance(cpu, dict):
        pct = cpu[0].get("sql_cpu_percent", 0) or 0
        if pct > THRESHOLDS["cpu_percent"]:
            anomalies.append({
                "metric": "cpu_percent",
                "value": pct,
                "severity": "HIGH",
                "detail": f"SQL Server CPU at {pct}%, threshold is {THRESHOLDS['cpu_percent']}%",
            })

    return anomalies
