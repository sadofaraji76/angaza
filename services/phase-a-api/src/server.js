const express = require('express');
const http = require('http');
const cors = require('cors');
const { Server } = require('socket.io');
const { initDb, query, run } = require('./db');

const app = express();
const server = http.createServer(app);
const io = new Server(server, { cors: { origin: '*' } });
const PORT = process.env.PORT || 3001;

app.use(cors());
app.use(express.json({ limit: '10mb' }));
app.set('io', io);

app.get('/health', (req, res) => {
  res.json({ status: 'ok', service: 'angaza-api', phase: 'A' });
});

app.use('/api/liveproof', require('./routes/liveproof'));
app.use('/api/ask-to-see', require('./routes/askToSee'));
app.use('/api/replay', require('./routes/replay'));
app.use('/api/inventory', require('./routes/inventory'));
app.use('/api/trust', require('./routes/trust'));
app.use('/api/ai', require('./routes/ai'));

io.on('connection', (socket) => {
  console.log('🔌 Client connected:', socket.id);
  socket.on('join_live', (liveId) => socket.join(liveId));
  socket.on('disconnect', () => {});
});

function seedIfEmpty() {
  const sellers = query('SELECT COUNT(*) as c FROM sellers');
  if ((sellers[0]?.c || 0) > 0) return;
  const sellerId = 'seller-demo-001';
  const productId = 'product-demo-001';
  run('INSERT OR REPLACE INTO sellers (id, name, phone, verified, trust_score) VALUES (?, ?, ?, ?, ?)',
    [sellerId, 'Duka la Demo', '+255700000000', 1, 80]);
  run('INSERT OR REPLACE INTO products (id, seller_id, name, price, currency, description, stock_status, stock_verified_at) VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)',
    [productId, sellerId, 'Samsung Galaxy A15', 450000, 'TZS', 'Smartphone 128GB', 'available']);
  run('INSERT OR REPLACE INTO products (id, seller_id, name, price, currency, description, stock_status, stock_verified_at) VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)',
    ['product-demo-002', sellerId, 'Viatu vya Nike Size 42', 120000, 'TZS', 'Original Nike', 'low']);
  console.log('✅ Demo data auto-seeded');
}

initDb().then(() => {
  seedIfEmpty();
  server.listen(PORT, '0.0.0.0', () => {
    console.log(`✅ Angaza API + Socket.IO running on http://0.0.0.0:${PORT}`);
  });
}).catch((err) => {
  console.error('❌ DB init failed:', err);
  process.exit(1);
});
