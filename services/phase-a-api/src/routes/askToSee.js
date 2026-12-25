const express = require('express');
const { v4: uuidv4 } = require('uuid');
const { query, run } = require('../db');
const router = express.Router();

router.post('/', (req, res) => {
  const { live_id, product_id, requester_name, request_text } = req.body;
  if (!live_id || !request_text) return res.status(400).json({ error: 'live_id, request_text required' });
  const id = uuidv4();
  run('INSERT INTO ask_to_see (id, live_id, product_id, requester_name, request_text) VALUES (?, ?, ?, ?, ?)', [id, live_id, product_id || null, requester_name || 'anonymous', request_text]);
  const rows = query('SELECT * FROM ask_to_see WHERE id = ?', [id]);
  req.app.get('io').to(live_id).emit('ask_to_see:new', rows[0]);
  res.json({ id, status: 'pending' });
});

router.post('/:id/vote', (req, res) => {
  run('UPDATE ask_to_see SET votes = votes + 1 WHERE id = ?', [req.params.id]);
  const rows = query('SELECT * FROM ask_to_see WHERE id = ?', [req.params.id]);
  if (rows[0]) req.app.get('io').to(rows[0].live_id).emit('ask_to_see:voted', rows[0]);
  res.json(rows[0]);
});

router.get('/live/:live_id', (req, res) => {
  const rows = query("SELECT * FROM ask_to_see WHERE live_id = ? AND status = 'pending' ORDER BY votes DESC, created_at ASC LIMIT 20", [req.params.live_id]);
  res.json({ live_id: req.params.live_id, requests: rows });
});

router.patch('/:id/status', (req, res) => {
  const { status } = req.body;
  run('UPDATE ask_to_see SET status = ? WHERE id = ?', [status, req.params.id]);
  const rows = query('SELECT * FROM ask_to_see WHERE id = ?', [req.params.id]);
  if (rows[0]) req.app.get('io').to(rows[0].live_id).emit('ask_to_see:status', rows[0]);
  res.json({ id: req.params.id, status });
});

module.exports = router;
