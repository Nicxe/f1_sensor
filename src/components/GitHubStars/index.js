import {translate} from '@docusaurus/Translate';
import React from 'react';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import {usePluginData} from '@docusaurus/useGlobalData';

export default function GitHubStars({mobile}) {
  const {i18n: {currentLocale}} = useDocusaurusContext();
  const {count, checkedAt} = usePluginData('f1-github-stars');
  const formatted = new Intl.NumberFormat(currentLocale, {notation: 'compact', maximumFractionDigits: 1}).format(count);
  return <a className={`${mobile ? 'menu__link' : 'navbar__item navbar__link'} f1-github-stars`} href="https://github.com/Nicxe/f1_sensor" title={`${translate({id: "website.githubStars", message: "GitHub stars"})} · ${count} · ${checkedAt.slice(0, 10)}`} aria-label={translate({id: "website.githubLabel", message: "F1 Sensor on GitHub · {count} stars"}, {count})}>
    <svg viewBox="0 0 24 24" width="19" height="19" fill="currentColor" aria-hidden="true"><path d="M12 .75a11.25 11.25 0 0 0-3.56 21.92c.56.1.77-.24.77-.54v-2.1c-3.13.68-3.79-1.33-3.79-1.33-.51-1.3-1.25-1.65-1.25-1.65-1.02-.7.08-.69.08-.69 1.13.08 1.73 1.16 1.73 1.16 1 1.72 2.64 1.22 3.28.93.1-.73.39-1.22.71-1.5-2.5-.28-5.13-1.25-5.13-5.56 0-1.23.44-2.23 1.16-3.02-.12-.28-.5-1.43.11-2.98 0 0 .95-.3 3.1 1.15a10.8 10.8 0 0 1 5.64 0c2.15-1.46 3.1-1.15 3.1-1.15.61 1.55.23 2.7.11 2.98.72.79 1.16 1.79 1.16 3.02 0 4.32-2.63 5.28-5.14 5.56.4.35.76 1.03.76 2.08v3.1c0 .3.2.65.78.54A11.25 11.25 0 0 0 12 .75Z" /></svg>
    <span className="f1-github-star" aria-hidden="true">★</span><span>{formatted}</span>
  </a>;
}
