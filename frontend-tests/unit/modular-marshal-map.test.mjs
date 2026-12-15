import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { mapModel, TrackMapState } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/map-data.js';

const { circuits } = JSON.parse(readFileSync(new URL('../fixtures/map-catalog-2026.json', import.meta.url)));
const original = circuits.find(record => record.circuit_key === '14').snapshot;
const module = { fields: ['track_map'], options: { show_marshal_flags: true } };
const report = { session_key: original.session.session_key, session_generation: 1, status: 'active', sectors: [[12, 'YELLOW', 3013, 3615], [13, 'DOUBLE YELLOW', 3615, 4402]] };
const frame = { ...original, marshal_flags: report };

for (const [name, season, circuit, last, start, end] of [
  ['sakhir', 2025, '63', 18, 9628, 184],
  ['las-vegas', 2026, '152', 21, 8432, 8869],
]) {
  test(name + ' requires the reviewed GP and geometry without annotation layers', () => {
    const file = new URL(`../fixtures/marshal-${name}-${season}.json`, import.meta.url);
    const gp = JSON.parse(readFileSync(file));
    const direct = { session_key: gp.session.session_key, session_generation: 1, season, circuit_key: circuit,
      geometry_fingerprint: gp.track.geometry_fingerprint, status: 'active', sectors: [[last, 'YELLOW', start, end]] };
    const replay = { ...gp, marshal_flags: direct };
    assert.equal(mapModel(replay, module).marshal.status, 'active');
    for (const patch of [
      { source: 'live' }, { replay_state: 'loading' }, { stale: true }, { annotations: original.annotations },
      ...[{ path: `${season}/Testing/` }, { start_date: `${season+1}-04-12` }, { meeting_key: 'other' },
        { circuit_key: '12' }, { session_key: 'other' }, { marshal_generation: 2 }].map(change => ({ session: { ...gp.session, ...change } })),
      ...[{ season: season+1 }, { circuit_key: '14' }, { geometry_fingerprint: null }, { session_generation: -1 }, { session_generation: 0 },
        { sectors: [[last + 1, 'YELLOW', start, end]] }].map(change => ({ marshal_flags: { ...direct, ...change } })),
      { track: { ...gp.track, circuit_key: '12' } },
      { track: { ...gp.track, geometry_fingerprint: 'other' }, marshal_flags: { ...direct, geometry_fingerprint: 'other' } },
    ]) assert.deepEqual(mapModel({ ...replay, ...patch }, module).marshal.sectors, []);
  });
}

for (const [circuit, count, start, end] of [
  ['2', 17, 164, 544], ['10', 20, 5898, 6932], ['65', 16, 9111, 9503],
  ['39', 17, 7726, 8288], ['23', 15, 8704, 9530], ['19', 16, 4807, 5558], ['144', 21, 8809, 9775],
  ['7', 21, 9971, 200], ['9', 20, 9581, 9935], ['150', 20, 177, 347],
]) {
  test('2026 marshal flags on ' + circuit + ' respect this layout and panel count', () => {
    const { snapshot } = circuits.find(record => record.circuit_key === circuit);
    const flags = { ...report, session_key: snapshot.session.session_key, sectors: [[count, 'YELLOW', start, end]] };
    const current = { ...snapshot, marshal_flags: flags };
    assert.equal(mapModel(current, module).marshal.sectors[0].sector, count);
    for (const patch of [
      { marshal_flags: { ...flags, sectors: [[count + 1, 'YELLOW', start, end]] } },
      { marshal_flags: { ...flags, session_generation: 2 } },
      { annotations: null }, { annotations: { ...snapshot.annotations, layers: [] } },
      { annotations: { ...snapshot.annotations, binding: { ...snapshot.annotations.binding, layout_key: 'other' } } },
      { session: { ...snapshot.session, path: '2025/GP' } },
    ]) assert.deepEqual(mapModel({ ...current, ...patch }, module).marshal.sectors, []);
  });
}

for (const circuit of ['4', '46', '70']) {
  test('sensor-only circuit ' + circuit + ' rejects spans even with a matching session', () => {
    const { snapshot } = circuits.find(record => record.circuit_key === circuit);
    const flags = { ...report, session_key: snapshot.session.session_key };
    const overlay = mapModel({ ...snapshot, marshal_flags: flags }, module).marshal;
    assert.deepEqual(overlay, { status: 'unsupported', sectors: [] });
  });
}

test('only an opted-in map bound to a complete replay can draw local flags', () => {
  assert.equal(mapModel(frame, { fields: ['track_map'], options: {} }).marshal, null);
  const overlay = mapModel(frame, module).marshal;
  assert.deepEqual(overlay.sectors.map(item => [item.sector, item.double]), [[12, false], [13, true]]);
  for (const patch of [
    { source: 'live' }, { stale: true }, { replay_state: 'loading' }, { replay_state: 'idle' },
    { entry_id: 'other' }, { session: { ...original.session, path: '2027/GP' } },
    { track: { ...original.track, geometry_fingerprint: 'changed' } },
    { track: { ...original.track, points: [null, ...original.track.points.slice(1)] } },
    { annotations: null }, { marshal_flags: null },
    ...[{ session_key: 'other' }, { session_generation: 2 }, { status: 'clear' }, { sectors: [] },
      { sectors: [report.sectors[0], report.sectors[0]] }, { sectors: [[12, 'YELLOW', 10, 10001]] },
      { sectors: [[12, 'GREEN', 10, 50]] }].map(change => ({ marshal_flags: { ...report, ...change } })),
  ]) {
    const model = mapModel({ ...frame, ...patch }, module);
    assert.deepEqual(model.marshal.sectors, []);
    assert.ok(['unknown', 'unsupported'].includes(model.marshal.status));
    assert.ok(model.points);
  }
});

test('a position patch keeps flags but seeking and a generation change withdraw them', () => {
  const state = new TrackMapState(frame.entry_id);
  const header = { entry_id: frame.entry_id, protocol_version: 2, geometry_revision: 1 };
  const full = sequence => state.accept({ ...header, sequence, type: 'snapshot', snapshot: frame });
  const patch = (sequence, change) => state.accept({ ...header, sequence, type: 'delta', base_sequence: sequence - 1, changes: {}, removed: [], patch: change });
  full(1);
  patch(2, { generated_at: '2026-11-06T16:09:48Z' });
  assert.equal(mapModel(state.snapshot, module).marshal.status, 'active');
  patch(3, { replay_state: 'seeking' });
  patch(4, { replay_state: 'paused', annotations: frame.annotations });
  assert.equal(mapModel(state.snapshot, module).marshal.status, 'unknown');
  full(5);
  patch(6, { annotations: { ...frame.annotations, binding: { ...frame.annotations.binding, session_generation: 2 } } });
  assert.equal(mapModel(state.snapshot, module).marshal.status, 'unknown');
  full(7);
  patch(8, { status: 'stale' });
  patch(9, { status: 'active' });
  assert.equal(mapModel(state.snapshot, module).marshal.status, 'unknown');
});
