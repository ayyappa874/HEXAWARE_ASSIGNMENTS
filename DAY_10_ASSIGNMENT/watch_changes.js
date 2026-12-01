// DAY 10 - SET 1: MongoDB change stream for retail.products price changes.
// Run against a replica set or sharded cluster using mongosh.
// Example: mongosh "mongodb://localhost:27017/?replicaSet=rs0" watch_changes.js

const retail = db.getSiblingDB("retail");

// Enable pre/post images (MongoDB 6.0+) so the previous price may be available.
try {
    retail.runCommand({
        collMod: "products",
        changeStreamPreAndPostImages: { enabled: true }
    });
} catch (e) {
    print("collMod skipped: " + e.message);
}

const pipeline = [
    {
        $match: {
            $or: [
                { operationType: "replace" },
                { "updateDescription.updatedFields.price": { $exists: true } }
            ]
        }
    }
];

const cursor = retail.products.watch(pipeline, {
    fullDocument: "updateLookup",
    fullDocumentBeforeChange: "whenAvailable"
});

print("Watching retail.products for price changes ... Press Ctrl+C to stop.");

while (!cursor.isClosed()) {
    const ev = cursor.tryNext();
    if (ev === null) {
        sleep(500);
        continue;
    }

    const oldPrice = ev.fullDocumentBeforeChange
        ? ev.fullDocumentBeforeChange.price
        : "n/a";
    const newPrice = ev.fullDocument ? ev.fullDocument.price : "n/a";

    print(
        new Date().toISOString() +
        " | " + ev.operationType +
        " | sku=" + (ev.fullDocument ? ev.fullDocument.sku : ev.documentKey._id) +
        " | old=" + oldPrice + " -> new=" + newPrice
    );
}

/*
One-time demo in another mongosh window:
mongod --replSet rs0 --dbpath <path>
rs.initiate()
use retail
db.products.insertMany([
  { sku: "P1", name: "Pen", price: 10, cost: 5 },
  { sku: "P2", name: "Notebook", price: 35, cost: 20 }
])
db.products.updateOne({ sku: "P1" }, { $set: { price: 12 } })
db.products.updateMany({}, { $mul: { price: 1.1 } })

Change streams require a replica set or sharded cluster.
*/
