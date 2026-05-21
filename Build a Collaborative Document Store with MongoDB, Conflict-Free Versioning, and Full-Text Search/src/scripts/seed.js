const mongoose = require('mongoose');
const { connectDatabase } = require('../db/connection');
const Document = require('../models/Document');
const { normalizeAuthor, slugFromTitle } = require('../utils/normalize');

const TAG_POOL = ['mongodb', 'guide', 'api-design', 'search', 'wiki', 'collaboration', 'backend', 'versioning', 'database', 'document'];
const TOPICS = [
  { title: 'MongoDB Guide', keyword: 'mongo', tags: ['mongodb', 'guide', 'database'] },
  { title: 'Collaborative Editing', keyword: 'collaborative', tags: ['collaboration', 'versioning', 'backend'] },
  { title: 'Search Optimization', keyword: 'search', tags: ['search', 'api-design', 'backend'] },
  { title: 'Wiki Architecture', keyword: 'wiki', tags: ['wiki', 'mongodb', 'api-design'] }
];

function buildRevisionHistory(version) {
  const revisions = [];
  const historySize = Math.min(version - 1, 4);

  for (let index = 0; index < historySize; index += 1) {
    revisions.push({
      version: version - index,
      updatedAt: new Date(Date.now() - index * 3600 * 1000),
      authorId: `user-${index + 1}`,
      contentDiff: `Revision ${version - index - 1}`
    });
  }

  return revisions;
}

function createSeedDocument(index) {
  const topic = TOPICS[index % TOPICS.length];
  const isOldAuthorSchema = index % 10 === 0;
  const title = `${topic.title} ${index + 1}`;
  const tags = [...new Set([topic.tags[0], topic.tags[1], TAG_POOL[index % TAG_POOL.length]])];
  const author = isOldAuthorSchema
    ? `Legacy Author ${index + 1}`
    : normalizeAuthor({
        id: `user-${(index % 250) + 1}`,
        name: `Author ${index + 1}`,
        email: `author${index + 1}@example.com`
      });

  const version = (index % 6) + 1;
  const createdAt = new Date(Date.now() - index * 86400000);

  return {
    slug: `${slugFromTitle(title)}-${index + 1}`,
    title,
    content: `This document covers ${topic.keyword} workflows, collaborative editing, and backend patterns. ${topic.keyword} appears in this record for testing search and analytics.`,
    version,
    tags,
    metadata: {
      author,
      createdAt,
      updatedAt: new Date(),
      wordCount: 24
    },
    revision_history: buildRevisionHistory(version)
  };
}

async function seedDatabase() {
  await connectDatabase();
  await Document.init();

  const existingCount = await Document.countDocuments();
  if (existingCount > 0) {
    return;
  }

  const seedCount = 2000;
  const documents = Array.from({ length: seedCount }, (_, index) => createSeedDocument(index));
  await Document.insertMany(documents, { ordered: false });
}

if (require.main === module) {
  seedDatabase()
    .then(() => {
      console.log('Seed completed');
      return mongoose.connection.close();
    })
    .catch(async (error) => {
      console.error('Seed failed:', error);
      await mongoose.connection.close();
      process.exit(1);
    });
}

module.exports = { seedDatabase };
