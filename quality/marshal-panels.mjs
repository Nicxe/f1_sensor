// Offline calibration. See marshal-flags.md for the two replay pilot files
// and the separate candidate check. This script never requests or installs data.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { trackProjection } from '../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/map-data.js';
import { displayTrack } from '../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/map-geometry.js';

function projectLights(track, source, key, count) {
  assert.equal(track.circuit_key, key);
  assert.equal(String(source.circuitKey), key);
  assert.deepEqual(track.points[0], track.points.at(-1));
  assert.ok(Number.isInteger(count) && count > 1);
  assert.deepEqual(source.marshalLights.map(item => item.number), Array.from({ length: count }, (_, i) => i + 1));
  const projection = trackProjection(track);
  const [ox, oy] = projection.project(0, 0), [ux, uy] = projection.project(1, 0);
  const scale = Math.hypot(ux - ox, uy - oy);
  const { segments } = displayTrack(projection.points, true);
  const starts = source.marshalLights.map(({ trackPosition }) => {
    assert.ok(Number.isFinite(trackPosition.x) && Number.isFinite(trackPosition.y));
    const [x, y] = projection.project(trackPosition.x, trackPosition.y);
    let total = 0, nearest = Infinity, at = 0;
    for (const [[ax, ay], [bx, by]] of segments) {
      const dx = bx - ax, dy = by - ay, length = Math.hypot(dx, dy);
      if (!length) continue;
      const t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (length * length)));
      const distance = Math.hypot(x - ax - t * dx, y - ay - t * dy);
      if (distance < nearest) {
        nearest = distance;
        at = total + t * length;
      }
      total += length;
    }
    // Same 500 raw coordinate unit ceiling as the reviewed 2026 baseline.
    assert.ok(nearest / scale < 500, 'Panel too far from the displayed track');
    return Math.round(at / total * 10000) % 10000;
  });
  const spans = starts.map((value, i) => (starts[(i + 1) % starts.length] - value + 10000) % 10000);
  assert.ok(spans.every(span => span > 0));
  assert.equal(spans.reduce((sum, span) => sum + span, 0), 10000);
  return starts;
}

const [, , directory, mode] = process.argv;
assert.ok(directory && (mode === undefined || mode === '--check-candidates'),
  'Usage: node quality/marshal-panels.mjs DIRECTORY [--check-candidates]');
const readSource = (key, season) => JSON.parse(readFileSync(join(directory, key + '-' + season + '.json')));
if (mode === '--check-candidates') {
  const tracks = JSON.parse(readFileSync(0, 'utf8'));
  const candidates = JSON.parse(readFileSync(new URL('./marshal-panel-candidates.json', import.meta.url)));
  assert.ok(candidates.length);
  const checked = new Set();
  for (const candidate of candidates) {
    const { circuit_key: key, season, panel_count: count } = candidate;
    const id = key + '-' + season;
    assert.equal(candidate.status, 'replay_pilot');
    assert.ok(!checked.has(id), 'Duplicate candidate ' + id);
    checked.add(id);
    const track = tracks[key];
    assert.ok(track && track.geometry_fingerprint, 'Missing geometry for ' + id);
    assert.equal(track.geometry_fingerprint, candidate.geometry_fingerprint, 'Changed geometry for ' + id);
    const source = readSource(key, season);
    assert.equal(source.year, candidate.coordinate_year, 'Changed coordinate year for ' + id);
    const starts = projectLights(track, source, key, count);
    assert.deepEqual(starts, candidate.starts, 'Recheck displayed distances for ' + id);
    console.log(id, count, 'panels checked');
  }
} else {
  const catalog = JSON.parse(readFileSync(new URL('../frontend-tests/fixtures/map-catalog-2026.json', import.meta.url)));
  for (const key of ['61', '14']) {
    const { track } = catalog.circuits.find(item => item.circuit_key === key).snapshot;
    const starts = projectLights(track, readSource(key, 2026), key, 16);
    console.log(key, track.geometry_fingerprint, JSON.stringify(starts));
  }
}
