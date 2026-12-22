import React from 'react';
import { Link } from 'react-router-dom';
import { useI18n } from '@angaza/shared/i18n';
import { LanguageSwitch } from '../components/LanguageSwitch';
import './homefront.css';

export default function Homefront() {
  const { t } = useI18n();
  return (
    <div className="hf-page">
      <header className="hf-header">
        <div className="hf-brand"><span className="hf-logo">✳</span><strong>ANGAZA</strong></div>
        <div className="hf-header-actions">
          <LanguageSwitch />
          <span className="hf-loc">🌍 Dar</span>
        </div>
      </header>

      <div className="hf-search">
        <span>🔍</span>
        <input placeholder={t('search.placeholderHome')} />
      </div>

      <section className="hf-live-banner">
        <div className="hf-live-badge"><span className="hf-pulse" /> {t('home.liveNow')}: 18 {t('home.storesLive')}</div>
        <h1>{t('home.heroTitle')}</h1>
        <p>{t('home.heroSub')}</p>
        <Link to="/storefront?market=tz" className="hf-live-cta" style={{ textDecoration: 'none', display: 'inline-block' }}>
          {t('home.enterLive')} →
        </Link>
      </section>

      <section className="hf-section">
        <h2>{t('home.chooseMarket')}</h2>
        <div className="hf-market-grid">
          <Link className="hf-market-card tone-green" to="/storefront?market=tz">
            <span className="hf-flag">🇹🇿</span>
            <h3>Tanzania Live</h3>
            <p>Kariakoo · Mwenge · Kinondoni</p>
            <div className="hf-market-foot"><span>47 {t('home.stores')}</span><span>{t('home.enterTanzania')} →</span></div>
          </Link>
          <Link className="hf-market-card tone-blue" to="/storefront?market=cn">
            <span className="hf-flag">🇨🇳</span>
            <h3>China Wholesale</h3>
            <p>Guangzhou · Yiwu · Shenzhen</p>
            <div className="hf-market-foot"><span>18 {t('home.stores')}</span><span>{t('home.enterChina')} →</span></div>
          </Link>
        </div>
      </section>

      <nav className="hf-bottom-nav">
        <Link to="/" className="active">🏠 {t('nav.home')}</Link>
        <Link to="/storefront?market=tz">🛍️ {t('nav.discover')}</Link>
        <Link to="/storefront?market=tz">📺 {t('nav.live')}</Link>
        <Link to="/">❤️ {t('nav.favorites')}</Link>
        <Link to="/">👤 {t('nav.account')}</Link>
      </nav>
    </div>
  );
}
