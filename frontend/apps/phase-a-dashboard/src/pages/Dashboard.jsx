import { useState, useEffect } from 'react';
import { api } from '../api/client';
import { socket } from '../api/socket';
import LivePlayer from '../components/LivePlayer';
import AICoHost from '../components/AICoHost';
import ChatTranslation from '../components/ChatTranslation';

const SELLER_ID = 'seller-demo-001';
const PRODUCT_ID = 'product-demo-001';
const LIVE_ID = 'demo-live-001';

export default function Dashboard() {
  const [health, setHealth] = useState(null);
  const [trust, setTrust] = useState(null);
  const [requests, setRequests] = useState([]);
  const [chapters, setChapters] = useState([]);
  const [liveproofs, setLiveproofs] = useState([]);
  const [stock, setStock] = useState(null);
  const [newRequest, setNewRequest] = useState('');
  const [error, setError] = useState(null);

  const loadAll = async () => {
    setError(null);
    const results = await Promise.allSettled([
      api.health(),
      api.trust.get(SELLER_ID),
      api.askToSee.getByLive(LIVE_ID),
      api.replay.getByLive(LIVE_ID),
      api.liveproof.get(PRODUCT_ID),
      api.inventory.get(PRODUCT_ID),
    ]);
    const [h, t, r, c, lp, s] = results;
    if (h.status === 'fulfilled') setHealth(h.value);
    if (t.status === 'fulfilled') setTrust(t.value);
    if (r.status === 'fulfilled') setRequests(r.value.requests || []);
    if (c.status === 'fulfilled') setChapters(c.value.chapters || []);
    if (lp.status === 'fulfilled') setLiveproofs(lp.value.evidence || []);
    if (s.status === 'fulfilled') setStock(s.value);
    const failed = results.find((x) => x.status === 'rejected');
    if (failed) setError(failed.reason?.message || 'Some API calls failed');
  };

  useEffect(() => {
    loadAll();
    socket.emit('join_live', LIVE_ID);

    socket.on('ask_to_see:new', (row) => setRequests((prev) => [row, ...prev.filter((x) => x.id !== row.id)]));
    socket.on('ask_to_see:voted', (row) => setRequests((prev) => prev.map((x) => (x.id === row.id ? row : x))));
    socket.on('inventory:updated', (row) => { if (row.id === PRODUCT_ID) setStock(row); });
    socket.on('liveproof:requested', (row) => { if (row.product_id === PRODUCT_ID) setLiveproofs((prev) => [row, ...prev.filter((x) => x.id !== row.id)]); });
    socket.on('liveproof:verified', (row) => { if (row.product_id === PRODUCT_ID) setLiveproofs((prev) => prev.map((x) => (x.id === row.id ? row : x))); });

    return () => {
      socket.off('ask_to_see:new');
      socket.off('ask_to_see:voted');
      socket.off('inventory:updated');
      socket.off('liveproof:requested');
      socket.off('liveproof:verified');
    };
  }, []);

  const submitAsk = async () => {
    if (!newRequest.trim()) return;
    await api.askToSee.create({ live_id: LIVE_ID, request_text: newRequest, requester_name: 'Mteja' });
    setNewRequest('');
  };
  const voteAsk = async (id) => { await api.askToSee.vote(id); };
  const updateStock = async (status) => { await api.inventory.update(PRODUCT_ID, { stock_status: status }); };
  const addChapter = async () => {
    await api.replay.addChapter({
      live_id: LIVE_ID, product_id: PRODUCT_ID, title: 'Bidhaa Mpya',
      start_seconds: Math.floor(Math.random() * 100),
      end_seconds: Math.floor(Math.random() * 200) + 100, price_at_time: 450000,
    });
    loadAll();
  };

  return (
    <div style={{ padding: 20, fontFamily: 'system-ui', maxWidth: 900, margin: '0 auto' }}>
      <h1>ANGAZA — Phase B Dashboard</h1>
      {error && <p style={{ color: 'red' }}>❌ Error: {error}</p>}
      {stock && <LivePlayer product={stock} trust={trust} />}
      {stock && <AICoHost product={stock} />}
      <ChatTranslation />

      {health && (
        <div style={{ background: '#e8f5e9', padding: 10, borderRadius: 8, marginTop: 20 }}>
          ✅ Backend: {health.service} — Phase {health.phase}
        </div>
      )}

      {trust && (
        <section style={{ marginTop: 20, padding: 15, border: '1px solid #ccc', borderRadius: 8 }}>
          <h2>Trust Score</h2>
          <p><strong>{trust.name}</strong> — Alama: <strong>{trust.trust_score}/100</strong></p>
          <pre style={{ background: '#f5f5f5', padding: 10, borderRadius: 4 }}>{JSON.stringify(trust.breakdown, null, 2)}</pre>
        </section>
      )}

      {stock && (
        <section style={{ marginTop: 20, padding: 15, border: '1px solid #ccc', borderRadius: 8 }}>
          <h2>Inventory Truth</h2>
          <p><strong>{stock.name}</strong> — Hali: <strong>{stock.stock_status}</strong></p>
          <p>Ilithibitishwa: {stock.stock_verified_at}</p>
          <button onClick={() => updateStock('available')} style={{ marginRight: 5 }}>Available</button>
          <button onClick={() => updateStock('low')} style={{ marginRight: 5 }}>Low</button>
          <button onClick={() => updateStock('out')} style={{ marginRight: 5 }}>Out</button>
          <button onClick={() => updateStock('unverified')}>Unverified</button>
        </section>
      )}

      <section style={{ marginTop: 20, padding: 15, border: '1px solid #ccc', borderRadius: 8 }}>
        <h2>Ask-to-See (Live: {LIVE_ID})</h2>
        <div style={{ display: 'flex', gap: 10, marginBottom: 10 }}>
          <input value={newRequest} onChange={(e) => setNewRequest(e.target.value)} placeholder="Onyesha bei / Geuza bidhaa..." style={{ flex: 1, padding: 8 }} />
          <button onClick={submitAsk} style={{ padding: '8px 16px' }}>Tuma</button>
        </div>
        {requests.length === 0 && <p>Hakuna maombi bado.</p>}
        <ul>
          {requests.map((r) => (
            <li key={r.id} style={{ marginBottom: 8 }}>
              <strong>{r.request_text}</strong> — {r.votes} votes
              <button onClick={() => voteAsk(r.id)} style={{ marginLeft: 10 }}>+1</button>
            </li>
          ))}
        </ul>
      </section>

      <section style={{ marginTop: 20, padding: 15, border: '1px solid #ccc', borderRadius: 8 }}>
        <h2>Live Replay 2.0</h2>
        <button onClick={addChapter} style={{ marginBottom: 10 }}>+ Ongeza Chapter</button>
        {chapters.length === 0 && <p>Hakuna chapters bado.</p>}
        <ul>
          {chapters.map((c) => (
            <li key={c.id}><strong>{c.title}</strong> — {c.start_seconds}s hadi {c.end_seconds}s (TSh {c.price_at_time})</li>
          ))}
        </ul>
      </section>

      <section style={{ marginTop: 20, padding: 15, border: '1px solid #ccc', borderRadius: 8 }}>
        <h2>LiveProof — Ushahidi wa Bidhaa</h2>
        {liveproofs.length === 0 && <p>Hakuna ushahidi bado.</p>}
        <ul>
          {liveproofs.map((lp) => (
            <li key={lp.id}><strong>{lp.evidence_type}</strong> — {lp.verified ? '✅ Verified' : '⏳ Pending'} ({lp.timestamp})</li>
          ))}
        </ul>
      </section>
    </div>
  );
}
