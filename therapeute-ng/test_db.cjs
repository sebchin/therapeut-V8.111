const { initializeDatabase } = require('./database.cjs');

console.log("Running database initialization test...");
initializeDatabase();
console.log("Database initialization script called.");