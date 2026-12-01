// DAY 09 – SET 02: INSURANCE PREMIUM PROCESSING
// Creates a MongoDB view containing unresolved customer complaints.
// Prerequisite collection: customer_communications

db.createView(
  "unresolved_complaints",
  "customer_communications",
  [
    {
      $match: {
        ComplaintStatus: "Unresolved"
      }
    },
    {
      $project: {
        _id: 1,
        CustomerID: 1,
        Message: 1,
        ComplaintStatus: 1,
        CommunicationDate: 1
      }
    }
  ]
);

// Display the view
db.unresolved_complaints.find();
