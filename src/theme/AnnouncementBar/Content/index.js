import {translate} from '@docusaurus/Translate';
import React from 'react';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import {useThemeConfig} from '@docusaurus/theme-common';
import OriginalContent from '@theme-original/AnnouncementBar/Content';
import styles from './styles.module.css';

export default function AnnouncementContent(props) {
  const {i18n: {currentLocale}} = useDocusaurusContext();
  const {announcementBar} = useThemeConfig();
  if (currentLocale === 'en') return <OriginalContent {...props}/>;
  const beta = announcementBar.id === 'beta-documentation';
  return <div {...props} className={`${styles.content} ${props.className || ''}`}>
    {beta
      ? translate({id: "website.betaNotice", message: "Beta documentation · Applies to the beta channel and may describe behavior not in the stable release."})
      : translate({id: "website.previewNotice", message: "Preview documentation · Includes changes awaiting a beta or stable release."})}{' '}
    <a href={`https://Nicxe.github.io/f1_sensor/${currentLocale === 'sv' ? 'sv/' : ''}`}>{translate({id: "website.viewStable", message: "View stable documentation"})}</a>.
  </div>;
}
