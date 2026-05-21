const mongoose = require('mongoose');

const revisionSchema = new mongoose.Schema(
  {
    version: { type: Number, required: true },
    updatedAt: { type: Date, required: true },
    authorId: { type: String, default: null },
    contentDiff: { type: String, default: '' }
  },
  { _id: false }
);

const documentSchema = new mongoose.Schema(
  {
    slug: { type: String, required: true, unique: true, index: true },
    title: { type: String, required: true },
    content: { type: String, required: true },
    version: { type: Number, required: true, default: 1 },
    tags: { type: [String], default: [] },
    metadata: {
      author: { type: mongoose.Schema.Types.Mixed, default: null },
      createdAt: { type: Date, required: true, default: Date.now },
      updatedAt: { type: Date, required: true, default: Date.now },
      wordCount: { type: Number, default: 0 }
    },
    revision_history: { type: [revisionSchema], default: [] }
  },
  {
    timestamps: false,
    versionKey: false
  }
);

documentSchema.index({ title: 'text', content: 'text' });

documentSchema.pre('save', function setWordCount(next) {
  if (this.content) {
    this.metadata = this.metadata || {};
    this.metadata.wordCount = String(this.content).trim().split(/\s+/).filter(Boolean).length;
  }
  next();
});

const Document = mongoose.model('Document', documentSchema);

module.exports = Document;
