import React from 'react';
import { Link } from 'react-router-dom';
import { useI18n } from '@angaza/shared/i18n';
import { LanguageSwitch } from '../components/LanguageSwitch';
import Shops3D from '../components/Shops3D';
import './homefront.css';

export default function Homefront() {
  const { t } = useI18n();
  return (
    <div className="hf-page">
      {/* Header ya kijani */}
      <div className="hf-header-wrap">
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
      </div>

      {/* Hero Banner ya kijani na picha ya live */}
      <section className="hf-hero-banner">
        <div className="hf-live-badge"><span className="hf-pulse" /> {t('home.liveNow')}: 18 {t('home.storesLive')}</div>
        <div className="hf-hero-content">
          <h1>{t('home.heroTitle')}</h1>
          <p>{t('home.heroSub')}</p>
          <Link to="/storefront?market=tz" className="hf-live-cta">
            {t('home.enterLive')} →
          </Link>
        </div>
        {/* Sehemu ya picha ya simu (unaweza kuweka img halisi kama ipo) */}
        <div className="hf-hero-phone">📱</div>
      </section>

      <Shops3D />

      {/* Trust bar ya icons */}
      <div className="hf-trust-strip">
        <div className="hf-trust-item"><span>🛒</span><p>Bidhaa Bora</p></div>
        <div className="hf-trust-item"><span>✅</span><p>Wauzaji Waliothibitishwa</p></div>
        <div className="hf-trust-item"><span>🚚</span><p>Usafirishaji Salama</p></div>
        <div className="hf-trust-item"><span>🎧</span><p>Msaada wa Haraka</p></div>
      </div>

      {/* Chagua Soko Lako */}
      <section className="hf-section">
        <h2 className="hf-section-title">{t('home.chooseMarket')}</h2>
        <div className="hf-market-grid">
          <Link className="hf-market-card tone-green" to="/storefront?market=tz">
            <div className="hf-market-img tz-img"></div>
            <span className="hf-flag">🇹🇿</span>
            <h3>Tanzania Live</h3>
            <p>Kariakoo · Mwenge · Kinondoni</p>
            <div className="hf-market-foot"><span>47 {t('home.stores')}</span><span>{t('home.enterTanzania')} →</span></div>
          </Link>
          <Link className="hf-market-card tone-blue" to="/storefront?market=cn">
            <div className="hf-market-img cn-img"></div>
            <span className="hf-flag">🇨🇳</span>
            <h3>China Wholesale</h3>
            <p>Guangzhou · Yiwu · Shenzhen</p>
            <div className="hf-market-foot"><span>18 {t('home.stores')}</span><span>{t('home.enterChina')} →</span></div>
          </Link>
        </div>
      </section>

      {/* Bidhaa Zinazouzwa Sana */}
      <section className="hf-section">
        <div className="hf-section-head">
          <h2>Bidhaa Zinazouzwa Sana</h2>
          <span>Tazama Zote →</span>
        </div>
        <div className="hf-products-strip">
          <div className="hf-product-card"><div className="hf-prod-icon">🎧</div><strong>Vipokea Sauti</strong><span>Bluetooth</span><button>🛒</button></div>
          <div className="hf-product-card"><div className="hf-prod-icon">📱</div><strong>Simu Janja</strong><span>Brand Mpya</span><button>🛒</button></div>
          <div className="hf-product-card"><div className="hf-prod-icon">👟</div><strong>Viatu vya Michezo</strong><span>Original</span><button>🛒</button></div>
          <div className="hf-product-card"><div className="hf-prod-icon">⌚</div><strong>Saa za Mkono</strong><span>Classic</span><button>🛒</button></div>
        </div>
      </section>

      {/* Bottom Nav */}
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
