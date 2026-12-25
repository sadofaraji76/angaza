const express = require('express');
const { v4: uuidv4 } = require('uuid');
const { query, run } = require('../db');
const router = express.Router();

router.post('/request', (req, res) => {
  const { product_id, seller_id, evidence_type } = req.body;
  if (!product_id || !seller_id || !evidence_type) return res.status(400).json({ error: 'Required fields missing' });
  const id = uuidv4();
  const expiresAt = new Date(Date.now() + 7*24*60*60*1000).toISOString();
  run('INSERT INTO liveproof (id, product_id, seller_id, evidence_type, expires_at) VALUES (?, ?, ?, ?, ?)', [id, product_id, seller_id, evidence_type, expiresAt]);
  const rows = query('SELECT * FROM liveproof WHERE id = ?', [id]);
  req.app.get('io').emit('liveproof:requested', rows[0]);
  res.json({ id, status: 'pending', expires_at: expiresAt });
});

router.post('/submit', (req, res) => {
  const { liveproof_id, evidence_data, verified_by } = req.body;
  if (!liveproof_id || !evidence_data) return res.status(400).json({ error: 'Required fields missing' });
  run('UPDATE liveproof SET evidence_data = ?, verified = 1, verified_by = ?, timestamp = CURRENT_TIMESTAMP WHERE id = ?', [evidence_data, verified_by || 'seller', liveproof_id]);
  const rows = query('SELECT * FROM liveproof WHERE id = ?', [liveproof_id]);
  req.app.get('io').emit('liveproof:verified', rows[0]);
  res.json({ status: 'verified' });
});

router.get('/:product_id', (req, res) => {
  const rows = query('SELECT * FROM liveproof WHERE product_id = ? ORDER BY timestamp DESC', [req.params.product_id]);
  res.json({ product_id: req.params.product_id, evidence: rows });
});

module.exports = router;
