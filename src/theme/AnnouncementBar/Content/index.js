import React from 'react';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import {useThemeConfig} from '@docusaurus/theme-common';
import OriginalContent from '@theme-original/AnnouncementBar/Content';
import styles from './styles.module.css';

export default function AnnouncementContent(props) {
  const {i18n: {currentLocale}} = useDocusaurusContext();
  const {announcementBar} = useThemeConfig();
  if (currentLocale !== 'sv') return <OriginalContent {...props}/>;
  const beta = announcementBar.id === 'beta-documentation';
  return <div {...props} className={`${styles.content} ${props.className || ''}`}>
    {beta
      ? 'Betadokumentation · Gäller betakanalen och kan beskriva funktioner som saknas i den stabila versionen. '
      : 'Förhandsversion av dokumentationen · Innehåller ändringar som väntar på en beta- eller stabil version. '}
    <a href="https://Nicxe.github.io/f1_sensor/sv/">Visa stabil dokumentation</a>.
  </div>;
}
