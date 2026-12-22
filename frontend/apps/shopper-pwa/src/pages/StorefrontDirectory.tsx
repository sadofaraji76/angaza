import React, { useMemo, useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { useSearchParams } from 'react-router-dom';
import { useI18n } from '@angaza/shared/i18n';
import './storefront-directory.css';

type Store = { id: string; initials: string; name: string; country: 'tz' | 'cn'; city: string; category: string; rating: number; viewers: number; isLive: boolean; wholesale?: boolean; tags: string[] };

const STORES: Store[] = [
  { id: 'ma', initials: 'MA', name: 'Mama Asha', country: 'tz', city: 'Kariakoo', category: 'Vyakula', rating: 4.9, viewers: 234, isLive: true, tags: ['mafuta', 'sukari', 'unga'] },
  { id: 'du', initials: 'DU', name: 'Duka la Ujenzi', country: 'tz', city: 'Mwenge', category: 'Ujenzi', rating: 4.7, viewers: 156, isLive: true, tags: ['saruji', 'matofali'] },
  { id: 'bz', initials: 'BZ', name: 'Boutique Zara', country: 'tz', city: 'Kinondoni', category: 'Boutique', rating: 4.8, viewers: 0, isLive: false, tags: ['nguo'] },
  { id: 'gz', initials: 'GZ', name: 'Guangzhou Textiles', country: 'cn', city: 'Guangzhou', category: 'Boutique', rating: 4.8, viewers: 512, isLive: true, wholesale: true, tags: ['nguo', 'jumla'] },
  { id: 'sz', initials: 'SZ', name: 'Shenzhen Electronics', country: 'cn', city: 'Shenzhen', category: 'Electronics', rating: 4.7, viewers: 320, isLive: true, wholesale: true, tags: ['simu'] }
];

export default function StorefrontDirectory() {
  const { t } = useI18n();
  const [params, setParams] = useSearchParams();
  const market = (params.get('market') === 'cn' ? 'cn' : 'tz') as 'tz' | 'cn';
  const [query, setQuery] = useState('');
  const [debounced, setDebounced] = useState('');
  const [liveOnly, setLiveOnly] = useState(false);

  useEffect(() => { const id = setTimeout(() => setDebounced(query.trim().toLowerCase()), 300); return () => clearTimeout(id); }, [query]);

  const list = useMemo(() =>
    STORES.filter(s => s.country === market)
      .filter(s => liveOnly ? s.isLive : true)
      .filter(s => !debounced ? true : [s.name, s.city, s.category, ...s.tags].join(' ').toLowerCase().includes(debounced)),
    [market, debounced, liveOnly]
  );
  const live = STORES.filter(s => s.country === market && s.isLive).length;
  const total = STORES.filter(s => s.country === market).length;

  return (
    <div className="sd-page">
      <header className="sd-header">
        <button className="sd-back" onClick={() => window.history.back()}>←</button>
        <h1>{market === 'tz' ? 'Maduka ya Tanzania' : 'Maduka ya China'}</h1>
        <div className="sd-market-toggle">
          <button className={market === 'tz' ? 'active' : ''} onClick={() => setParams({ market: 'tz' })}>🇹🇿</button>
          <button className={market === 'cn' ? 'active' : ''} onClick={() => setParams({ market: 'cn' })}>🇨🇳</button>
        </div>
      </header>
      <div className="sd-sticky">
        <div className="sd-search">
          <span>🔍</span>
          <input value={query} onChange={e => setQuery(e.target.value)} placeholder={t('search.placeholderStore')} />
          {query && <button className="sd-clear" onClick={() => setQuery('')}>✕</button>}
        </div>
        <div className="sd-chips">
          <button className={`sd-chip ${liveOnly ? 'active-live' : ''}`} onClick={() => setLiveOnly(v => !v)}>● {t('search.liveOnly')}</button>
        </div>
      </div>
      <div className="sd-meta"><span>{t('search.resultMeta', { total, live })}</span></div>
      <div className="sd-list">
        {list.length === 0 && <div className="sd-empty"><span>🔍</span><h3>{t('search.noResults')}</h3><button onClick={() => { setQuery(''); setLiveOnly(false); }}>{t('search.showAll')}</button></div>}
        {list.map(s => (
          <Link key={s.id} to={`/store/${s.id}`} className="sd-store-card">
            <div className={`sd-avatar ${s.country}`}>{s.initials}{s.isLive && <span className="sd-live-dot" />}</div>
            <div className="sd-store-info">
              <div className="sd-store-top"><strong>{s.name}</strong><span className="sd-rating">★ {s.rating}</span></div>
              <p className="sd-store-meta">📍 {s.city} · {s.category}{s.wholesale && <span className="sd-wholesale">Jumla</span>}</p>
              <div className="sd-store-foot">{s.isLive ? <span className="sd-live-text">👁 {s.viewers} live</span> : <span className="sd-offline">Offline</span>}<span className="sd-enter">Ingia →</span></div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
