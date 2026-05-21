const express = require('express');
const Joi = require('joi');
const Document = require('../models/Document');
const { normalizeDocument, normalizeAuthor, buildRevisionSummary, slugFromTitle } = require('../utils/normalize');

const router = express.Router();

const createSchema = Joi.object({
  title: Joi.string().min(3).max(200).required(),
  content: Joi.string().min(1).required(),
  tags: Joi.array().items(Joi.string().trim().min(1)).default([]),
  authorName: Joi.string().allow('').required(),
  authorEmail: Joi.string().email().allow('').required()
});

const updateSchema = Joi.object({
  title: Joi.string().min(3).max(200).required(),
  content: Joi.string().min(1).required(),
  version: Joi.number().integer().min(1).required(),
  tags: Joi.array().items(Joi.string().trim().min(1)).optional(),
  authorName: Joi.string().allow('').optional(),
  authorEmail: Joi.string().email().allow('').optional()
});

function validate(schema) {
  return (req, res, next) => {
    const { error, value } = schema.validate(req.body, { abortEarly: false, stripUnknown: true });
    if (error) {
      return res.status(400).json({ success: false, error: error.details[0].message });
    }
    req.validatedBody = value;
    next();
  };
}

router.post('/', validate(createSchema), async (req, res, next) => {
  try {
    const { title, content, tags, authorName, authorEmail } = req.validatedBody;
    const author = normalizeAuthor({ id: null, name: authorName, email: authorEmail });
    const baseSlug = slugFromTitle(title);

    let slug = baseSlug;
    let counter = 1;
    while (await Document.exists({ slug })) {
      slug = slugFromTitle(title, `${counter}`);
      counter += 1;
    }

    const now = new Date();
    const createdDocument = await Document.create({
      slug,
      title,
      content,
      tags,
      version: 1,
      metadata: {
        author,
        createdAt: now,
        updatedAt: now,
        wordCount: String(content).trim().split(/\s+/).filter(Boolean).length
      },
      revision_history: []
    });

    return res.status(201).json(normalizeDocument(createdDocument));
  } catch (error) {
    next(error);
  }
});

router.get('/:slug', async (req, res, next) => {
  try {
    const document = await Document.findOne({ slug: req.params.slug }).lean();

    if (!document) {
      return res.status(404).json({ success: false, error: 'Document not found' });
    }

    return res.json(normalizeDocument(document));
  } catch (error) {
    next(error);
  }
});

router.delete('/:slug', async (req, res, next) => {
  try {
    const result = await Document.deleteOne({ slug: req.params.slug });
    if (result.deletedCount === 0) {
      return res.status(404).json({ success: false, error: 'Document not found' });
    }
    return res.status(204).send();
  } catch (error) {
    next(error);
  }
});

router.put('/:slug', validate(updateSchema), async (req, res, next) => {
  try {
    const existingDocument = await Document.findOne({ slug: req.params.slug });

    if (!existingDocument) {
      return res.status(404).json({ success: false, error: 'Document not found' });
    }

    const { title, content, version, tags, authorName, authorEmail } = req.validatedBody;
    const author = authorName || authorEmail
      ? normalizeAuthor({
          id: existingDocument.metadata?.author?.id ?? null,
          name: authorName ?? existingDocument.metadata?.author?.name ?? null,
          email: authorEmail ?? existingDocument.metadata?.author?.email ?? null
        })
      : normalizeAuthor(existingDocument.metadata?.author);

    const updatePayload = {
      title,
      content,
      tags: Array.isArray(tags) ? tags : existingDocument.tags,
      'metadata.author': author,
      'metadata.updatedAt': new Date(),
      'metadata.wordCount': String(content).trim().split(/\s+/).filter(Boolean).length
    };

    const revisionSummary = buildRevisionSummary(existingDocument, req.validatedBody);

    const updatedDocument = await Document.findOneAndUpdate(
      { slug: req.params.slug, version },
      {
        $set: updatePayload,
        $inc: { version: 1 },
        $push: {
          revision_history: {
            $each: [
              {
                version: version + 1,
                updatedAt: new Date(),
                authorId: author.id,
                contentDiff: revisionSummary
              }
            ],
            $slice: -20
          }
        }
      },
      { new: true }
    ).lean();

    if (!updatedDocument) {
      const latestDocument = await Document.findOne({ slug: req.params.slug }).lean();
      if (!latestDocument) {
        return res.status(404).json({ success: false, error: 'Document not found' });
      }

      return res.status(409).json({
        success: false,
        error: 'Document has been modified',
        document: normalizeDocument(latestDocument)
      });
    }

    return res.json(normalizeDocument(updatedDocument));
  } catch (error) {
    next(error);
  }
});

module.exports = router;
