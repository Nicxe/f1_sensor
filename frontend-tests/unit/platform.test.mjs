import test from 'node:test';
import assert from 'node:assert/strict';
import {readdirSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const root = new URL('../../custom_components/f1_sensor/www/f1-sensor-live-data-card/', import.meta.url);
const {normalizeF1Action, hasF1Action, dispatchF1CardAction} = await import(new URL('platform/actions.js', root));

test('every delivered JavaScript module has valid syntax', () => {
  const files = readdirSync(root, {recursive:true}).filter(p => p.endsWith('.js'));
  assert.ok(files.length > 1);
  for (const file of files) execFileSync(process.execPath, ['--check', fileURLToPath(new URL(file, root))], {stdio:'pipe'});
});
test('legacy services normalize to native HA actions', () => {
  const action = normalizeF1Action({action:'call-service', service:'light.toggle', data:{entity_id:'light.example'}});
  assert.equal(action.action,'perform-action');
  assert.equal(action.perform_action,'light.toggle');
});

test('saved modular cards open more-info for their configured entity', () => {
  const keys = ['entity', 'current_entity', 'session_entity', 'positions_entity',
    'drivers_entity', 'weather_entity', 'calendar_entity', 'results_entity'];
  for (const [index, key] of keys.entries()) {
    const host = new EventTarget();
    const entities = Object.fromEntries(keys.slice(index).map(name => [name, `sensor.custom_${name}`]));
    host.config = Object.freeze({ type: 'custom:f1-sensor-card', ...entities });
    let event;
    host.addEventListener('hass-action', received => { event = received; });
    assert.equal(hasF1Action(host, 'tap'), true, key);
    assert.equal(hasF1Action(host, 'hold'), false, key);
    assert.equal(dispatchF1CardAction(host, 'tap'), true, key);
    assert.equal(event.detail.config.entity, entities[key], key);
    assert.deepEqual(event.detail.config.tap_action, { action: 'more-info' });
    assert.equal(event.detail.action, 'tap');
  }
});

test('missing action targets and explicitly disabled taps do not dispatch', () => {
  for (const config of [{}, { session_entity: 'sensor.custom_session', tap_action: { action: 'none' } }]) {
    const host = Object.assign(new EventTarget(), { config });
    host.addEventListener('hass-action', () => assert.fail('Unexpected action'));
    assert.equal(hasF1Action(host, 'tap'), false);
    assert.equal(dispatchF1CardAction(host, 'tap'), false);
  }
});
