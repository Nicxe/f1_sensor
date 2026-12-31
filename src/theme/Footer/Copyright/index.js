import React from 'react';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import OriginalCopyright from '@theme-original/Footer/Copyright';

export default function Copyright(props) {
  const {siteConfig: {customFields: {copyrightYear}}} = useDocusaurusContext();
  return <OriginalCopyright {...props} copyright={props.copyright.replace('{year}', String(copyrightYear))}/>;
}
