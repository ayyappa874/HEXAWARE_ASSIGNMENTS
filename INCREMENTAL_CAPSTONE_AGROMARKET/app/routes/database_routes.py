"""Database metadata route backed by the shared SQLServerConnectionManager."""

from fastapi import APIRouter, Depends

from app.dependencies import get_db_config, get_sql_manager
from util.config import DatabaseConfig
from util.db_connection import SQLServerConnectionManager

router = APIRouter(prefix="/database", tags=["Database"])


@router.get("/tables")
def get_tables(
    sql_manager: SQLServerConnectionManager = Depends(get_sql_manager),
    config: DatabaseConfig = Depends(get_db_config),
):
    with sql_manager.get_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT TABLE_NAME
                FROM INFORMATION_SCHEMA.TABLES
                WHERE TABLE_TYPE = 'BASE TABLE'
                AND TABLE_NAME != 'sysdiagrams'
                ORDER BY TABLE_NAME
            """)
            tables = [row[0] for row in cursor.fetchall()]
        finally:
            cursor.close()

    return {
        "database": config.sql_database,
        "total_tables": len(tables),
        "tables": tables,
    }
