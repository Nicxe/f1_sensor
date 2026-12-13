import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';

import {
  buildCatalog,
  renderMarkdown,
  serializeCatalog,
} from '../scripts/build_modular_field_catalog.mjs';

test('generated modular field catalog matches every delivered module variant', async () => {
  const catalog = buildCatalog();
  assert.equal(catalog.module_count, 25);
  assert.ok(catalog.field_count > 100);
  assert.ok(catalog.sources.includes('analysis'));
  assert.ok(catalog.sources.includes('history/results'));
  assert.ok(catalog.sources.includes('track_map'));
  assert.ok(catalog.sources.includes('minisectors'));
  assert.ok(catalog.sources.includes('teammate_duels'));
  const teamFields = catalog.modules.find(item => item.id === 'team_statistics').variants[0].fields
    .filter(field => field.source !== 'history/pit_stops');
  assert.equal(teamFields.length, 46);
  assert.deepEqual([...new Set(teamFields.map(field => field.source))].sort(),
    ['constructor_standings', 'team_gp_stats', 'team_qualifying', 'team_sprint_stats']);
  assert.ok(teamFields.every(field => field.spoiler && field.sortable));
  const [json, markdown] = await Promise.all([
    readFile(new URL('../quality/modular-field-catalog.json', import.meta.url), 'utf8'),
    readFile(new URL('../quality/modular-field-catalog.md', import.meta.url), 'utf8'),
  ]);
  assert.equal(json, serializeCatalog(catalog));
  assert.equal(markdown, renderMarkdown(catalog));
});

test('team and teammate pit measures use the shared history source and protect race results', () => {
  const catalog = buildCatalog();
  for (const [module, prefix, count] of [['team_statistics', 'team_pit_', 14], ['teammate_duels', 'duel_pit_', 12]]) {
    const fields = catalog.modules.find(item => item.id === module).variants[0].fields;
    const stops = fields.filter(field => field.source === 'history/pit_stops');
    assert.equal(stops.length, count);
    assert.equal(new Set(stops.map(field => field.id)).size, count);
    for (const field of stops) {
      assert.ok(field.id.startsWith(prefix));
      assert.equal(field.spoiler, true);
      assert.deepEqual(field.identity, ['entry', 'season', 'round', 'constructor', 'driver']);
      assert.equal(field.sortable, module === 'team_statistics' && field.id !== 'team_pit_form');
    }
  }
});

test('content variants retain their distinct source and identity contracts', () => {
  const catalog = buildCatalog();
  const module = id => catalog.modules.find(item => item.id === id);
  const variant = (id, name) => module(id).variants.find(item => item.id === `content=${name}`);
  assert.equal(variant('weather', 'track_conditions').fields.find(field => field.id === 'temperature').source, 'track_weather');
  assert.equal(variant('weather', 'race_forecast').fields.find(field => field.id === 'temperature').source, 'weather');
  assert.equal(variant('archive', 'classification').fields.find(field => field.id === 'driver').source, 'history/results');
  assert.equal(variant('archive', 'lap_time').fields.find(field => field.id === 'lap_series').source, 'history/laps');
  assert.deepEqual(variant('incidents', 'track_limits_summary').fields.find(field => field.id === 'driver').identity, ['entry', 'session', 'driver']);
});
