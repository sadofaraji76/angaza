const initSqlJs = require('sql.js');
const fs = require('fs');
const path = require('path');

const dbPath = path.join(__dirname, '..', 'angaza.db');
let db = null;

async function initDb() {
  const SQL = await initSqlJs();
  let data = null;
  if (fs.existsSync(dbPath)) data = fs.readFileSync(dbPath);
  db = new SQL.Database(data);
  db.run(`
    CREATE TABLE IF NOT EXISTS sellers (
      id TEXT PRIMARY KEY, name TEXT NOT NULL, phone TEXT,
      verified INTEGER DEFAULT 0, trust_score INTEGER DEFAULT 50,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS products (
      id TEXT PRIMARY KEY, seller_id TEXT NOT NULL, name TEXT NOT NULL,
      price REAL NOT NULL, currency TEXT DEFAULT 'TZS', description TEXT,
      stock_status TEXT DEFAULT 'unverified', stock_verified_at DATETIME,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS liveproof (
      id TEXT PRIMARY KEY, product_id TEXT NOT NULL, seller_id TEXT NOT NULL,
      evidence_type TEXT NOT NULL, evidence_data TEXT, verified INTEGER DEFAULT 0,
      verified_by TEXT, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
      expires_at DATETIME
    );
    CREATE TABLE IF NOT EXISTS ask_to_see (
      id TEXT PRIMARY KEY, live_id TEXT NOT NULL, product_id TEXT,
      requester_name TEXT, request_text TEXT NOT NULL, votes INTEGER DEFAULT 0,
      status TEXT DEFAULT 'pending', created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS replay_chapters (
      id TEXT PRIMARY KEY, live_id TEXT NOT NULL, product_id TEXT,
      title TEXT NOT NULL, start_seconds INTEGER NOT NULL, end_seconds INTEGER NOT NULL,
      price_at_time REAL, video_url TEXT,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
  `);
  saveDb();
  console.log('✅ Database initialized:', dbPath);
}

function saveDb() {
  if (!db) return;
  fs.writeFileSync(dbPath, Buffer.from(db.export()));
}

function query(sql, params = []) {
  const stmt = db.prepare(sql);
  stmt.bind(params);
  const rows = [];
  while (stmt.step()) rows.push(stmt.getAsObject());
  stmt.free();
  return rows;
}

function run(sql, params = []) {
  db.run(sql, params);
  saveDb();
}

module.exports = { initDb, query, run, db: () => db };
