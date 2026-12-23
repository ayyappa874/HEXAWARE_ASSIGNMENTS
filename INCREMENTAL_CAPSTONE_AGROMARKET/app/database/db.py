"""SQL Server connection helper backed by environment configuration (.env)."""

import pyodbc

from util.config import DatabaseConfig


def get_connection():
    """Open a pyodbc connection using DatabaseConfig from environment/.env."""
    try:
        config = DatabaseConfig.from_env()
        return pyodbc.connect(config.build_odbc_connection_string(), timeout=10)
    except Exception as exc:
        print("Database connection failed:", exc)
        return None
