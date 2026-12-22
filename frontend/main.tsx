import React from 'react';
import ReactDOM from 'react-dom/client';
import { I18nProvider } from '../../../packages/shared/src/i18n';
import Homefront from './pages/Homefront';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <I18nProvider>
      <Homefront />
    </I18nProvider>
  </React.StrictMode>
);
