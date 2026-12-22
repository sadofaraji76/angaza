import React from 'react';
import { useI18n } from "@angaza/shared/i18n";
import './language-switch.css';
export function LanguageSwitch(){
  const {lang,setLang}=useI18n();
  return (<div className="lang-switch" role="group" aria-label="Language">
    <button className={lang==='sw'?'active':''} onClick={()=>setLang('sw')}>SW</button>
    <button className={lang==='en'?'active':''} onClick={()=>setLang('en')}>EN</button>
  </div>);
}
