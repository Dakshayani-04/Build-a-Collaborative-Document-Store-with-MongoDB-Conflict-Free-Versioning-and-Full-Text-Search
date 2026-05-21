const mongoose = require('mongoose');
const { config } = require('../config');

let connected = false;

async function connectDatabase() {
  if (connected && mongoose.connection.readyState === 1) {
    return mongoose.connection;
  }

  const connectionUri = config.mongoUri.includes('mongodb://') || config.mongoUri.includes('mongodb+srv://')
    ? config.mongoUri
    : `mongodb://${config.mongoUri}`;

  await mongoose.connect(connectionUri, {
    dbName: config.databaseName
  });

  connected = true;
  return mongoose.connection;
}

module.exports = { connectDatabase };
