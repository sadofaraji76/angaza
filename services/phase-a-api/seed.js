const { initDb, run } = require('./src/db');
(async () => {
  await initDb();
  const sellerId = 'seller-demo-001';
  const productId = 'product-demo-001';
  run('INSERT OR REPLACE INTO sellers (id, name, phone, verified, trust_score) VALUES (?, ?, ?, ?, ?)', [sellerId, 'Duka la Demo', '+255700000000', 1, 80]);
  run('INSERT OR REPLACE INTO products (id, seller_id, name, price, currency, description, stock_status, stock_verified_at) VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)', [productId, sellerId, 'Samsung Galaxy A15', 450000, 'TZS', 'Smartphone 128GB', 'available']);
  run('INSERT OR REPLACE INTO products (id, seller_id, name, price, currency, description, stock_status, stock_verified_at) VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)', ['product-demo-002', sellerId, 'Viatu vya Nike Size 42', 120000, 'TZS', 'Original Nike', 'low']);
  console.log('✅ Demo data seeded');
})();
