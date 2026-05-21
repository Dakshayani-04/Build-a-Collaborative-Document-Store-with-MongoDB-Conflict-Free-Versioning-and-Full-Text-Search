const dotenv = require('dotenv');

dotenv.config();

const config = {
  port: Number(process.env.PORT || 3000),
  mongoUri: process.env.MONGO_URI || 'mongodb://127.0.0.1:27017',
  databaseName: process.env.DATABASE_NAME || 'collaborative_wiki'
};

module.exports = { config };
