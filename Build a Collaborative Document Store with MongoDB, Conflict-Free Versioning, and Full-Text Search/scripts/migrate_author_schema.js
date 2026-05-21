const mongoose = require('mongoose');
const { connectDatabase } = require('../src/db/connection');
const Document = require('../src/models/Document');

async function migrateAuthorSchema() {
  await connectDatabase();

  const batchSize = 1000;
  let processed = 0;

  while (true) {
    const documents = await Document.find({ 'metadata.author': { $type: 'string' } })
      .limit(batchSize)
      .lean();

    if (documents.length === 0) {
      break;
    }

    const operations = documents.map((document) => ({
      updateOne: {
        filter: { _id: document._id },
        update: {
          $set: {
            'metadata.author': {
              id: null,
              name: document.metadata.author,
              email: null
            }
          }
        }
      }
    }));

    const result = await Document.bulkWrite(operations, { ordered: false });
    processed += documents.length;
    console.log(`Migrated ${documents.length} documents in this batch. Total processed: ${processed}`);
    console.log(`Bulk result: matched=${result.matchedCount || 0}, modified=${result.modifiedCount || 0}`);
  }

  console.log(`Author schema migration completed. Total processed: ${processed}`);
}

if (require.main === module) {
  migrateAuthorSchema()
    .then(() => mongoose.connection.close())
    .catch(async (error) => {
      console.error('Migration failed:', error);
      await mongoose.connection.close();
      process.exit(1);
    });
}

module.exports = { migrateAuthorSchema };
