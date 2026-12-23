"""Quick standalone SQL Server connectivity check driven by .env configuration."""

from util.config import DatabaseConfig
from util.db_connection import SQLServerConnectionManager


def get_connection():
    """Return a pyodbc connection configured via .env."""
    config = DatabaseConfig.from_env()
    return SQLServerConnectionManager(config).create_connection()


def main() -> None:
    try:
        config = DatabaseConfig.from_env()
        manager = SQLServerConnectionManager(config)
        with manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT TABLE_NAME
                FROM INFORMATION_SCHEMA.TABLES
                WHERE TABLE_TYPE = 'BASE TABLE'
                AND TABLE_NAME != 'sysdiagrams'
                ORDER BY TABLE_NAME
            """)
            tables = [row[0] for row in cursor.fetchall()]
            cursor.close()

        print(f"Connected to {config.sql_database}!")
        print("\nAvailable Tables:")
        for table in tables:
            print(table)
        print("\nTotal Tables:", len(tables))
    except Exception as exc:
        print("Database Error:", exc)


if __name__ == "__main__":
    main()
