const express = require('express');
const { query, run } = require('../db');
const router = express.Router();

router.patch('/:product_id', (req, res) => {
  const { stock_status } = req.body;
  if (!['available', 'low', 'out', 'unverified'].includes(stock_status)) return res.status(400).json({ error: 'Invalid stock_status' });
  run('UPDATE products SET stock_status = ?, stock_verified_at = CURRENT_TIMESTAMP WHERE id = ?', [stock_status, req.params.product_id]);
  const rows = query('SELECT id, name, price, currency, stock_status, stock_verified_at FROM products WHERE id = ?', [req.params.product_id]);
  if (rows[0]) req.app.get('io').emit('inventory:updated', rows[0]);
  res.json(rows[0]);
});

router.get('/:product_id', (req, res) => {
  const rows = query('SELECT id, name, price, currency, stock_status, stock_verified_at FROM products WHERE id = ?', [req.params.product_id]);
  if (!rows[0]) return res.status(404).json({ error: 'Product not found' });
  res.json(rows[0]);
});

module.exports = router;
