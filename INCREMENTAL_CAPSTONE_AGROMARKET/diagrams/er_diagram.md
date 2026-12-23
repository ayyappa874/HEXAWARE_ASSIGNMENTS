# Entity-Relationship Diagram – AgroMarketDB

```mermaid
erDiagram
    Farmer ||--o{ Produce : lists
    Produce ||--o{ HarvestBatch : yields
    Produce ||--o{ PriceRecommendation : receives
    HarvestBatch ||--o| Inventory : tracks
    HarvestBatch ||--o{ Traceability : logs
    HarvestBatch ||--o{ OrderItem : fulfills
    Buyer ||--o{ Orders : places
    Orders ||--o{ OrderItem : contains
    Orders ||--o{ Delivery : ships_via
    Farmer ||--o| AppUser : links_to
    Buyer ||--o| AppUser : links_to

    Farmer {
        int farmer_id PK
        nvarchar farmer_name
        varchar phone UK
        nvarchar email
        nvarchar address
        datetime2 created_at
    }
    Buyer {
        int buyer_id PK
        nvarchar buyer_name
        varchar phone UK
        nvarchar email
        nvarchar address
        datetime2 created_at
    }
    Produce {
        int produce_id PK
        int farmer_id FK
        nvarchar produce_name
        nvarchar category
        nvarchar unit
        nvarchar description
    }
    HarvestBatch {
        int batch_id PK
        int produce_id FK
        date harvest_date
        decimal quantity
        decimal storage_temperature
        decimal humidity
        decimal initial_quality
        date expected_expiry_date
        nvarchar batch_status
    }
    Inventory {
        int inventory_id PK
        int batch_id FK
        decimal available_quantity
        decimal reserved_quantity
        datetime2 last_updated
    }
    Orders {
        int order_id PK
        int buyer_id FK
        datetime2 order_date
        decimal total_amount
        nvarchar order_status
    }
    OrderItem {
        int item_id PK
        int order_id FK
        int batch_id FK
        decimal quantity
        decimal unit_price
        decimal subtotal "Computed"
    }
    Delivery {
        int delivery_id PK
        int order_id FK
        nvarchar delivery_address
        nvarchar delivery_status
        datetime2 dispatch_date
        datetime2 delivered_date
        decimal transport_cost
    }
    Traceability {
        int trace_id PK
        int batch_id FK
        nvarchar event_type
        nvarchar event_description
        datetime2 event_timestamp
        nvarchar location
    }
    PriceRecommendation {
        int recommendation_id PK
        int produce_id FK
        decimal recommended_price
        datetime2 prediction_date
        nvarchar model_version
        nvarchar recommendation_reason
    }
    AppUser {
        int user_id PK
        nvarchar user_code UK
        nvarchar full_name
        nvarchar email UK
        nvarchar password_hash
        nvarchar user_role
        nvarchar account_status
        int linked_farmer_id FK
        int linked_buyer_id FK
    }
```
