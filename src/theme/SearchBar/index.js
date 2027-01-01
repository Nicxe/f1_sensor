import {translate} from '@docusaurus/Translate';
import React, {useEffect, useRef, useState} from 'react';
import SearchBar from '@theme-original/SearchBar';
import Link from '@docusaurus/Link';
import {useLocation} from '@docusaurus/router';

export default function SearchPopup() {
  const dialog = useRef(null);
  const trigger = useRef(null);
  const [ready, setReady] = useState(false);
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const location = useLocation();
  useEffect(() => {setReady(true);}, []);
  useEffect(() => {setOpen(false);}, [location.pathname, location.search, location.hash]);
  useEffect(() => {
    if (open) {
      // The local search plugin translates the placeholder but hardcodes its aria-label.
      const input = dialog.current.querySelector('input');
      if (input?.placeholder) input.setAttribute('aria-label', input.placeholder);
      dialog.current.showModal();
      input?.focus();
    } else if (dialog.current.open) {dialog.current.close(); trigger.current?.focus();}
  }, [open]);
  useEffect(() => {
    const keydown = event => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault(); setOpen(value => !value);
      }
    };
    document.addEventListener('keydown', keydown);
    return () => document.removeEventListener('keydown', keydown);
  }, []);
  return <>
    <button ref={trigger} className="f1-search-trigger" type="button" disabled={!ready} onClick={() => setOpen(true)} aria-label={translate({id: "website.openSearch", message: "Open search"})} aria-haspopup="dialog" title={translate({id: "website.searchShortcut", message: "Search (⌘/Ctrl K)"})}>
      <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></svg>
    </button>
    <dialog ref={dialog} className="f1-search-dialog" aria-label={translate({id: "website.searchTitle", message: "Search F1 Sensor"})} onCancel={() => setOpen(false)} onClick={event => {if (event.target === event.currentTarget || event.target.closest('a[href]')) setOpen(false);}}>
      <div className="f1-search-panel">
        <div className="f1-search-top" onInput={event => setQuery(event.target.value || '')}>
          <SearchBar/>
          <button type="button" className="f1-search-close" onClick={() => setOpen(false)} aria-label={translate({id: "website.closeSearch", message: "Close search"})}>×</button>
        </div>
        {!query && <nav className="f1-search-shortcuts" aria-label={translate({id: "website.quickLinks", message: "Quick links"})}>
          <p>{translate({id: "website.quickLinks", message: "Quick links"})}</p>
          <Link to="/getting-started/installation">↓ {translate({id: "website.installLink", message: "Install F1 Sensor"})}</Link>
          <Link to="/documentation">{translate({id: "website.browseLink", message: "Browse documentation"})}</Link>
          <Link to="/cards/cards-overview">{translate({id: "website.dashboardLink", message: "Build your dashboard"})}</Link>
          <Link to="/help/overview">{translate({id: "website.helpLink", message: "Get help"})}</Link>
        </nav>}
        <div className="f1-search-footer">{translate({id: "website.searchFooter", message: "Search documentation · Esc to close"})}</div>
      </div>
    </dialog>
  </>;
}
