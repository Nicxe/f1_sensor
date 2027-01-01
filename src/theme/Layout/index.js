import React from 'react';
import {translate} from '@docusaurus/Translate';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import {useAlternatePageUtils} from '@docusaurus/theme-common/internal';
import OriginalLayout from '@theme-original/Layout';
import styles from './styles.module.css';

function TranslationNotice() {
  const {i18n: {currentLocale, defaultLocale}} = useDocusaurusContext();
  const {createUrl} = useAlternatePageUtils();
  if (currentLocale === defaultLocale) return null;
  // Only share the canonical page, never the reader's search or query parameters.
  const params = new URLSearchParams({
    template: 'translation.yml',
    language: currentLocale,
    page: createUrl({locale: currentLocale, fullyQualified: true}),
  });
  return (
    <div className={styles.notice} data-translation-notice>
      <span>{translate({id: 'website.translation.notice', message: 'AI translated this page from English. It may contain errors.'})}</span>
      <a href={createUrl({locale: defaultLocale, fullyQualified: false})}>
        {translate({id: 'website.translation.original', message: 'Read the English original'})}
      </a>
      <a href={`https://github.com/Nicxe/f1_sensor/issues/new?${params}`}>
        {translate({id: 'website.translation.report', message: 'Report a translation error'})}
      </a>
    </div>
  );
}

export default function Layout({children, ...props}) {
  return <OriginalLayout {...props}><TranslationNotice/>{children}</OriginalLayout>;
}
