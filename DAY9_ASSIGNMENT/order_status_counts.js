// DAY 09 – SET 01: RETAIL ORDER FULFILMENT
// Creates a MongoDB view showing the number of orders per status.
// Prerequisite collection: orders

db.createView(
  "order_status_counts",
  "orders",
  [
    {
      $group: {
        _id: "$OrderStatus",
        TotalOrders: { $sum: 1 }
      }
    },
    {
      $project: {
        _id: 0,
        OrderStatus: "$_id",
        TotalOrders: 1
      }
    }
  ]
);

// Display the view
db.order_status_counts.find();
