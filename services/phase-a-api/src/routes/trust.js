const express = require('express');
const { query } = require('../db');
const router = express.Router();

router.get('/:seller_id', (req, res) => {
  const sellers = query('SELECT * FROM sellers WHERE id = ?', [req.params.seller_id]);
  const seller = sellers[0];
  if (!seller) return res.status(404).json({ error: 'Seller not found' });
  const proofCount = (query('SELECT COUNT(*) as c FROM liveproof WHERE seller_id = ? AND verified = 1', [req.params.seller_id])[0] || {}).c || 0;
  const productCount = (query('SELECT COUNT(*) as c FROM products WHERE seller_id = ?', [req.params.seller_id])[0] || {}).c || 0;
  let score = 50;
  score += Math.min(30, proofCount * 10);
  if (seller.verified) score += 10;
  if (productCount > 0) score += 10;
  score = Math.min(100, score);
  res.json({
    seller_id: req.params.seller_id, name: seller.name, trust_score: score,
    breakdown: { base: 50, liveproof_bonus: Math.min(30, proofCount * 10), verified_bonus: seller.verified ? 10 : 0, products_bonus: productCount > 0 ? 10 : 0 },
    verified: !!seller.verified, proof_count: proofCount
  });
});

module.exports = router;
