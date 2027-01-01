import {translate} from '@docusaurus/Translate';
import React from 'react';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import {useAlternatePageUtils} from '@docusaurus/theme-common/internal';
import {mergeSearchStrings, useHistorySelector} from '@docusaurus/theme-common';
import DropdownNavbarItem from '@theme/NavbarItem/DropdownNavbarItem';
import Flag from '@theme/Icon/Language';

export default function LocaleDropdown({mobile, queryString, dropdownItemsBefore = [], dropdownItemsAfter = [], ...props}) {
  const {i18n: {currentLocale, locales, localeConfigs}} = useDocusaurusContext();
  const alternate = useAlternatePageUtils();
  const search = useHistorySelector(history => history.location.search);
  const hash = useHistorySelector(history => history.location.hash);
  const names = {en: 'English', sv: 'Svenska'};
  const items = locales.map(locale => ({
    label: <span className="f1-language-option"><Flag locale={locale}/><span>{names[locale] || localeConfigs[locale].label}</span>{locale === currentLocale && <span className="f1-language-check" aria-hidden="true">✓</span>}</span>,
    lang: localeConfigs[locale].htmlLang,
    to: `pathname://${alternate.createUrl({locale, fullyQualified: false})}${mergeSearchStrings([search, queryString], 'append')}${hash}`,
    target: '_self', autoAddBaseUrl: false,
    'aria-current': locale === currentLocale ? 'true' : undefined,
    className: locale === currentLocale ? (mobile ? 'menu__link--active' : 'dropdown__link--active') : '',
  }));
  const languageLabel = translate({id: "website.languageMenu", message: "Language / Språk"});
  return <DropdownNavbarItem {...props} aria-label={languageLabel} mobile={mobile} label={<><Flag/><span>{currentLocale.toUpperCase()}</span></>} items={[...dropdownItemsBefore, ...items, ...dropdownItemsAfter]}/>;
}
