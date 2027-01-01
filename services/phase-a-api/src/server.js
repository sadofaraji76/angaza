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

// 1. Route ya mzizi '/' (Inatatua kosa la 404 Not Found kwenye Render)
app.get('/', (req, res) => {
  res.status(200).json({
    service: 'angaza-api',
    status: 'running',
    phase: 'A-B-C',
    health: '/health',
    api: {
      liveproof: '/api/liveproof',
      askToSee: '/api/ask-to-see',
      replay: '/api/replay',
      inventory: '/api/inventory',
      trust: '/api/trust',
      ai: '/api/ai',
      phaseC: '/api/phase-c'
    }
  });
});

// Maduka yaliyo live sasa
app.get('/api/lives', (req, res) => {
  const lives = [...io.sockets.sockets.values()].filter(s => s.data.isHost && s.data.liveId).map(s => s.data.liveId);
  res.json({ lives: [...new Set(lives)] });
});

// 2. Health check route
app.get('/health', (req, res) => {
  res.json({ status: 'ok', service: 'angaza-api', phase: 'A-B-C' });
});

// 3. API routes (Nimeondoa mstari wa pili wa phase-c uliorudiwa)
app.use('/api/liveproof', require('./routes/liveproof'));
app.use('/api/ask-to-see', require('./routes/askToSee'));
app.use('/api/replay', require('./routes/replay'));
app.use('/api/inventory', require('./routes/inventory'));
app.use('/api/trust', require('./routes/trust'));
app.use('/api/ai', require('./routes/ai'));
app.use('/api/phase-c', require('./routes/phaseC'));

// 4. WebRTC Signaling Events
io.on('connection', (socket) => {
  console.log('🔌 Client connected:', socket.id);

  // Muuzaji anaanza live (host)
  socket.on('live:start', ({ liveId }) => {
    socket.join(liveId);
    socket.data.liveId = liveId;
    socket.data.isHost = true;
    console.log(`📺 Host started live: ${liveId}`);
    io.to(liveId).emit('live:started', { liveId, hostId: socket.id });
  });

  // Mteja anajiunga (viewer)
  socket.on('live:join', ({ liveId }) => {
    socket.join(liveId);
    socket.data.liveId = liveId;
    socket.data.isHost = false;
    console.log(`👤 Viewer joined: ${liveId} (${socket.id})`);
    socket.to(liveId).emit('viewer:joined', { viewerId: socket.id });
    io.to(liveId).emit('live:viewerCount', {
      count: io.sockets.adapter.rooms.get(liveId)?.size || 0
    });
  });

  // WebRTC Signaling: Offer (host -> viewer)
  socket.on('webrtc:offer', ({ liveId, offer, to }) => {
    if (to) {
      io.to(to).emit('webrtc:offer', { offer, from: socket.id });
    } else {
      socket.to(liveId).emit('webrtc:offer', { offer, from: socket.id });
    }
  });

  // WebRTC Signaling: Answer (viewer -> host)
  socket.on('webrtc:answer', ({ answer, to }) => {
    io.to(to).emit('webrtc:answer', { answer, from: socket.id });
  });

  // WebRTC Signaling: ICE Candidate
  socket.on('webrtc:ice', ({ candidate, to }) => {
    io.to(to).emit('webrtc:ice', { candidate, from: socket.id });
  });

  // Live imekwisha
  socket.on('live:end', ({ liveId }) => {
    socket.data.isHost = false;
    io.to(liveId).emit('live:ended', { liveId });
    console.log(`⏹ Host ended live: ${liveId}`);
  });

  // Ask-to-See / live room
  socket.on('join_live', (liveId) => socket.join(liveId));

  socket.on('disconnect', () => {
    const liveId = socket.data.liveId;
    if (liveId) {
      socket.to(liveId).emit('viewer:left', { viewerId: socket.id });
      if (socket.data.isHost) {
        io.to(liveId).emit('live:ended', { liveId });
      }
    }
    console.log('🔌 Client disconnected:', socket.id);
  });
});

// 5. 404 handler kwa API routes zisizojulikana
app.use('/api', (req, res) => {
  res.status(404).json({
    error: 'API route not found',
    path: req.originalUrl
  });
});

// 6. Global error handler
app.use((err, req, res, next) => {
  console.error('❌ Server error:', err);
  res.status(500).json({
    error: 'Internal server error',
    message: err.message
  });
});

function seedIfEmpty() {
  const sellers = query('SELECT COUNT(*) as c FROM sellers');
  if ((sellers[0]?.c || 0) > 0) return;
  const sellerId = 'seller-demo-001';
  const productId = 'product-demo-001';
  run(
    'INSERT OR REPLACE INTO sellers (id, name, phone, verified, trust_score) VALUES (?, ?, ?, ?, ?)',
    [sellerId, 'Duka la Demo', '+255700000000', 1, 80]
  );
  run(
    'INSERT OR REPLACE INTO products (id, seller_id, name, price, currency, description, stock_status, stock_verified_at) VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)',
    [productId, sellerId, 'Samsung Galaxy A15', 450000, 'TZS', 'Smartphone 128GB', 'available']
  );
  run(
    'INSERT OR REPLACE INTO products (id, seller_id, name, price, currency, description, stock_status, stock_verified_at) VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)',
    ['product-demo-002', sellerId, 'Viatu vya Nike Size 42', 120000, 'TZS', 'Original Nike', 'low']
  );
  console.log('✅ Demo data auto-seeded');
}

initDb()
  .then(() => {
    seedIfEmpty();
    server.listen(PORT, '0.0.0.0', () => {
      console.log(`✅ Angaza API + Socket.IO + WebRTC signaling running on http://0.0.0.0:${PORT}`);
    });
  })
  .catch((err) => {
    console.error('❌ DB init failed:', err);
    process.exit(1);
  });
