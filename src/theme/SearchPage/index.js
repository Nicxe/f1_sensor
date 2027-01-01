import React, {useEffect} from 'react';
import {translate} from '@docusaurus/Translate';
import OriginalSearchPage from '@theme-original/SearchPage';

export default function SearchPage(props) {
  useEffect(() => {
    // The local search plugin hardcodes the accessible name on the results page.
    const input = document.querySelector('input[type="search"][name="q"]');
    input?.setAttribute('aria-label', translate({id: 'theme.SearchBar.label', message: 'Search'}));
  }, []);
  return <OriginalSearchPage {...props}/>;
}
