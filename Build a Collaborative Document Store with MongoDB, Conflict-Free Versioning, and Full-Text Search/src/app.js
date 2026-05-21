const express = require('express');
const cors = require('cors');
const dotenv = require('dotenv');
const { connectDatabase } = require('./db/connection');
const { seedDatabase } = require('./scripts/seed');
const documentsRouter = require('./routes/documents');
const searchRouter = require('./routes/search');
const analyticsRouter = require('./routes/analytics');

dotenv.config();

const app = express();

app.use(cors());
app.use(express.json({ limit: '1mb' }));

app.get('/health', (req, res) => {
  res.json({ ok: true });
});

app.use('/api/documents', documentsRouter);
app.use('/api/search', searchRouter);
app.use('/api/analytics', analyticsRouter);

app.use((req, res) => {
  res.status(404).json({ success: false, error: 'Route not found' });
});

app.use((error, req, res, next) => {
  console.error(error);
  res.status(500).json({ success: false, error: 'Internal server error' });
});

async function start(port) {
  await connectDatabase();
  await seedDatabase();
  return new Promise((resolve) => {
    app.listen(port, () => {
      console.log(`API listening on port ${port}`);
      resolve();
    });
  });
}

module.exports = { app, start };
