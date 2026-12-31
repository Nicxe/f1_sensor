import React, {useEffect} from 'react';
import {useLocation} from '@docusaurus/router';
import Link from '@docusaurus/Link';
import {cardsCatalog} from '@site/src/data/cardsCatalog';

// Keep old GitHub Pages fragment links useful even without JavaScript.
const targets = [
  ...cardsCatalog.filter(item => item.href.startsWith('/cards/') && item.href.includes('#')),
  {title: 'Next race between sessions', href: '/cards/weekend#next-race-between-sessions'},
  {title: 'Pit service', href: '/cards/comparisons#pit-service'},
  {title: 'Session timeline event focus', href: '/cards/lap-history#session-timeline-event-focus'},
];

export default function ModuleBookmarks() {
  const {hash} = useLocation();
  useEffect(() => {
    if (!hash) return;
    const match = targets.find(({href}) => href.endsWith(hash));
    if (!match) return;
    const link = document.getElementById(match.href.split('#')[1]);
    if (link) {
      const url = new URL(link.href);
      url.search = window.location.search;
      window.location.replace(url.href);
    }
  }, [hash]);

  return (
    <div className="module-bookmarks">
      {targets.map(({href, title}) => (
        <Link key={href} id={href.split('#')[1]} to={href}>Open the new guide for {title}</Link>
      ))}
    </div>
  );
}
