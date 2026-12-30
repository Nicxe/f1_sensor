const suffix = new URL(import.meta.url).searchParams.get('v');
const { CARD_TYPE, VERSION, MODULES, PRESETS, defaultFields } = await import(`./catalog.js${suffix ? `?v=${encodeURIComponent(suffix)}` : ''}`);

export class ConfigurationError extends Error {
  constructor(path, reason) { super(`${path}: ${reason}`); this.name = 'ConfigurationError'; this.path = path; }
}
const fail = (path, reason) => { throw new ConfigurationError(path, reason); };
const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);

// Preserve extension keys without retaining mutable input references or executable values.
export function copyConfig(value, path = 'config', depth = 0) {
  if (depth > 40) fail(path, 'nesting is too deep');
  if (value === null || typeof value === 'string' || typeof value === 'boolean') return value;
  if (typeof value === 'number' && Number.isFinite(value)) return value;
  if (Array.isArray(value)) return value.map((item, index) => copyConfig(item, `${path}.${index}`, depth + 1));
  if (!plain(value) || ![Object.prototype, null].includes(Object.getPrototypeOf(value))) fail(path, 'expected a JSON value');
  const result = {};
  for (const [key, item] of Object.entries(value)) {
    if (['__proto__', 'constructor', 'prototype'].includes(key)) fail(`${path}.${key}`, 'reserved property');
    result[key] = copyConfig(item, `${path}.${key}`, depth + 1);
  }
  return result;
}
const object = (value, path) => { if (!plain(value)) fail(path, 'expected an object'); return value; };
const text = (value, path) => { if (typeof value !== 'string') fail(path, 'expected text'); return value; };
const choice = (value, values, path) => { if (!values.includes(value)) fail(path, `choose ${values.join(', ')}`); return value; };
const bool = (value, path) => { if (typeof value !== 'boolean') fail(path, 'expected true or false'); return value; };
const integer = (value, min, max, path) => { if (!Number.isInteger(value) || value < min || value > max) fail(path, `expected ${min}–${max}`); return value; };
const strings = (value, path) => {
  if (!Array.isArray(value) || value.some(item => typeof item !== 'string')) fail(path, 'expected a list of names');
  if (new Set(value).size !== value.length) fail(path, 'duplicate names');
  return value;
};
const optionalText = (value, path) => { if (value !== undefined) text(value, path); };
const nonemptyText = (value, path) => { text(value, path); if (!value.trim()) fail(path, 'enter a value'); };
const scalar = (value, path) => { if (typeof value !== 'string' && !(typeof value === 'number' && Number.isFinite(value))) fail(path, 'expected text or a number'); };
const TIME = /^(?:[01]?\d|2[0-3]):[0-5]\d(?::[0-5]\d)?$/;
const WEEKDAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'];

function normalizeVisibility(value, path, depth = 0) {
  if (!Array.isArray(value)) fail(path, 'expected a list');
  if (value.length > 32) fail(path, 'at most 32 conditions');
  if (depth > 8) fail(path, 'condition nesting is too deep');
  return value.map((condition, index) => {
    const conditionPath = `${path}.${index}`;
    object(condition, conditionPath); text(condition.condition, `${conditionPath}.condition`);
    if (['and', 'or', 'not'].includes(condition.condition)) {
      condition.conditions = normalizeVisibility(condition.conditions, `${conditionPath}.conditions`, depth + 1);
      if (!condition.conditions.length) fail(`${conditionPath}.conditions`, 'choose at least one condition');
      // Previously a saved NOT inverted the entire AND group. Preserve that
      // meaning for unmarked multi-condition groups, including nested ones.
      if (condition.condition === 'not') {
        if (condition.conditions.length > 1) condition.match ??= 'all';
        if (condition.match !== undefined) choice(condition.match, ['any', 'all'], `${conditionPath}.match`);
      }
      return condition;
    }
    if (condition.condition === 'state') {
      nonemptyText(condition.entity, `${conditionPath}.entity`); optionalText(condition.attribute, `${conditionPath}.attribute`);
      if ((condition.state === undefined) === (condition.state_not === undefined)) fail(conditionPath, 'choose either state or state_not');
      const target = condition.state ?? condition.state_not;
      if (Array.isArray(target)) { strings(target, `${conditionPath}.${condition.state === undefined ? 'state_not' : 'state'}`); if (!target.length || target.some(item => !item.trim())) fail(conditionPath, 'enter at least one state'); }
      else nonemptyText(target, `${conditionPath}.${condition.state === undefined ? 'state_not' : 'state'}`);
      return condition;
    }
    if (condition.condition === 'numeric_state') {
      nonemptyText(condition.entity, `${conditionPath}.entity`); optionalText(condition.attribute, `${conditionPath}.attribute`);
      if (condition.above === undefined && condition.below === undefined) fail(conditionPath, 'enter an above or below threshold');
      if (condition.above !== undefined) scalar(condition.above, `${conditionPath}.above`);
      if (condition.below !== undefined) scalar(condition.below, `${conditionPath}.below`);
      return condition;
    }
    if (condition.condition === 'screen') {
      text(condition.media_query, `${conditionPath}.media_query`);
      if (!condition.media_query.trim()) fail(`${conditionPath}.media_query`, 'enter a media query');
      try { globalThis.matchMedia?.(condition.media_query); } catch { fail(`${conditionPath}.media_query`, 'enter a valid media query'); }
      return condition;
    }
    if (condition.condition === 'user') { strings(condition.users, `${conditionPath}.users`); if (!condition.users.length || condition.users.some(item => !item.trim())) fail(`${conditionPath}.users`, 'choose at least one user'); return condition; }
    if (condition.condition === 'location') { strings(condition.locations, `${conditionPath}.locations`); if (!condition.locations.length || condition.locations.some(item => !item.trim())) fail(`${conditionPath}.locations`, 'choose at least one location'); return condition; }
    if (condition.condition === 'time') {
      optionalText(condition.after, `${conditionPath}.after`); optionalText(condition.before, `${conditionPath}.before`);
      if (condition.after !== undefined && !TIME.test(condition.after)) fail(`${conditionPath}.after`, 'use HH:MM or HH:MM:SS');
      if (condition.before !== undefined && !TIME.test(condition.before)) fail(`${conditionPath}.before`, 'use HH:MM or HH:MM:SS');
      if (condition.after && condition.before && condition.after === condition.before) fail(conditionPath, 'after and before must differ');
      if (condition.weekdays !== undefined) { strings(condition.weekdays, `${conditionPath}.weekdays`); for (const day of condition.weekdays) choice(day, WEEKDAYS, `${conditionPath}.weekdays`); }
      if (!condition.after && !condition.before && !condition.weekdays?.length) fail(conditionPath, 'enter a time or weekday');
      return condition;
    }
    fail(`${conditionPath}.condition`, 'choose state, numeric_state, screen, user, location, time, and, or or not');
  });
}

export const APPEARANCE = {
  style: 'f1', mode: 'auto', font: 'auto', show_header: true, density: 'comfortable', accent: '#e10600',
  presentation: 'current',
  accent_mode: 'style', accent_team: '', surface: 'style',
  logos: true, logo_style: 'auto', logo_size: 'normal', flags: true, team_colors: true, full_names: false,
  numbers: 'tabular', tyre_style: 'ring', palette: {},
};
export const CUSTOM_STYLE_MAX_LENGTH = 32_768;
export const ACCESSIBILITY = { high_contrast: false, signals: 'shape', motion: 'system', announce: true };
export const PHASES = ['before', 'active', 'finished', 'unknown'];
export const COMPACT_MODULE_TYPES = Object.keys(MODULES);

export function resolvePresentation(appearance, module) {
  if (!COMPACT_MODULE_TYPES.includes(module?.type)) return 'current';
  const selected = module.appearance?.presentation;
  if (selected === 'current' || selected === 'compact') return selected;
  // Accept legacy, unnormalized timing configs as well as saved module overrides.
  if (selected !== 'inherit' && module.type === 'timing' && ['current', 'minimal'].includes(module.options?.presentation)) {
    return module.options.presentation === 'minimal' ? 'compact' : 'current';
  }
  return appearance?.presentation === 'compact' ? 'compact' : 'current';
}
export const CONTEXT = {
  driver: '', team: '', group: '', scope: 'local', spoilers: 'inherit', viewing_controls: false,
  show_focus_control: true, show_freeze_control: true,
  selection: { mode: 'follow', source: 'auto' }, share: ['focus'],
};

function normalizeSelection(value, path, allowInherit) {
  const selected = copyConfig(object(value, path));
  selected.mode ??= allowInherit ? 'inherit' : 'follow';
  choice(selected.mode, allowInherit ? ['inherit', 'follow', 'pinned'] : ['follow', 'pinned'], `${path}.mode`);
  const allowed = selected.mode === 'inherit' ? ['mode'] : selected.mode === 'follow' ? ['mode', 'source'] : ['mode', 'source', 'season', 'meeting_key', 'session_key'];
  for (const key of Object.keys(selected)) if (!allowed.includes(key)) fail(`${path}.${key}`, `not allowed when mode is ${selected.mode}`);
  if (selected.mode === 'inherit') return selected;
  if (selected.mode === 'follow') {
    selected.source ??= 'auto';
    choice(selected.source, ['auto', 'live', 'replay'], `${path}.source`);
    return selected;
  }
  choice(selected.source, ['live', 'archive', 'replay'], `${path}.source`);
  integer(selected.season, 1950, 9999, `${path}.season`);
  for (const key of ['meeting_key', 'session_key']) {
    text(selected[key], `${path}.${key}`);
    if (!selected[key].trim()) fail(`${path}.${key}`, 'enter a stable source identifier');
  }
  return selected;
}

export function resolveSelection(context, module, group = {}) {
  if (module.selection.mode !== 'inherit') return copyConfig(module.selection);
  if (context.selection.mode === 'pinned') return copyConfig(context.selection);
  if (context.scope === 'group' && context.share.includes('selection') && group.selection) return normalizeSelection(group.selection, 'group.selection', false);
  return copyConfig(context.selection);
}

export function normalizeConfig(input) {
  const config = copyConfig(object(input, 'config'));
  config.type ??= CARD_TYPE;
  choice(config.type, [CARD_TYPE], 'type');
  const inputVersion = config.version ?? VERSION;
  choice(inputVersion, [1, 2, VERSION], 'version');
  if (inputVersion === 1 && (config.context?.selection !== undefined || config.context?.share !== undefined || Array.isArray(config.modules) && config.modules.some(item => item?.selection !== undefined || item?.when !== undefined))) fail('version', 'version 2 is required for session selection and phase visibility');
  if (inputVersion < 3 && Array.isArray(config.modules) && config.modules.some(item => item?.visibility !== undefined)) fail('version', 'version 3 is required for module visibility conditions');
  config.version = VERSION;
  config.title ??= 'F1 Sensor'; text(config.title, 'title');
  if (config.styles !== undefined) {
    text(config.styles, 'styles');
    if (config.styles.length > CUSTOM_STYLE_MAX_LENGTH) fail('styles', `expected at most ${CUSTOM_STYLE_MAX_LENGTH} characters`);
    const inspected = config.styles.replace(/\/\*[\s\S]*?\*\//g, '');
    if (/@import(?:\s|["'(])/i.test(inspected)) fail('styles', '@import is not supported');
    if (/\burl\s*\(/i.test(inspected)) fail('styles', 'url() is not supported');
    if (/\$\{/.test(inspected)) fail('styles', 'JavaScript templates are not supported');
  }
  config.f1_entry_id ??= ''; text(config.f1_entry_id, 'f1_entry_id');
  config.layout ??= 'stack'; choice(config.layout, ['stack', 'tabs', 'columns', 'stacks'], 'layout');
  config.columns ??= 2; integer(config.columns, 2, 4, 'columns');
  config.appearance = { ...copyConfig(APPEARANCE), ...object(config.appearance ?? {}, 'appearance') };
  const appearance = config.appearance;
  choice(appearance.presentation, ['current', 'compact'], 'appearance.presentation');
  for (const [key, values] of Object.entries({ style: ['f1', 'ha', 'minimal'], mode: ['auto', 'light', 'dark'], density: ['comfortable', 'compact', 'spacious'], font: ['auto', 'f1', 'system'], logo_style: ['auto', 'color', 'white', 'mono'], logo_size: ['small', 'normal', 'large'], accent_mode: ['style', 'neutral', 'f1', 'team', 'custom'], surface: ['style', 'framed', 'soft', 'flat'], numbers: ['tabular', 'inherit'], tyre_style: ['ring', 'image', 'text', 'both'] })) choice(appearance[key], values, `appearance.${key}`);
  for (const key of ['show_header', 'logos', 'flags', 'team_colors', 'full_names']) bool(appearance[key], `appearance.${key}`);
  const color = (value, path) => { if (typeof value !== 'string' || !/^#[0-9a-f]{6}$/i.test(value)) fail(path, 'expected a six-digit hex color'); };
  color(appearance.accent, 'appearance.accent');
  text(appearance.accent_team, 'appearance.accent_team');
  object(appearance.palette, 'appearance.palette');
  for (const [key, value] of Object.entries(appearance.palette)) color(value, `appearance.palette.${key}`);
  config.accessibility = { ...ACCESSIBILITY, ...object(config.accessibility ?? {}, 'accessibility') };
  for (const key of ['high_contrast', 'announce']) bool(config.accessibility[key], `accessibility.${key}`);
  choice(config.accessibility.signals, ['shape', 'text', 'both'], 'accessibility.signals');
  choice(config.accessibility.motion, ['system', 'reduced'], 'accessibility.motion');
  config.context = { ...copyConfig(CONTEXT), ...object(config.context ?? {}, 'context') };
  for (const key of ['driver', 'team', 'group']) text(config.context[key], `context.${key}`);
  choice(config.context.scope, ['local', 'group'], 'context.scope');
  choice(config.context.spoilers, ['inherit', 'hide'], 'context.spoilers');
  for (const key of ['viewing_controls', 'show_focus_control', 'show_freeze_control']) bool(config.context[key], `context.${key}`);
  config.context.selection = normalizeSelection(config.context.selection, 'context.selection', false);
  strings(config.context.share, 'context.share');
  for (const value of config.context.share) choice(value, ['focus', 'selection', 'event_focus'], 'context.share');
  if (config.context.scope === 'group' && !config.context.group.trim()) fail('context.group', 'enter a group name');
  if (config.modules === undefined) config.modules = copyConfig(PRESETS.weekend.modules);
  if (!Array.isArray(config.modules)) fail('modules', 'expected a list');
  if (config.modules.length > 64) fail('modules', 'at most 64 modules');
  const ids = new Set(config.modules.map(item => item?.id).filter(Boolean));
  config.modules = config.modules.map((item, index) => {
    const path = `modules.${index}`;
    object(item, path); text(item.type, `${path}.type`);
    if (!item.id) { let id = `${item.type}-${index + 1}`; while (ids.has(id)) id += '-new'; item.id = id; ids.add(id); }
    text(item.id, `${path}.id`);
    if (!/^[a-zA-Z0-9_-]{1,100}$/.test(item.id)) fail(`${path}.id`, 'use letters, digits, hyphens or underscores');
    item.title ??= ''; text(item.title, `${path}.title`);
    item.enabled ??= true; bool(item.enabled, `${path}.enabled`);
    item.column_span ??= 1;
    if (item.column_span !== 'full') integer(item.column_span, 1, 4, `${path}.column_span`);
    for (const key of ['show_header', 'show_table_header']) { item[key] ??= true; bool(item[key], `${path}.${key}`); }
    item.appearance = object(item.appearance ?? {}, `${path}.appearance`);
    if (item.appearance.presentation === undefined) {
      const legacy = item.type === 'timing' ? item.options?.presentation : undefined;
      item.appearance.presentation = legacy === 'minimal' ? 'compact' : legacy === 'current' ? 'current' : 'inherit';
    }
    choice(item.appearance.presentation, ['inherit', 'current', 'compact'], `${path}.appearance.presentation`);
    item.unavailable ??= 'explain'; choice(item.unavailable, ['explain', 'retain', 'hide'], `${path}.unavailable`);
    item.focus_mode ??= 'inherit'; choice(item.focus_mode, ['inherit', 'independent'], `${path}.focus_mode`);
    item.selection = normalizeSelection(item.selection ?? { mode: 'inherit' }, `${path}.selection`, true);
    item.when ??= [...PHASES]; strings(item.when, `${path}.when`);
    for (const value of item.when) choice(value, PHASES, `${path}.when`);
    item.visibility = normalizeVisibility(item.visibility ?? [], `${path}.visibility`);
    item.driver ??= ''; text(item.driver, `${path}.driver`);
    item.team ??= ''; text(item.team, `${path}.team`);
    const definition = MODULES[item.type];
    if (item.type === 'archive' && Array.isArray(item.fields) && item.options?.profile == null) item.options = { ...item.options, profile: 'custom' };
    item.fields ??= [...defaultFields(item)];
    strings(item.fields, `${path}.fields`);
    if (item.type === 'timing') {
      item.detail_fields ??= [...definition.defaultDetailFields];
      strings(item.detail_fields, `${path}.detail_fields`);
      for (const id of item.detail_fields) if (!definition.fields.includes(id) || id === 'driver') fail(`${path}.detail_fields`, `unsupported detail field ${id}`);
    }
    const suppliedOptions = object(item.options ?? {}, `${path}.options`);
    item.options = { ...Object.fromEntries(Object.entries(definition?.options ?? {}).map(([key, spec]) => [key, copyConfig(spec.default)])), ...suppliedOptions };
    if (item.type === 'timing' && suppliedOptions.detail_laps === undefined) item.options.detail_laps = item.options.history;
    for (const [key, spec] of Object.entries(definition?.options ?? {})) {
      const optionPath = `${path}.options.${key}`;
      if (spec.type === 'enum') choice(item.options[key], spec.values, optionPath);
      else if (spec.type === 'integer') integer(item.options[key], spec.min, spec.max, optionPath);
      else if (spec.type === 'boolean') bool(item.options[key], optionPath);
      else if (spec.type === 'source_list') strings(item.options[key], optionPath);
      else if (spec.type === 'lap_selections') {
        strings(item.options[key], optionPath);
        if (item.options[key].length > 4 || item.options[key].some(id => !/^[1-9]\d?:[1-9]\d{0,2}$/.test(id) || Number(id.split(':')[1]) > 500)) fail(optionPath, 'choose at most four valid driver/lap pairs');
      }
      else if (spec.type === 'list') { strings(item.options[key], optionPath); for (const value of item.options[key]) choice(value, spec.values, optionPath); }
      else text(item.options[key], optionPath);
    }
    if (item.type === 'teammate_duels') {
      optionalText(item.options.preference_id, `${path}.options.preference_id`);
      if (!item.options.show_selector) item.options.start_pair = 'preset';
    }
    if (item.type === 'timing' && item.options.position_change === 'grid') {
      // Profiles and the former narrow summary provide a position even when
      // saved custom fields omit it. Keep that effective choice and profile.
      if ((item.options.profile !== 'custom' || item.options.narrow_layout) && !item.fields.some(id => ['position', 'position_with_change'].includes(id))) {
        item.fields.unshift('position_with_change');
      }
      // Move the former global switch into the selected column, keeping its
      // index. Explicit advanced configs may intentionally contain both fields.
      for (const key of ['fields', 'detail_fields']) {
        if (!item[key].includes('position_with_change')) {
          item[key] = item[key].map(id => id === 'position' ? 'position_with_change' : id);
        }
      }
      // Consume the saved switch so selecting plain Position stays plain on
      // later normalizations, template round trips and editor updates.
      item.options.position_change = 'off';
    }
    if (item.type === 'lap_chart' && item.options.metric === 'cumulative_lap_delta') {
      const driverNumber = (value, optionPath) => {
        if (!/^[0-9]+$/.test(value) || Number(value) < 1 || Number(value) > 99) fail(optionPath, 'choose a driver number from 1 to 99');
        return String(Number(value));
      };
      const reference = item.options.reference_driver;
      item.options.reference_driver = reference === '' ? '' : driverNumber(reference, `${path}.options.reference_driver`);
      item.options.selected = [...new Set(item.options.selected.map(value => driverNumber(value, `${path}.options.selected`)))].filter(value => value !== item.options.reference_driver);
      if (item.options.selected.length + (item.options.reference_driver ? 1 : 0) > 4) fail(`${path}.options.selected`, 'Race Trace supports at most four drivers including its reference');
    }
    return item;
  });
  if (new Set(config.modules.map(item => item.id)).size !== config.modules.length) fail('modules', 'module IDs must be unique');
  if (config.layout === 'stacks' || config.stacks !== undefined) config.stacks = normalizeStacks(config);
  if (config.layout === 'stacks') {
    const modules = new Map(config.modules.map(module => [module.id, module]));
    config.modules = config.stacks.flatMap(stack => stack.modules.map(id => modules.get(id)));
  }
  return config;
}

function normalizeStacks(config) {
  const input = config.stacks ?? [];
  if (!Array.isArray(input) || input.length > 64) fail('stacks', 'expected a list of at most 64 stacks');
  const moduleIds = new Set(config.modules.map(module => module.id)), assigned = new Set(), ids = new Set();
  const stacks = input.map((value, index) => {
    const path = `stacks.${index}`, stack = object(value, path);
    stack.id ??= nextStackId([...input, ...config.modules.map(module => ({ id: module.id }))], index + 1);
    text(stack.id, `${path}.id`);
    if (!/^[a-zA-Z0-9_-]{1,100}$/.test(stack.id) || ids.has(stack.id)) fail(`${path}.id`, 'stack IDs must be unique letters, digits, hyphens or underscores');
    ids.add(stack.id);
    stack.column_span ??= 1;
    if (stack.column_span !== 'full') integer(stack.column_span, 1, 4, `${path}.column_span`);
    strings(stack.modules, `${path}.modules`);
    for (const id of stack.modules) {
      if (!moduleIds.has(id)) fail(`${path}.modules`, `unknown module ${id}`);
      if (assigned.has(id)) fail(`${path}.modules`, `module ${id} already belongs to a stack`);
      assigned.add(id);
    }
    return stack;
  });
  for (const module of config.modules) if (!assigned.has(module.id)) {
    stacks.push({ id: nextStackId(stacks), column_span: module.column_span, modules: [module.id] });
  }
  if (stacks.length > 64) fail('stacks', 'at most 64 stacks');
  return stacks;
}
function nextStackId(stacks, start = 1) {
  let index = start;
  while (stacks.some(stack => stack?.id === `stack-${index}`)) index++;
  return `stack-${index}`;
}
export function layoutStacks(config) {
  return config.stacks ?? config.modules.map((module, index) => ({ id: `stack-${index + 1}`, column_span: module.column_span, modules: [module.id] }));
}
function orderedStacks(config) {
  const modules = new Map(config.modules.map(module => [module.id, module]));
  config.modules = config.stacks.flatMap(stack => stack.modules.map(id => modules.get(id)));
  return normalizeConfig(config);
}
export function placeModuleInStack(config, moduleId, targetStackId, index = Infinity) {
  const result = normalizeConfig({ ...config, stacks: copyConfig(layoutStacks(config)) });
  if (!result.modules.some(module => module.id === moduleId)) fail('module', 'not found');
  const source = result.stacks.find(stack => stack.modules.includes(moduleId));
  let target = result.stacks.find(stack => stack.id === targetStackId);
  if (!targetStackId) {
    target = { id: nextStackId(result.stacks), column_span: source.column_span, modules: [] };
    result.stacks.push(target);
  } else if (!target) fail('stack', 'not found');
  for (const stack of result.stacks) stack.modules = stack.modules.filter(id => id !== moduleId);
  target.modules.splice(Math.max(0, Math.min(target.modules.length, index)), 0, moduleId);
  result.stacks = result.stacks.filter(stack => stack.modules.length);
  return orderedStacks(result);
}
export function moveStack(config, id, offset) {
  const result = normalizeConfig({ ...config, stacks: copyConfig(layoutStacks(config)) });
  const index = result.stacks.findIndex(stack => stack.id === id), next = index + offset;
  if (index < 0 || next < 0 || next >= result.stacks.length) return result;
  result.stacks.splice(next, 0, result.stacks.splice(index, 1)[0]);
  return orderedStacks(result);
}
export function changeStackWidth(config, id, width) {
  const result = normalizeConfig({ ...config, stacks: copyConfig(layoutStacks(config)) });
  const stack = result.stacks.find(stack => stack.id === id);
  if (!stack) fail('stack', 'not found');
  stack.column_span = width;
  return normalizeConfig(result);
}
export function removeModule(config, id) {
  const result = copyConfig(config);
  result.modules = result.modules.filter(module => module.id !== id);
  if (result.stacks) result.stacks = result.stacks.map(stack => ({ ...stack, modules: stack.modules.filter(value => value !== id) })).filter(stack => stack.modules.length);
  return normalizeConfig(result);
}

export function configWarnings(config) {
  return config.modules.flatMap(item => {
    const definition = MODULES[item.type];
    if (!definition) return [{ module: item.id, kind: 'unsupported_module', value: item.type }];
    return item.fields.filter(id => !definition.fields.includes(id)).map(id => ({ module: item.id, kind: 'unsupported_field', value: id }));
  });
}
export function applyPreset(config, preset) {
  if (!PRESETS[preset]) fail('preset', 'unknown preset');
  const result = { ...config, modules: copyConfig(PRESETS[preset].modules) };
  delete result.stacks;
  return normalizeConfig(result);
}
// Module IDs repeat across cards. Allocate a separate key only on explicit editor actions.
export function renewDuelPreference(module) {
  if (module.type !== 'teammate_duels' || !(module.options?.start_pair === 'last' || module.options?.preference_id)) return;
  module.options.preference_id = Array.from(crypto.getRandomValues(new Uint32Array(4)), word => word.toString(36)).join('-');
}
export function makeModule(type, current = []) {
  if (!MODULES[type]) fail('module', 'unknown module');
  let n = 1; while (current.some(item => item.id === `${type}-${n}`)) n++;
  const module = { type, id: `${type}-${n}` };
  if (type === 'teammate_duels') {
    module.options = { presentation: 'comparison', start_pair: 'last' };
    renewDuelPreference(module);
  }
  return normalizeConfig({ modules: [module] }).modules[0];
}
export function duplicateModule(config, id) {
  const result = copyConfig(config), index = result.modules.findIndex(item => item.id === id);
  if (index < 0) fail('module', 'not found');
  let next = `${id}-copy`; while (result.modules.some(item => item.id === next)) next += '-copy';
  const duplicate = { ...copyConfig(result.modules[index]), id: next };
  renewDuelPreference(duplicate);
  result.modules.splice(index + 1, 0, duplicate);
  const stack = result.stacks?.find(stack => stack.modules.includes(id));
  if (stack) stack.modules.splice(stack.modules.indexOf(id) + 1, 0, next);
  return normalizeConfig(result);
}
export function moveModule(config, id, offset) {
  if (config.layout === 'stacks') {
    const stacks = layoutStacks(config), order = stacks.flatMap(stack => stack.modules), index = order.indexOf(id), next = index + offset;
    if (index < 0 || next < 0 || next >= order.length) return copyConfig(config);
    const target = stacks.find(stack => stack.modules.includes(order[next]));
    const position = target.modules.filter(value => value !== id).indexOf(order[next]);
    return placeModuleInStack(config, id, target.id, position + Number(offset > 0));
  }
  const result = copyConfig(config), index = result.modules.findIndex(item => item.id === id), next = index + offset;
  if (index < 0 || next < 0 || next >= result.modules.length) return result;
  const [item] = result.modules.splice(index, 1); result.modules.splice(next, 0, item);
  return result;
}
export const exportConfig = config => JSON.stringify(normalizeConfig(config), null, 2);
export function importConfig(source) {
  if (typeof source !== 'string' || source.length > 512_000) fail('import', 'expected JSON, at most 512 KB');
  let value; try { value = JSON.parse(source); } catch { fail('import', 'invalid JSON'); }
  return normalizeConfig(value);
}
export function exportTemplate(config, name) {
  if (typeof name !== 'string' || !name.trim() || name.trim().length > 100) fail('template.name', 'enter a name of 1–100 characters');
  return JSON.stringify({ format: 'f1-sensor-template', version: 1, name: name.trim(), card: normalizeConfig(config) }, null, 2);
}
export function importTemplate(source) {
  if (typeof source !== 'string' || source.length > 512_000) fail('template', 'expected JSON, at most 512 KB');
  let value; try { value = JSON.parse(source); } catch { fail('template', 'invalid JSON'); }
  object(value, 'template');
  choice(value.format, ['f1-sensor-template'], 'template.format');
  choice(value.version, [1], 'template.version');
  const name = text(value.name, 'template.name').trim();
  if (!name || name.length > 100) fail('template.name', 'enter a name of 1–100 characters');
  return { format: value.format, version: value.version, name, card: normalizeConfig(object(value.card, 'template.card')) };
}
