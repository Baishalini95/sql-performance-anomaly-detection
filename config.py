import os

DB_CONFIG = {
    "server": os.getenv("SQL_SERVER", "localhost"),
    "database": os.getenv("SQL_DATABASE", "DemoDB"),
    "username": os.getenv("SQL_USERNAME", "sa"),
    "password": os.getenv("SQL_PASSWORD", "Admin@1234"),
    "driver": "{ODBC Driver 18 for SQL Server}",
    "timeout": 30,
    "trust_cert": "yes",
}

THRESHOLDS = {
    "cpu_percent": 85,
    "buffer_cache_hit_ratio": 90,   # below this is bad
    "avg_wait_ms": 500,
    "lock_wait_ms": 1000,
    "logical_reads": 100_000,
    "zscore_cutoff": 2.5,
}

SCHEDULE = "daily"   # daily | weekly | monthly

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")  # get free key at https://console.groq.com
