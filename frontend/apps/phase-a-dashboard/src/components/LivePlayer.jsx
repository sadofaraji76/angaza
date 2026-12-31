import { useState } from 'react';

const STREAM_DEMO = {
  hd: 'https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4',
  standard: 'https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ElephantsDream.mp4',
  low: 'https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerBlazes.mp4',
  audio: null,
};

const QUALITY_LABELS = {
  hd: 'HD (High Data)',
  standard: 'Standard',
  low: 'Low Data',
  audio: 'Audio-Only (Lite)',
};

export default function LivePlayer({ product, trust }) {
  const [quality, setQuality] = useState('standard');
  const [liteMode, setLiteMode] = useState(false);
  const [isPlaying, setIsPlaying] = useState(true);

  const currentQuality = liteMode ? 'audio' : quality;
  const videoSrc = STREAM_DEMO[currentQuality];

  return (
    <div style={{ border: '2px solid #1a7f37', borderRadius: 12, padding: 15, background: '#f0fdf4', marginBottom: 20 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10, flexWrap: 'wrap', gap: 8 }}>
        <div>
          <h2 style={{ margin: 0, display: 'inline' }}>🔴 LIVE — Duka la Demo </h2>
          {trust?.verified && (
            <span style={{ background: '#1a7f37', color: '#fff', fontSize: 12, padding: '3px 8px', borderRadius: 12, marginLeft: 8 }}>
              ✅ Verified Seller ({trust.trust_score}/100)
            </span>
          )}
        </div>
        <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 'bold', color: '#1a7f37' }}>
          <input
            type="checkbox"
            checked={liteMode}
            onChange={(e) => setLiteMode(e.target.checked)}
          />
          Angaza Lite Mode (DataSaver)
        </label>
      </div>

      <div style={{ background: '#000', borderRadius: 8, overflow: 'hidden', minHeight: 180, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff', position: 'relative' }}>
        {currentQuality === 'audio' ? (
          <div style={{ textAlign: 'center', padding: 20 }}>
            <div style={{ fontSize: 40 }}>🎧</div>
            <p><strong>Audio-First Mode</strong></p>
            <p style={{ fontSize: 13, color: '#ccc' }}>Video imezimwa kuhifadhi data. Bidhaa zinaendelea kuonekana chini.</p>
            {isPlaying && <p style={{ color: '#4ade80', fontSize: 12 }}>🔊 Sauti inaendelea...</p>}
          </div>
        ) : (
          <video
            key={videoSrc}
            src={videoSrc}
            autoPlay={isPlaying}
            loop
            muted
            playsInline
            style={{ width: '100%', maxHeight: 240, background: '#000' }}
          />
        )}

        <span style={{ position: 'absolute', top: 10, left: 10, background: '#dc2626', color: '#fff', padding: '4px 8px', borderRadius: 4, fontSize: 12, fontWeight: 'bold' }}>
          LIVE
        </span>
      </div>

      <div style={{ marginTop: 12, display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
        <button onClick={() => setIsPlaying(!isPlaying)} style={{ padding: '6px 12px' }}>
          {isPlaying ? '⏸ Pause' : '▶ Play'}
        </button>

        {!liteMode && (
          <select
            value={quality}
            onChange={(e) => setQuality(e.target.value)}
            style={{ padding: 6 }}
          >
            {Object.entries(QUALITY_LABELS)
              .filter(([k]) => k !== 'audio')
              .map(([k, label]) => (
                <option key={k} value={k}>{label}</option>
              ))}
          </select>
        )}
      </div>

      <p style={{ fontSize: 12, color: '#555', marginTop: 8 }}>
        Hali ya sasa: <strong>{QUALITY_LABELS[currentQuality]}</strong>
      </p>

      {product && (
        <div style={{ marginTop: 15, background: '#fff', border: '1px solid #ccc', borderRadius: 8, padding: 12 }}>
          <h3 style={{ margin: '0 0 6px' }}>📦 {product.name}</h3>
          <p style={{ margin: '4px 0' }}>Bei: <strong>TSh {product.price?.toLocaleString()}</strong></p>
          <p style={{ margin: '4px 0', fontSize: 13 }}>Hali ya Stock: <strong>{product.stock_status}</strong></p>
          <button style={{ marginTop: 8, padding: '8px 16px', background: '#1a7f37', color: '#fff', border: 'none', borderRadius: 6, fontWeight: 'bold' }}>
            Agiza Sasa (Buy)
          </button>
        </div>
      )}
    </div>
  );
}
