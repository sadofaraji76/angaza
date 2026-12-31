import { useState } from 'react';
import { api } from '../api/client';

export default function ChatTranslation() {
  const [text, setText] = useState('');
  const [from, setFrom] = useState('sw');
  const [to, setTo] = useState('en');
  const [result, setResult] = useState('');

  const translate = async () => {
    if (!text.trim()) return;
    const res = await api.ai.translate({ text, from, to });
    setResult(res.translated);
  };

  return (
    <section style={{ marginTop: 20, padding: 15, border: '1px solid #1a7f37', borderRadius: 8, background: '#f9fefb' }}>
      <h2>🌐 Chat Translation (Live Bridge)</h2>
      <div style={{ display: 'flex', gap: 8, marginBottom: 8 }}>
        <select value={from} onChange={(e) => setFrom(e.target.value)} style={{ padding: 6 }}>
          <option value="sw">Kiswahili</option>
          <option value="en">English</option>
          <option value="zh">中文</option>
        </select>
        <span style={{ alignSelf: 'center' }}>→</span>
        <select value={to} onChange={(e) => setTo(e.target.value)} style={{ padding: 6 }}>
          <option value="en">English</option>
          <option value="sw">Kiswahili</option>
          <option value="zh">中文</option>
        </select>
      </div>
      <input
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Andika ujumbe..."
        style={{ width: '100%', padding: 8 }}
      />
      <button onClick={translate} style={{ marginTop: 8, padding: '8px 16px', background: '#1a7f37', color: '#fff', border: 'none', borderRadius: 6 }}>
        Tafsiri
      </button>
      {result && (
        <div style={{ marginTop: 10, padding: 10, background: '#e8f5e9', borderRadius: 6 }}>
          <strong>{to.toUpperCase()}:</strong> {result}
        </div>
      )}
    </section>
  );
}
