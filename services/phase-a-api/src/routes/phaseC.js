const express = require('express');
const { v4: uuidv4 } = require('uuid');
const { query, run } = require('../db');
const router = express.Router();

// 1. Cross-Border Live Bridge
// Omba makadirio ya usafirishaji China -> Tanzania
router.post('/cross-border/quote', (req, res) => {
  const { product_id, price_cny, weight_kg = 1, exchange_rate = 370 } = req.body;
  if (!product_id || !price_cny) return res.status(400).json({ error: 'product_id and price_cny required' });

  // Makadirio rahisi ya usafirishaji (mfano: TSh 15,000 kwa kilo)
  const shipping_estimate_tzs = Math.round(weight_kg * 15000);
  const price_tzs = Math.round(price_cny * exchange_rate);
  const id = uuidv4();
  const assumptions = `Exchange rate 1 CNY = ${exchange_rate} TZS; Shipping rate ~15,000 TZS/kg for air freight CN->TZ.`;

  run(`INSERT INTO cross_border_shipping (id, product_id, price_cny, exchange_rate, shipping_estimate_tzs, assumptions)
       VALUES (?, ?, ?, ?, ?, ?)`,
    [id, product_id, price_cny, exchange_rate, shipping_estimate_tzs, assumptions]);

  res.json({
    id,
    product_id,
    price_cny,
    price_tzs,
    shipping_estimate_tzs,
    total_estimate_tzs: price_tzs + shipping_estimate_tzs,
    assumptions
  });
});

router.get('/cross-border/:product_id', (req, res) => {
  const rows = query('SELECT * FROM cross_border_shipping WHERE product_id = ? ORDER BY created_at DESC', [req.params.product_id]);
  res.json({ product_id: req.params.product_id, quotes: rows });
});

// 2. Global Live Shopping Rooms
router.post('/rooms', (req, res) => {
  const { live_id, title, host_seller_id } = req.body;
  if (!live_id) return res.status(400).json({ error: 'live_id required' });
  const id = uuidv4();
  run('INSERT INTO global_rooms (id, live_id, title, host_seller_id) VALUES (?, ?, ?, ?)',
    [id, live_id, title || 'Global Live Room', host_seller_id || null]);
  res.json({ id, live_id, title });
});

router.get('/rooms/:live_id', (req, res) => {
  const rows = query('SELECT * FROM global_rooms WHERE live_id = ?', [req.params.live_id]);
  res.json({ live_id: req.params.live_id, rooms: rows });
});

router.post('/rooms/:id/join', (req, res) => {
  const { participant_name, language } = req.body;
  const rows = query('SELECT participants FROM global_rooms WHERE id = ?', [req.params.id]);
  if (!rows[0]) return res.status(404).json({ error: 'Room not found' });
  let participants = [];
  try { participants = JSON.parse(rows[0].participants || '[]'); } catch {}
  participants.push({ name: participant_name || 'Guest', language: language || 'sw', joined_at: new Date().toISOString() });
  run('UPDATE global_rooms SET participants = ? WHERE id = ?', [JSON.stringify(participants), req.params.id]);
  res.json({ id: req.params.id, participants_count: participants.length });
});

// 3. Co-Seller & Creator Network
router.post('/co-seller', (req, res) => {
  const { seller_id, creator_name, commission_rate = 10 } = req.body;
  if (!seller_id || !creator_name) return res.status(400).json({ error: 'seller_id and creator_name required' });
  const id = uuidv4();
  run('INSERT INTO co_sellers (id, seller_id, creator_name, commission_rate) VALUES (?, ?, ?, ?)',
    [id, seller_id, creator_name, commission_rate]);
  res.json({ id, seller_id, creator_name, commission_rate });
});

router.get('/co-seller/:seller_id', (req, res) => {
  const rows = query('SELECT * FROM co_sellers WHERE seller_id = ?', [req.params.seller_id]);
  res.json({ seller_id: req.params.seller_id, co_sellers: rows });
});

router.post('/co-seller/:id/sale', (req, res) => {
  const { amount, product_id } = req.body;
  if (!amount) return res.status(400).json({ error: 'amount required' });
  const rows = query('SELECT total_sales, products_referred FROM co_sellers WHERE id = ?', [req.params.id]);
  if (!rows[0]) return res.status(404).json({ error: 'Co-seller not found' });
  const newTotal = (rows[0].total_sales || 0) + Number(amount);
  let products = [];
  try { products = JSON.parse(rows[0].products_referred || '[]'); } catch {}
  if (product_id) products.push(product_id);
  run('UPDATE co_sellers SET total_sales = ?, products_referred = ? WHERE id = ?', [newTotal, JSON.stringify(products), req.params.id]);
  res.json({ id: req.params.id, total_sales: newTotal });
});

module.exports = router;

// ============================================
// 4. SMART DISCOVERY
// ============================================
// AI inapendekeza bidhaa/live kulingana na nia ya mteja
router.post('/discovery/recommend', (req, res) => {
  const { query, budget_max, preferred_categories = [], language = 'sw' } = req.body;
  if (!query && !preferred_categories.length) {
    return res.status(400).json({ error: 'query or preferred_categories required' });
  }

  // Pata bidhaa zote kutoka database
  const allProducts = query('SELECT * FROM products WHERE stock_status != ?', ['out']);

  // Scoring rahisi (kama AI haipo): tafuta maneno kwenye jina/maelezo
  const q = (query || '').toLowerCase();
  let scored = allProducts.map((p) => {
    let score = 0;
    const name = (p.name || '').toLowerCase();
    const desc = (p.description || '').toLowerCase();

    if (q && (name.includes(q) || desc.includes(q))) score += 50;
    if (budget_max && p.price <= budget_max) score += 20;
    if (budget_max && p.price > budget_max) score -= 10;
    if (preferred_categories.includes(p.category)) score += 15;
    if (p.stock_status === 'available') score += 5;
    return { product: p, score };
  });

  scored = scored.filter((x) => x.score > 0).sort((a, b) => b.score - a.score).slice(0, 5);

  // Kama hakuna match, rudisha bidhaa za available kwa bei nafuu
  if (scored.length === 0) {
    scored = allProducts
      .filter((p) => p.stock_status === 'available')
      .sort((a, b) => a.price - b.price)
      .slice(0, 3)
      .map((p) => ({ product: p, score: 1 }));
  }

  res.json({
    query,
    budget_max: budget_max || null,
    language,
    recommendations: scored.map((x) => ({
      id: x.product.id,
      name: x.product.name,
      price: x.product.price,
      currency: x.product.currency,
      stock_status: x.product.stock_status,
      seller_id: x.product.seller_id,
      match_score: x.score,
    })),
    source: 'smart_discovery_fallback',
  });
});

// ============================================
// 5. VIRTUAL WALK-IN
// ============================================
// Mteja anaomba kuonyeshwa bidhaa dukani (live appointment)
router.post('/walkin/request', (req, res) => {
  const { seller_id, product_id, customer_name, message, preferred_time } = req.body;
  if (!seller_id || !message) {
    return res.status(400).json({ error: 'seller_id and message required' });
  }

  // Unda chumba cha walk-in (kama global room)
  const id = uuidv4();
  const walkInData = {
    id,
    seller_id,
    product_id: product_id || null,
    customer_name: customer_name || 'Mteja',
    message,
    preferred_time: preferred_time || new Date().toISOString(),
    status: 'pending',
    created_at: new Date().toISOString(),
  };

  run('INSERT INTO global_rooms (id, live_id, title, host_seller_id, participants) VALUES (?, ?, ?, ?, ?)',
    [id, 'walkin-' + id, 'Virtual Walk-In: ' + message.slice(0, 40), seller_id, JSON.stringify([walkInData])]);

  // Tuma event kwa seller (kama yuko live au kwenye socket)
  req.app.get('io').emit('walkin:requested', walkInData);

  res.json({ id, status: 'pending', message: 'Ombi lako limefikia muuzaji. Atakujibu hivi karibuni.' });
});

// Seller anajibu walk-in (kukubali/kukataa)
router.patch('/walkin/:id/respond', (req, res) => {
  const { status } = req.body;
  if (!['accepted', 'declined'].includes(status)) {
    return res.status(400).json({ error: 'status must be accepted or declined' });
  }
  // Sasisha participants kwenye global_rooms (kwa urahisi)
  const rows = query('SELECT participants FROM global_rooms WHERE id = ?', [req.params.id]);
  if (!rows[0]) return res.status(404).json({ error: 'Walk-in request not found' });
  let participants = [];
  try { participants = JSON.parse(rows[0].participants || '[]'); } catch {}
  if (participants[0]) participants[0].status = status;
  run('UPDATE global_rooms SET participants = ? WHERE id = ?', [JSON.stringify(participants), req.params.id]);
  req.app.get('io').emit('walkin:responded', { id: req.params.id, status });
  res.json({ id: req.params.id, status });
});

// ============================================
// 6. GLOBAL ROOMS LIST (Kwa ajili ya mteja kuchagua)
// ============================================
router.get('/global-rooms', (req, res) => {
  const rows = query('SELECT * FROM global_rooms ORDER BY created_at DESC LIMIT 20');
  res.json({ rooms: rows });
});
