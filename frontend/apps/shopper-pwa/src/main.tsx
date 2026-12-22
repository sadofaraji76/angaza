import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { I18nProvider } from '@angaza/shared/i18n';
import Homefront from './pages/Homefront';
import StorefrontDirectory from './pages/StorefrontDirectory';
import Storefront from './pages/Storefront';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <I18nProvider>
      <BrowserRouter basename="/angaza">
        <Routes>
          <Route path="/" element={<Homefront />} />
          <Route path="/storefront" element={<StorefrontDirectory />} />
          <Route path="/store/:storeId" element={<Storefront />} />
        </Routes>
      </BrowserRouter>
    </I18nProvider>
  </React.StrictMode>
);
