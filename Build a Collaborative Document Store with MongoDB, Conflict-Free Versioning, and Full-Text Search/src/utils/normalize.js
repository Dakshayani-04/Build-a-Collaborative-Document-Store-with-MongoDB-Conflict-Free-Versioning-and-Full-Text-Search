function normalizeAuthor(author) {
  if (!author) {
    return { id: null, name: null, email: null };
  }

  if (typeof author === 'string') {
    return { id: null, name: author, email: null };
  }

  return {
    id: author.id ?? null,
    name: author.name ?? null,
    email: author.email ?? null
  };
}

function normalizeDocument(document) {
  if (!document) {
    return null;
  }

  const plainDocument = typeof document.toObject === 'function' ? document.toObject() : { ...document };
  plainDocument.metadata = plainDocument.metadata || {};
  plainDocument.metadata.author = normalizeAuthor(plainDocument.metadata.author);
  return plainDocument;
}

function buildRevisionSummary(currentDocument, payload) {
  const changes = [];

  if (payload.title !== undefined && payload.title !== currentDocument.title) {
    changes.push('title');
  }

  if (payload.content !== undefined && payload.content !== currentDocument.content) {
    changes.push('content');
  }

  if (payload.tags !== undefined) {
    changes.push('tags');
  }

  if (payload.authorName || payload.authorEmail) {
    changes.push('author');
  }

  return changes.length ? `Updated ${changes.join(', ')}.` : 'Document updated.';
}

function slugFromTitle(title, suffix = '') {
  const slugify = require('slugify');
  const baseSlug = slugify(String(title), { lower: true, strict: true, trim: true });
  return suffix ? `${baseSlug}-${suffix}` : baseSlug;
}

module.exports = {
  normalizeAuthor,
  normalizeDocument,
  buildRevisionSummary,
  slugFromTitle
};
