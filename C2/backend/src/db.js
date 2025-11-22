import pg from 'pg';
import 'dotenv/config';

const { Pool } = pg;

// Check if DATABASE_URL is loaded
if (!process.env.DATABASE_URL) {
  console.error("ERROR: DATABASE_URL environment variable is not set.");
  process.exit(1); // Exit if the DB URL is missing
}

export const pool = new Pool({
  connectionString: process.env.DATABASE_URL,
  // Recommended settings for Neon:
  ssl: {
    rejectUnauthorized: false // Adjust if you have specific SSL cert requirements
  }
});

// Test connection
pool.connect((err, client, release) => {
  if (err) {
    return console.error('Error acquiring client', err.stack);
  }
  console.log('Successfully connected to Neon database!');
  client.release();
});

export default pool; // Export pool for querying