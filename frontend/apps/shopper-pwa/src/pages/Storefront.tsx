import React from 'react';
import { useParams, Link } from 'react-router-dom';
import { useI18n } from '@angaza/shared/i18n';
import './storefront.css';

const DEMO_STORE = {
  name: 'Duka la Mama Asha',
  initials: 'MA',
  city: 'Kariakoo, Dar',
  since: 2018,
  rating: 4.9,
  customers: 234,
  quote: 'Nauza mafuta, sukari, na unga kwa bei ya jumla.',
  shelves: [
    { id: 'oil', name: 'Rafu ya Mafuta', count: 12, emoji: '🛢️', live: true },
    { id: 'sugar', name: 'Rafu ya Sukari', count: 8, emoji: '🍬' },
    { id: 'flour', name: 'Rafu ya Unga', count: 6, emoji: '🌾' },
    { id: 'staples', name: 'Vyakula vya Msingi', count: 14, emoji: '🍚' },
    { id: 'home', name: 'Bidhaa za Nyumbani', count: 9, emoji: '🧴' },
  ],
  product: { name: 'Mafuta ya Kupikia', price: 5000, discounted: true },
};

export default function Storefront() {
  const { storeId } = useParams();
  const { t } = useI18n();
  const s = DEMO_STORE;

  return (
    <div className="sf-page">
      <div className="sf-trustbar">
        <span>📍 {s.city}</span>
        <span>⚡ Inajibu haraka</span>
      </div>

      <header className="sf-header">
        <div className="sf-avatar">{s.initials}</div>
        <div className="sf-title-block">
          <h1>{s.name} <span className="sf-verified">✅</span></h1>
          <p className="sf-meta"><span className="sf-star">★ {s.rating}</span> ({s.customers} wateja) · Tangu {s.since}</p>
        </div>
        <Link to="/storefront" className="sf-icon-btn" aria-label="Rudi">←</Link>
      </header>

      <div className="sf-quote">“{s.quote}”</div>

      <section className="sf-hero">
        <div className="sf-hero-visual">
          <div className="sf-live-badge"><span className="sf-live-dot" /> Rafu ya Mafuta</div>
          <div className="sf-shelf-illustration" aria-hidden>🛢️ 🍾 🧴 🫙</div>
          <div className="sf-slide-dots"><span className="active" /><span /><span /><span /><span /></div>
        </div>
        <p className="sf-hero-hint">Gusa rafu kuchunguza bidhaa</p>
      </section>

      <section className="sf-section">
        <div className="sf-section-head">
          <h2>{t('store.shelves')}</h2>
          <span>{s.shelves.length} {t('store.shelvesCount')}</span>
        </div>
        <div className="sf-shelf-strip">
          {s.shelves.map((sh) => (
            <button key={sh.id} className={`sf-shelf-card ${sh.live ? 'is-active' : ''}`}>
              <div className="sf-shelf-icon">{sh.emoji}</div>
              <strong>{sh.name}</strong>
              <span className="sf-shelf-count">{sh.count} {t('store.items')}</span>
              {sh.live && <span className="sf-live-mini">● Live</span>}
            </button>
          ))}
        </div>
      </section>

      <section className="sf-section">
        <div className="sf-section-head">
          <h2>{t('store.featured')}</h2>
          <span>{t('store.now')}</span>
        </div>
        <article className="sf-product-card">
          <div className="sf-product-img">🛢️</div>
          <div className="sf-product-info">
            <h3>{s.product.name}</h3>
            <p className="sf-price">TZS {s.product.price.toLocaleString()}</p>
            {s.product.discounted && <span className="sf-badge-discount">▼ {t('store.discounted')}</span>}
            <span className="sf-stock">🔥 Wateja 12 wameinunua leo</span>
            <button className="sf-ask-btn">💬 {t('store.askPrice')}</button>
          </div>
        </article>
      </section>

      <section className="sf-section">
        <div className="sf-payment-card">
          <h3>💚 {t('store.payYourWay')}</h3>
          <div className="sf-payment-row"><span>Lipa Namba</span><span>123456</span></div>
          <div className="sf-payment-row tone-green"><span>M-Pesa</span><span>0712 345 678</span></div>
          <div className="sf-payment-row tone-gold"><span>Cash on pickup</span><span>Dukani</span></div>
          <p className="sf-note">Malipo yanakwenda kwa {s.name} moja kwa moja. Angaza haishikii malipo yako.</p>
        </div>
      </section>

      <div className="sf-sticky-cta">
        <button className="sf-cta-btn"><span>💬</span> {t('store.chatWith', { store: s.name })}</button>
        <p className="sf-cta-sub">⚡ Hujibu kwa wastani wa dakika 5</p>
      </div>

      <footer className="sf-footer">✳ <span>ANGAZA</span> · SEE THE SHELF · ORDER LIVE</footer>
    </div>
  );
}
