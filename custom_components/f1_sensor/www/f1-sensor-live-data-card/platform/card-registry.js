const cacheSuffix = new URL(import.meta.url).search;
const { translate } = await import(`../localization/index.js${cacheSuffix}`);

export function registerF1CardMetadata() {
  const cards = window.customCards ??= [];
  const type = 'f1-sensor-card';
  if (cards.some(card => card?.type === type)) return;
  cards.push({
    type,
    name: translate(navigator.language, 'card.modular.name'),
    description: translate(navigator.language, 'card.modular.description'),
    configurable: true,
    preview: true,
  });
}
