const express = require('express');
const { v4: uuidv4 } = require('uuid');
const { query, run } = require('../db');
const router = express.Router();

router.post('/chapter', (req, res) => {
  const { live_id, product_id, title, start_seconds, end_seconds, price_at_time, video_url } = req.body;
  if (!live_id || !title || start_seconds === undefined || end_seconds === undefined) return res.status(400).json({ error: 'Required fields missing' });
  const id = uuidv4();
  run('INSERT INTO replay_chapters (id, live_id, product_id, title, start_seconds, end_seconds, price_at_time, video_url) VALUES (?, ?, ?, ?, ?, ?, ?, ?)', [id, live_id, product_id || null, title, start_seconds, end_seconds, price_at_time || null, video_url || null]);
  res.json({ id, title, start_seconds, end_seconds });
});

router.get('/live/:live_id', (req, res) => {
  const rows = query('SELECT * FROM replay_chapters WHERE live_id = ? ORDER BY start_seconds ASC', [req.params.live_id]);
  res.json({ live_id: req.params.live_id, chapters: rows });
});

module.exports = router;
