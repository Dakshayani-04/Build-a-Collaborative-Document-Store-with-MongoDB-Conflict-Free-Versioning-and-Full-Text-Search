const { start } = require('./app');

const port = process.env.PORT || 3000;

start(port).catch((error) => {
  console.error('Failed to start server:', error);
  process.exit(1);
});
