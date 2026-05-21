const express = require('express');
const Document = require('../models/Document');

const router = express.Router();

router.get('/most-edited', async (req, res, next) => {
  try {
    const results = await Document.aggregate([
      {
        $project: {
          slug: 1,
          title: 1,
          editCount: { $size: { $ifNull: ['$revision_history', []] } }
        }
      },
      { $sort: { editCount: -1, slug: 1 } },
      { $limit: 10 }
    ]);

    return res.json(results);
  } catch (error) {
    next(error);
  }
});

router.get('/tag-cooccurrence', async (req, res, next) => {
  try {
    const documents = await Document.aggregate([
      {
        $project: {
          tags: { $ifNull: ['$tags', []] }
        }
      },
      {
        $match: {
          $expr: { $gte: [{ $size: '$tags' }, 2] }
        }
      }
    ]);

    const pairCounts = new Map();

    for (const document of documents) {
      const uniqueTags = [...new Set(document.tags)].sort();
      for (let i = 0; i < uniqueTags.length; i += 1) {
        for (let j = i + 1; j < uniqueTags.length; j += 1) {
          const pairKey = JSON.stringify([uniqueTags[i], uniqueTags[j]]);
          pairCounts.set(pairKey, (pairCounts.get(pairKey) || 0) + 1);
        }
      }
    }

    const results = [...pairCounts.entries()]
      .map(([pairKey, count]) => ({ tags: JSON.parse(pairKey), count }))
      .sort((left, right) => right.count - left.count || left.tags[0].localeCompare(right.tags[0]) || left.tags[1].localeCompare(right.tags[1]));

    return res.json(results);
  } catch (error) {
    next(error);
  }
});

module.exports = router;
