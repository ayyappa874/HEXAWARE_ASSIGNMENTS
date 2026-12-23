"""Non-destructive live integration tests against SQL Server (AgroMarketDB) & MongoDB (AgroMarketAuditDB).

Automatically skips when SQL Server or MongoDB is unreachable (e.g., GitHub Actions CI or sandbox).
"""

import pytest

from dao import ReportDAO
from logging_service import ActivityLogger
from util.config import DatabaseConfig
from util.db_connection import SQLServerConnectionManager
from util.mongo_connection import MongoConnectionManager


def _get_live_sql():
    try:
        cfg = DatabaseConfig.from_env()
        mgr = SQLServerConnectionManager(cfg)
        mgr.test_connection()
        return mgr
    except Exception:
        return None


def _get_live_mongo():
    try:
        cfg = DatabaseConfig.from_env()
        mgr = MongoConnectionManager(cfg, server_selection_timeout_ms=1000)
        mgr.get_client().admin.command("ping")
        return mgr
    except Exception:
        return None


@pytest.mark.integration
def test_live_sql_reporting_views_and_rollback():
    sql = _get_live_sql()
    if sql is None:
        pytest.skip("Live SQL Server not reachable in this environment.")

    reports = ReportDAO(sql)
    assert len(reports.get_r1_farmer_sales()) >= 1
    assert len(reports.get_r2_batch_inventory_risk()) >= 1
    assert len(reports.get_r3_top_produce_demand()) >= 1

    # Verify explicit rollback leaves no residue in dbo.Orders
    with sql.get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM dbo.Orders")
        before_count = int(cur.fetchone()[0])

    with pytest.raises(RuntimeError, match="forced rollback"):
        with sql.transaction() as (_, cur):
            cur.execute("SELECT TOP 1 buyer_id FROM dbo.Buyer")
            bid = int(cur.fetchone()[0])
            cur.execute("INSERT INTO dbo.Orders (buyer_id, order_status) VALUES (?, N'Pending')", (bid,))
            raise RuntimeError("forced rollback")

    with sql.get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM dbo.Orders")
        after_count = int(cur.fetchone()[0])

    assert before_count == after_count


@pytest.mark.integration
def test_live_mongodb_audit_chain_integrity():
    mongo = _get_live_mongo()
    if mongo is None:
        pytest.skip("Live MongoDB not reachable in this environment.")

    try:
        logger = ActivityLogger(mongo_manager=mongo)
        verification = logger.verify_chain()
        assert verification["valid"] is True
    finally:
        mongo.close()
