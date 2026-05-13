def build_recommendations(anomalies: list[dict], missing_indexes: list) -> list[dict]:
    recs = []

    for a in anomalies:
        metric = a.get("metric")

        if metric == "buffer_cache_hit_ratio":
            recs.append({
                "area": "Memory",
                "action": "Increase max server memory or add RAM. Review large table scans consuming buffer pool.",
                "ref_anomaly": a,
            })

        elif metric == "wait_stats":
            wt = a.get("wait_type", "")
            if "PAGEIOLATCH" in wt:
                recs.append({"area": "I/O", "action": "Check disk subsystem latency; consider moving data files to faster storage.", "ref_anomaly": a})
            elif "LCK_M" in wt:
                recs.append({"area": "Locking", "action": "Review transaction isolation levels; consider READ_COMMITTED_SNAPSHOT.", "ref_anomaly": a})
            elif "CXPACKET" in wt or "CXCONSUMER" in wt:
                recs.append({"area": "Parallelism", "action": "Tune MAXDOP and Cost Threshold for Parallelism.", "ref_anomaly": a})
            elif "SOS_SCHEDULER_YIELD" in wt:
                recs.append({"area": "CPU", "action": "Identify CPU-bound queries; review missing indexes and query plans.", "ref_anomaly": a})
            else:
                recs.append({"area": "Waits", "action": f"Investigate wait type {wt}; consult sys.dm_os_wait_stats documentation.", "ref_anomaly": a})

        elif metric == "query_latency":
            recs.append({
                "area": "Query Tuning",
                "action": "Review execution plan for the slow query. Look for key lookups, scans, and implicit conversions.",
                "query": a.get("query_text"),
                "ref_anomaly": a,
            })

        elif metric == "logical_reads":
            recs.append({
                "area": "Index / Query",
                "action": "High logical reads suggest missing covering index or full table scan. See missing index recommendations below.",
                "query": a.get("query_text"),
                "ref_anomaly": a,
            })

        elif metric == "lock_wait":
            recs.append({
                "area": "Blocking",
                "action": f"Session {a.get('session_id')} is blocked. Kill or wait; review long-running transactions and lock escalation.",
                "ref_anomaly": a,
            })

        elif metric == "io_read_stall":
            recs.append({
                "area": "I/O",
                "action": f"High read stall on {a.get('file')}. Check disk queue depth; consider SSD or separating data/log files.",
                "ref_anomaly": a,
            })

        elif metric == "cpu_percent":
            recs.append({
                "area": "CPU",
                "action": "CPU is critically high. Identify top CPU queries via sys.dm_exec_query_stats and optimize or schedule them off-peak.",
                "ref_anomaly": a,
            })

    # Missing index suggestions
    if missing_indexes and not isinstance(missing_indexes, dict):
        for idx in missing_indexes[:5]:
            recs.append({
                "area": "Missing Index",
                "action": idx.get("create_index_statement", ""),
                "table": idx.get("table_name"),
                "improvement_measure": idx.get("improvement_measure"),
            })

    return recs
