import React from 'react';
import {useDoc} from '@docusaurus/plugin-content-docs/client';
import DocPaginator from '@theme/DocPaginator';

// Only setup has a required reading order. Other pages link to related tasks.
const setup = ['installation', 'add-integration', 'first-dashboard']
  .map(id => `getting-started/${id}`);

export default function DocItemPaginator() {
  const {metadata} = useDoc();
  const index = setup.indexOf(metadata.id);
  if (index < 0) return null;
  return (
    <DocPaginator
      className="docusaurus-mt-lg"
      previous={index > 0 ? metadata.previous : undefined}
      next={index < setup.length - 1 ? metadata.next : undefined}
    />
  );
}
