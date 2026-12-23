# Application, Order Lifecycle & Transaction Workflows

## 1. Order Lifecycle State Machine

```mermaid
stateDiagram-v2
    [*] --> Pending : Buyer creates order
    Pending --> Confirmed : Admin confirms
    Pending --> Dispatched : Admin dispatches
    Pending --> Cancelled : Cancels & releases reserved stock
    Confirmed --> Dispatched : Admin dispatches
    Confirmed --> Cancelled : Cancels & releases reserved stock
    Dispatched --> Delivered : Deducts reserved stock permanently
    Delivered --> [*]
    Cancelled --> [*]
```

## 2. Atomic Stock Reservation (`SERIALIZABLE` Transaction)

```mermaid
sequenceDiagram
    actor Buyer
    participant OS as OrderService
    participant DB as SQLServerConnectionManager
    participant SQL as SQL Server (AgroMarketDB)
    participant Mongo as MongoDB (AgroMarketAuditDB)

    Buyer->>OS: add_order_item(actor, order_id, batch_id, qty, unit_price)
    OS->>DB: BEGIN SERIALIZABLE TRANSACTION
    DB->>SQL: SELECT Inventory WITH (UPDLOCK, HOLDLOCK)
    alt Insufficient stock
        SQL-->>DB: available_quantity < qty
        DB->>SQL: ROLLBACK TRANSACTION
        OS-->>Buyer: Raise InsufficientInventoryException
    else Sufficient stock
        SQL-->>DB: UPDATE Inventory (available -= qty, reserved += qty)
        DB->>SQL: INSERT OrderItem (computed subtotal)
        DB->>SQL: UPDATE Orders (total_amount += subtotal)
        DB->>SQL: COMMIT TRANSACTION
        OS->>Mongo: insert_one(ORDER_ITEM_ADDED, UTC BSON)
        OS-->>Buyer: Return created OrderItem
    end
```
