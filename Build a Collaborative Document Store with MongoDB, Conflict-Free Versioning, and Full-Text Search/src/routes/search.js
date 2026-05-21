const express = require('express');
const Document = require('../models/Document');
const { normalizeDocument } = require('../utils/normalize');

const router = express.Router();

router.get('/', async (req, res, next) => {
  try {
    const queryText = String(req.query.q || '').trim();
    if (!queryText) {
      return res.status(400).json({ success: false, error: 'Query parameter q is required' });
    }

    const tagList = String(req.query.tags || '')
      .split(',')
      .map((tag) => tag.trim())
      .filter(Boolean);

    const query = {
      $text: { $search: queryText }
    };

    if (tagList.length > 0) {
      query.tags = { $all: tagList };
    }

    const results = await Document.find(query, { score: { $meta: 'textScore' } })
      .sort({ score: { $meta: 'textScore' } })
      .lean();

    return res.json(results.map((document) => ({
      ...normalizeDocument(document),
      score: document.score
    })));
  } catch (error) {
    next(error);
  }
});

module.exports = router;
