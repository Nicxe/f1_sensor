import React from 'react';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
export default function LanguageIcon({locale}) {
  const {i18n: {currentLocale}} = useDocusaurusContext();
  return <svg className="f1-language-flag" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
    {(locale || currentLocale) === 'sv' ? <><path fill="#006aa7" d="M0 0h24v24H0z"/><path fill="#fecc00" d="M7 0h4v24H7zM0 10h24v4H0z"/></> : <><path fill="#012169" d="M0 0h24v24H0z"/><path stroke="#fff" strokeWidth="6" d="m0 0 24 24M24 0 0 24"/><path stroke="#c8102e" strokeWidth="2" d="m0 0 24 24M24 0 0 24"/><path stroke="#fff" strokeWidth="8" d="M12 0v24M0 12h24"/><path stroke="#c8102e" strokeWidth="4" d="M12 0v24M0 12h24"/></>}
  </svg>;
}
