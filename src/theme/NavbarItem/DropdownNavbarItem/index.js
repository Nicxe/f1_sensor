import React from 'react';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import OriginalDropdown from '@theme-original/NavbarItem/DropdownNavbarItem';

export default function DropdownNavbarItem(props) {
  const {i18n: {currentLocale}} = useDocusaurusContext();
  if (currentLocale !== 'sv' || props.className !== 'navbar-channel-menu') {
    return <OriginalDropdown {...props}/>;
  }
  const label = typeof props.label === 'string' ? props.label.replace(/^Stable ·/, 'Stabil ·') : props.label;
  const items = props.items.map(item => ({
    ...item,
    href: /^https:\/\/Nicxe\.github\.io\/f1_sensor\/(beta\/)?$/.test(item.href || '') ? `${item.href}sv/` : item.href,
  }));
  return <OriginalDropdown {...props} label={label} items={items}/>;
}
