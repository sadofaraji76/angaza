import { useState } from 'react';
import { api } from '../api/client';

export default function AICoHost({ product }) {
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [loading, setLoading] = useState(false);
  const [source, setSource] = useState('');
  const [error, setError] = useState('');

  const ask = async () => {
    if (!question.trim()) return;
    setLoading(true);
    setAnswer('');
    setError('');
    setSource('');
    try {
      const res = await api.ai.coHost({
        question,
        product_name: product?.name,
        price: product?.price,
        stock_status: product?.stock_status,
        language: 'sw',
      });
      setAnswer(res.answer || '');
      setSource(res.source || '');
    } catch (e) {
      setError(e?.response?.data?.error || e?.message || 'Network error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <section style={{ marginTop: 20, padding: 15, border: '1px solid #1a7f37', borderRadius: 8, background: '#f9fefb' }}>
      <h2>🤖 Angaza AI Co-Host</h2>
      <p style={{ fontSize: 13, color: '#555' }}>Uliza swali kuhusu bidhaa hii — AI itakujibu mara moja.</p>
      <div style={{ display: 'flex', gap: 10 }}>
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Bei ni ngapi? Ipo stock?"
          style={{ flex: 1, padding: 8 }}
        />
        <button onClick={ask} disabled={loading} style={{ padding: '8px 16px', background: '#1a7f37', color: '#fff', border: 'none', borderRadius: 6 }}>
          {loading ? '...' : 'Uliza'}
        </button>
      </div>
      {answer && (
        <div style={{ marginTop: 12, padding: 10, background: '#e8f5e9', borderRadius: 6 }}>
          <strong>AI:</strong> {answer}
          <div style={{ fontSize: 11, color: '#666', marginTop: 4 }}>Chanzo: {source}</div>
        </div>
      )}
      {error && (
        <div style={{ marginTop: 12, padding: 10, background: '#fdecea', borderRadius: 6, color: '#b71c1c' }}>
          <strong>Kosa:</strong> {error}
        </div>
      )}
    </section>
  );
}
