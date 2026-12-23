"""Interactive CLI menus for AgroMarket Intelligence portals."""

from datetime import date
from getpass import getpass

from entity.app_user import AppUser
from exception.base_exception import AgroMarketPlatformError
from main.context import ApplicationContext
from reports.report_formatter import (
    format_activity_logs,
    format_operation_counts,
    format_r1_farmer_sales,
    format_r2_inventory_risk,
    format_r3_produce_demand,
    format_table,
)
from util.constants import ROLE_BUYER, ROLE_FARMER, ROLE_MARKET_ADMIN


class AgroMarketCLIApp:
    """Role-based console application mirroring the capstone portal architecture."""

    def __init__(self, context: ApplicationContext) -> None:
        self._ctx = context

    def run(self) -> None:
        print("==============================================")
        print("     AGROMARKET INTELLIGENCE PLATFORM")
        print("  Python 3 + SQL Server + MongoDB + AI ML")
        print("==============================================")

        user = self._login_loop()
        if user is None:
            print("Goodbye.")
            return

        print(f"\nWelcome, {user.full_name} [{user.user_code} | Role: {user.user_role}]!")

        while True:
            print("\n--- MAIN MENU ---")
            print("1. Farmer Portal")
            print("2. Buyer Portal")
            print("3. Market Admin Console")
            print("4. Enterprise Reports (R1-R3)")
            print("5. AI Freshness & Price Intelligence")
            print("6. MongoDB Activity Audit Logs")
            print("S. Switch User")
            print("0. Exit")
            choice = input("Select an option: ").strip().upper()

            try:
                if choice == "1":
                    self._farmer_portal(user)
                elif choice == "2":
                    self._buyer_portal(user)
                elif choice == "3":
                    self._admin_portal(user)
                elif choice == "4":
                    self._reports_menu()
                elif choice == "5":
                    self._ai_menu(user)
                elif choice == "6":
                    self._audit_menu(user)
                elif choice == "S":
                    new_user = self._login_loop()
                    if new_user is not None:
                        user = new_user
                        print(f"\nSwitched to {user.full_name} [{user.user_code} | Role: {user.user_role}]!")
                elif choice == "0":
                    print("Exiting AgroMarket Intelligence. Goodbye!")
                    return
                else:
                    print("Invalid option. Please try again.")
            except AgroMarketPlatformError as exc:
                print(f"\n[Platform Error] {exc}")
            except ValueError as exc:
                print(f"\n[Input Error] {exc}")

    def _login_loop(self):
        while True:
            identifier = input("\nUser Code or Email (or 'exit' to quit): ").strip()
            if identifier.lower() == "exit":
                return None
            password = getpass("Password: ")
            try:
                return self._ctx.auth_service.authenticate(identifier, password)
            except AgroMarketPlatformError as exc:
                print(f"[Auth Error] {exc}")

    def _farmer_portal(self, user: AppUser) -> None:
        while True:
            print("\n--- FARMER PORTAL ---")
            print("1. List My Produce Catalog")
            print("2. Add New Produce")
            print("3. List Harvest Batches")
            print("4. Add Harvest Batch (Auto-creates Inventory)")
            print("5. Add Traceability Event")
            print("0. Back")
            choice = input("Choice: ").strip()
            if choice == "0":
                return
            if choice == "1":
                fid = user.linked_farmer_id if user.user_role == ROLE_FARMER else None
                rows = self._ctx.produce_service.list_produce(farmer_id=fid)
                print(format_table(
                    ["ID", "Farmer", "Produce", "Category", "Unit"],
                    [[p.produce_id, p.farmer_name or p.farmer_id, p.produce_name, p.category, p.unit] for p in rows],
                ))
            elif choice == "2":
                fid = user.linked_farmer_id or int(input("Farmer ID: "))
                name = input("Produce Name: ")
                cat = input("Category (optional): ") or None
                unit = input("Unit (e.g. kg): ")
                desc = input("Description (optional): ") or None
                created = self._ctx.produce_service.add_produce(user, fid, name, unit, cat, desc)
                print(f"Created Produce ID {created.produce_id}: {created.produce_name}")
            elif choice == "3":
                fid = user.linked_farmer_id if user.user_role == ROLE_FARMER else None
                rows = self._ctx.batch_service.list_batches(farmer_id=fid)
                print(format_table(
                    ["Batch", "Produce", "Harvested", "Qty", "Temp(C)", "Humidity%", "Quality", "Status"],
                    [
                        [
                            b.batch_id, b.produce_name or b.produce_id, b.harvest_date, b.quantity,
                            b.storage_temperature, b.humidity, b.initial_quality, b.batch_status,
                        ]
                        for b in rows
                    ],
                ))
            elif choice == "4":
                pid = int(input("Produce ID: "))
                hdate = date.fromisoformat(input("Harvest Date (YYYY-MM-DD): ").strip())
                qty = float(input("Quantity: "))
                temp_raw = input("Storage Temp C (optional): ").strip()
                hum_raw = input("Humidity % (optional): ").strip()
                qual_raw = input("Initial Quality 0-10 (optional): ").strip()
                created = self._ctx.batch_service.create_batch(
                    user,
                    pid,
                    hdate,
                    qty,
                    storage_temperature=float(temp_raw) if temp_raw else None,
                    humidity=float(hum_raw) if hum_raw else None,
                    initial_quality=float(qual_raw) if qual_raw else None,
                )
                print(f"Created Batch ID {created.batch_id} with initial inventory {qty}.")
            elif choice == "5":
                bid = int(input("Batch ID: "))
                etype = input("Event Type (e.g. Quality Verified): ")
                desc = input("Description (optional): ") or None
                loc = input("Location (optional): ") or None
                ev = self._ctx.traceability_service.add_event(user, bid, etype, desc, loc)
                print(f"Recorded Traceability Event ID {ev.trace_id}.")

    def _buyer_portal(self, user: AppUser) -> None:
        while True:
            print("\n--- BUYER PORTAL ---")
            print("1. Browse Available Inventory")
            print("2. List Orders")
            print("3. Create New Order")
            print("4. Add Item to Order (SERIALIZABLE stock reservation)")
            print("5. View Order Items & Traceability")
            print("0. Back")
            choice = input("Choice: ").strip()
            if choice == "0":
                return
            if choice == "1":
                inv = self._ctx.inventory_service.list_inventory()
                print(format_table(
                    ["Inv ID", "Batch", "Produce", "Available", "Reserved", "Total"],
                    [[i.inventory_id, i.batch_id, i.produce_name, i.available_quantity, i.reserved_quantity, i.total_quantity] for i in inv],
                ))
            elif choice == "2":
                bid = user.linked_buyer_id if user.user_role == ROLE_BUYER else None
                orders = self._ctx.order_service.list_orders(buyer_id=bid)
                print(format_table(
                    ["Order ID", "Buyer", "Total", "Status", "Order Date"],
                    [[o.order_id, o.buyer_name or o.buyer_id, f"{o.total_amount:.2f}", o.order_status, o.order_date] for o in orders],
                ))
            elif choice == "3":
                bid = user.linked_buyer_id or int(input("Buyer ID: "))
                order = self._ctx.order_service.create_order(user, bid)
                print(f"Created Order ID {order.order_id} (Status: {order.order_status}).")
            elif choice == "4":
                oid = int(input("Order ID: "))
                bid = int(input("Batch ID: "))
                qty = float(input("Quantity: "))
                price = float(input("Unit Price: "))
                item = self._ctx.order_service.add_order_item(user, oid, bid, qty, price)
                print(f"Added Item ID {item.item_id} | Subtotal: {item.subtotal:.2f}")
            elif choice == "5":
                oid = int(input("Order ID: "))
                items = self._ctx.order_service.get_order_items(oid)
                print(format_table(
                    ["Item ID", "Batch", "Produce", "Qty", "Unit Price", "Subtotal"],
                    [[it.item_id, it.batch_id, it.produce_name, it.quantity, it.unit_price, it.subtotal] for it in items],
                ))

    def _admin_portal(self, user: AppUser) -> None:
        if user.user_role != ROLE_MARKET_ADMIN:
            print("Access denied: Market Admin role required.")
            return
        while True:
            print("\n--- MARKET ADMIN CONSOLE ---")
            print("1. List All Farmers")
            print("2. List All Buyers")
            print("3. List Pending User Requests")
            print("4. Approve Pending User")
            print("5. Update Order Status")
            print("6. List / Update Deliveries")
            print("0. Back")
            choice = input("Choice: ").strip()
            if choice == "0":
                return
            if choice == "1":
                rows = self._ctx.farmer_service.list_farmers()
                print(format_table(
                    ["ID", "Name", "Phone", "Email", "Address"],
                    [[f.farmer_id, f.farmer_name, f.phone, f.email, f.address] for f in rows],
                ))
            elif choice == "2":
                rows = self._ctx.buyer_service.list_buyers()
                print(format_table(
                    ["ID", "Name", "Phone", "Email", "Address"],
                    [[b.buyer_id, b.buyer_name, b.phone, b.email, b.address] for b in rows],
                ))
            elif choice == "3":
                pending = self._ctx.auth_service.list_pending_users(user)
                print(format_table(
                    ["User ID", "Code", "Name", "Email", "Role", "Status"],
                    [[u.user_id, u.user_code, u.full_name, u.email, u.user_role, u.account_status] for u in pending],
                ))
            elif choice == "4":
                uid = int(input("User ID to approve: "))
                phone = input("Phone (to create linked Farmer/Buyer record, optional): ").strip() or None
                addr = input("Address (optional): ").strip() or None
                updated = self._ctx.auth_service.approve_user(user, uid, phone=phone, address=addr)
                print(f"Approved {updated.user_code} ({updated.user_role}).")
            elif choice == "5":
                oid = int(input("Order ID: "))
                status = input("New Status (Confirmed/Dispatched/Delivered/Cancelled): ").strip()
                updated = self._ctx.order_service.transition_order_status(user, oid, status)
                print(f"Order {oid} transitioned to {updated.order_status}.")
            elif choice == "6":
                rows = self._ctx.delivery_service.list_deliveries()
                print(format_table(
                    ["Delivery", "Order", "Address", "Status", "Cost"],
                    [[d.delivery_id, d.order_id, d.delivery_address, d.delivery_status, d.transport_cost] for d in rows],
                ))

    def _reports_menu(self) -> None:
        while True:
            print("\n--- ENTERPRISE REPORTS (R1-R3) ---")
            print("1. R1 - Farmer Revenue & Sales Performance")
            print("2. R2 - Batch Inventory & Expiry Risk")
            print("3. R3 - Top Produce Demand Ranking")
            print("0. Back")
            choice = input("Choice: ").strip()
            if choice == "0":
                return
            if choice == "1":
                print("\nR1 - Farmer Revenue & Sales Performance:")
                print(format_r1_farmer_sales(self._ctx.report_service.get_r1_farmer_sales()))
            elif choice == "2":
                print("\nR2 - Batch Inventory & Expiry Risk:")
                print(format_r2_inventory_risk(self._ctx.report_service.get_r2_batch_inventory_risk()))
            elif choice == "3":
                print("\nR3 - Top Produce Demand Ranking:")
                print(format_r3_produce_demand(self._ctx.report_service.get_r3_top_produce_demand()))

    def _ai_menu(self, user: AppUser) -> None:
        while True:
            print("\n--- AI FRESHNESS & PRICE INTELLIGENCE ---")
            print("1. Predict Batch Freshness (from SQL telemetry)")
            print("2. Manual Freshness Prediction")
            print("3. Generate Dynamic Price Recommendation")
            print("4. List Price Recommendations")
            print("0. Back")
            choice = input("Choice: ").strip()
            if choice == "0":
                return
            if choice == "1":
                bid = int(input("Harvest Batch ID: "))
                res = self._ctx.freshness_service.predict_batch(user, bid)
                print(f"\nBatch {bid} ({res['produce_name']}): {res['predicted_remaining_shelf_life_days']} days left -> {res['freshness_status']}")
            elif choice == "2":
                ptype = input("Produce Type (Tomato/Potato/Onion/Apple/Banana/Carrot): ").strip()
                age = int(input("Harvest Age (days): "))
                temp = float(input("Storage Temp (C): "))
                hum = float(input("Humidity (%): "))
                qual = float(input("Initial Quality (0-10): "))
                res = self._ctx.freshness_service.predict_manual(user, ptype, age, temp, hum, qual)
                print(f"\nPrediction: {res['predicted_remaining_shelf_life_days']} days left -> {res['freshness_status']}")
            elif choice == "3":
                pid = int(input("Produce ID: "))
                base = float(input("Base Price: "))
                rem = float(input("Remaining Shelf Life (days): "))
                rec = self._ctx.freshness_service.generate_price_recommendation(user, pid, base, rem)
                print(f"\nRecommended Price: {rec.recommended_price:.2f} | {rec.recommendation_reason}")
            elif choice == "4":
                recs = self._ctx.freshness_service.list_price_recommendations()
                print(format_table(
                    ["ID", "Produce", "Rec Price", "Model", "Reason"],
                    [[r.recommendation_id, r.produce_name or r.produce_id, r.recommended_price, r.model_version, r.recommendation_reason] for r in recs],
                ))

    def _audit_menu(self, user: AppUser) -> None:
        if user.user_role != ROLE_MARKET_ADMIN:
            print("Access denied: Market Admin role required to view audit logs.")
            return
        while True:
            print("\n--- MONGODB ACTIVITY AUDIT LOGS ---")
            print("1. View Recent Logs")
            print("2. Search by Record ID")
            print("3. Operation Counts ($group Aggregation)")
            print("0. Back")
            choice = input("Choice: ").strip()
            if choice == "0":
                return
            if choice == "1":
                print(format_activity_logs(self._ctx.activity_log_service.get_recent(limit=25)))
            elif choice == "2":
                rec_id = input("Record ID (e.g. ORD-2, BAT-1): ").strip()
                print(format_activity_logs(self._ctx.activity_log_service.search(record_id=rec_id)))
            elif choice == "3":
                print(format_operation_counts(self._ctx.activity_log_service.get_operation_counts()))
