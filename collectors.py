QUERIES = {
    "buffer_cache": """
        SELECT
            (CAST(SUM(CASE WHEN physical_reads = 0 THEN 1.0 ELSE 0 END) AS FLOAT)
             / NULLIF(COUNT(*), 0)) * 100 AS buffer_cache_hit_ratio
        FROM sys.dm_exec_query_stats
        CROSS APPLY sys.dm_exec_sql_text(sql_handle);
    """,

    "wait_stats": """
        SELECT TOP 10
            wait_type,
            wait_time_ms / NULLIF(waiting_tasks_count, 0) AS avg_wait_ms,
            waiting_tasks_count
        FROM sys.dm_os_wait_stats
        WHERE wait_type NOT IN (
            'SLEEP_TASK','BROKER_TO_FLUSH','BROKER_TASK_STOP','CLR_AUTO_EVENT',
            'DISPATCHER_QUEUE_SEMAPHORE','FT_IFTS_SCHEDULER_IDLE_WAIT',
            'HADR_WORK_QUEUE','ONDEMAND_TASK_QUEUE','REQUEST_FOR_DEADLOCK_SEARCH',
            'RESOURCE_QUEUE','SERVER_IDLE_CHECK','SLEEP_DBSTARTUP','SLEEP_DBRECOVER',
            'SLEEP_MASTERDBREADY','SLEEP_MASTERMDREADY','SLEEP_MASTERUPGRADED',
            'SLEEP_MSDBSTARTUP','SLEEP_TEMPDBSTARTUP','SNI_HTTP_ACCEPT',
            'SP_SERVER_DIAGNOSTICS_SLEEP','SQLTRACE_BUFFER_FLUSH','WAITFOR',
            'XE_DISPATCHER_WAIT','XE_TIMER_EVENT'
        )
        ORDER BY avg_wait_ms DESC;
    """,

    "top_queries": """
        SELECT TOP 10
            qs.total_elapsed_time / qs.execution_count / 1000.0 AS avg_elapsed_ms,
            qs.total_logical_reads / qs.execution_count AS avg_logical_reads,
            qs.execution_count,
            qs.total_worker_time / qs.execution_count / 1000.0 AS avg_cpu_ms,
            SUBSTRING(st.text, (qs.statement_start_offset/2)+1,
                ((CASE qs.statement_end_offset WHEN -1 THEN DATALENGTH(st.text)
                  ELSE qs.statement_end_offset END - qs.statement_start_offset)/2)+1
            ) AS query_text
        FROM sys.dm_exec_query_stats qs
        CROSS APPLY sys.dm_exec_sql_text(qs.sql_handle) st
        ORDER BY avg_elapsed_ms DESC;
    """,

    "locks": """
        SELECT
            request_session_id,
            resource_type,
            resource_database_id,
            request_mode,
            request_status,
            request_wait_time_ms
        FROM sys.dm_exec_requests
        WHERE blocking_session_id <> 0
        ORDER BY request_wait_time_ms DESC;
    """,

    "io_stats": """
        SELECT TOP 10
            DB_NAME(vfs.database_id) AS db_name,
            mf.physical_name,
            vfs.io_stall_read_ms / NULLIF(vfs.num_of_reads, 0) AS avg_read_ms,
            vfs.io_stall_write_ms / NULLIF(vfs.num_of_writes, 0) AS avg_write_ms,
            vfs.num_of_reads,
            vfs.num_of_writes
        FROM sys.dm_io_virtual_file_stats(NULL, NULL) vfs
        JOIN sys.master_files mf ON vfs.database_id = mf.database_id
            AND vfs.file_id = mf.file_id
        ORDER BY (vfs.io_stall_read_ms + vfs.io_stall_write_ms) DESC;
    """,

    "cpu_usage": """
        SELECT TOP 1
            record.value('(./Record/SchedulerMonitorEvent/SystemHealth/ProcessUtilization)[1]', 'int')
                AS sql_cpu_percent
        FROM (
            SELECT CONVERT(XML, record) AS record
            FROM sys.dm_os_ring_buffers
            WHERE ring_buffer_type = N'RING_BUFFER_SCHEDULER_MONITOR'
        ) AS ring_data
        ORDER BY record.value('(./Record/@id)[1]', 'bigint') DESC;
    """,

    "missing_indexes": """
        SELECT TOP 10
            DB_NAME(mid.database_id) AS db_name,
            OBJECT_NAME(mid.object_id, mid.database_id) AS table_name,
            migs.avg_total_user_cost * migs.avg_user_impact * (migs.user_seeks + migs.user_scans)
                AS improvement_measure,
            'CREATE INDEX [IX_' + OBJECT_NAME(mid.object_id, mid.database_id) + '_missing]'
            + ' ON ' + mid.statement
            + ' (' + ISNULL(mid.equality_columns, '')
            + CASE WHEN mid.inequality_columns IS NOT NULL
                   THEN (CASE WHEN mid.equality_columns IS NOT NULL THEN ',' ELSE '' END)
                        + mid.inequality_columns ELSE '' END + ')'
            + ISNULL(' INCLUDE (' + mid.included_columns + ')', '') AS create_index_statement
        FROM sys.dm_db_missing_index_details mid
        JOIN sys.dm_db_missing_index_groups mig ON mid.index_handle = mig.index_handle
        JOIN sys.dm_db_missing_index_group_stats migs ON mig.index_group_handle = migs.group_handle
        ORDER BY improvement_measure DESC;
    """,
}


def collect_all(conn) -> dict:
    import pyodbc
    results = {}
    cursor = conn.cursor()
    for name, sql in QUERIES.items():
        try:
            cursor.execute(sql)
            cols = [c[0] for c in cursor.description]
            results[name] = [dict(zip(cols, row)) for row in cursor.fetchall()]
        except pyodbc.Error as e:
            results[name] = {"error": str(e)}
    cursor.close()
    return results
