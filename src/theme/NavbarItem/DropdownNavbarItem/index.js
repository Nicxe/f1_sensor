import {translate} from '@docusaurus/Translate';
import React from 'react';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import OriginalDropdown from '@theme-original/NavbarItem/DropdownNavbarItem';

export default function DropdownNavbarItem(props) {
  const {i18n: {currentLocale}} = useDocusaurusContext();
  if (currentLocale === 'en' || props.className !== 'navbar-channel-menu') {
    return <OriginalDropdown {...props}/>;
  }
  const stable = translate({id: "website.stableLabel", message: "Stable"});
  const label = typeof props.label === 'string' ? props.label.replace(/^Stable ·/, `${stable} ·`) : props.label;
  // New locales may only be available in the local preview.
  const items = currentLocale !== 'sv' ? props.items : props.items.map(item => ({
    ...item,
    href: /^https:\/\/Nicxe\.github\.io\/f1_sensor\/(beta\/)?$/.test(item.href || '') ? `${item.href}${currentLocale}/` : item.href,
  }));
  return <OriginalDropdown {...props} label={label} items={items}/>;
}
