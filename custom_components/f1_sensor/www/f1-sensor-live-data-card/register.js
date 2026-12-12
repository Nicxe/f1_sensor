const cacheKey = new URL(import.meta.url).searchParams.get('v');
const cacheSuffix = cacheKey ? `?v=${encodeURIComponent(cacheKey)}` : '';
const { registerF1CardMetadata } = await import(`./platform/card-registry.js${cacheSuffix}`);

registerF1CardMetadata();

// Resolve localization before card entrypoints import the catalog concurrently.
await import(`./modular/catalog.js${cacheSuffix}`);
await import(`./modular/card.js${cacheSuffix}`);
await import(`./modular/editor.js${cacheSuffix}`);
