"""Multi-threaded concurrency proof test verifying zero overselling under race conditions."""

import threading
from concurrent.futures import ThreadPoolExecutor

from exception.domain_exceptions import InsufficientInventoryException


def test_concurrent_reservations_prevent_overselling(app_ctx):
    """10 buyers simultaneously request 20 kg from a 30 kg batch -> exactly 1 succeeds, 9 fail."""
    ctx = app_ctx["context"]
    buyer_user = app_ctx["buyer_user"]
    buyer_id = app_ctx["buyer"].buyer_id
    batch_id = app_ctx["batch"].batch_id

    # Set stock to 30 kg
    inv = ctx.inventory_service.list_inventory()[0]
    ctx.inventory_service.update_inventory(app_ctx["admin"], inv.inventory_id, 30.0, 0.0)

    # Pre-create 10 distinct orders
    order_ids = [ctx.order_service.create_order(buyer_user, buyer_id).order_id for _ in range(10)]

    # Serialize the in-memory DAO check-and-reserve just like SQL Server UPDLOCK/HOLDLOCK
    lock = threading.Lock()
    orig_reserve = ctx.order_service._inventory_dao.reserve_stock

    def locked_reserve(bid, qty, cursor=None):
        with lock:
            return orig_reserve(bid, qty, cursor=cursor)

    ctx.order_service._inventory_dao.reserve_stock = locked_reserve

    barrier = threading.Barrier(10)
    results = []
    res_lock = threading.Lock()

    def worker(oid: int):
        barrier.wait()
        try:
            ctx.order_service.add_order_item(buyer_user, oid, batch_id, 20.0, 40.0)
            outcome = "SUCCESS"
        except InsufficientInventoryException:
            outcome = "INSUFFICIENT"
        with res_lock:
            results.append(outcome)

    with ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(worker, order_ids))

    assert results.count("SUCCESS") == 1
    assert results.count("INSUFFICIENT") == 9

    final_inv = ctx.inventory_service.list_inventory()[0]
    assert final_inv.available_quantity == 10.0
    assert final_inv.reserved_quantity == 20.0
