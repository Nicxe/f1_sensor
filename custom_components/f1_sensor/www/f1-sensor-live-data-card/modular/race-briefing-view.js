const suffix = new URL(import.meta.url).search;
const [{ LitElement, html, css }, { dateTime, sharedStyles, translatePlural, words }, { safeImageUrl, positiveInteger }, { raceBriefing }, { SESSION_FIELDS }] = await Promise.all([
  import(`../f1-lit-3.3.2.js${suffix}`), import(`./view.js${suffix}`),
  import(`./semantics.js${suffix}`), import(`./race-briefing.js${suffix}`), import(`./data.js${suffix}`),
]);

// Published UTC times from https://www.formula1.com/en/racing/2027/bahrain
// Display only. The integration owns the countdown and calendar handover.
const openerTimes = { practice_1: '12T11:30', sprint_qualifying: '12T15:30', sprint: '13T12:00', qualifying: '13T16:00', race: '14T15:00' };
const openerSchedule = SESSION_FIELDS.filter(([id]) => openerTimes[id]).map(([id, , , label]) => ({
  label, start: `2027-03-${openerTimes[id]}:00Z`,
}));

const titles = {
  winners: 'modular.briefing_winners', fastest: 'modular.briefing_fastest',
  circuit: 'modular.briefing_circuit', schedule: 'modular.briefing_schedule',
};

class F1RaceBriefing extends LitElement {
  static properties = {
    model: { attribute: false }, settings: { attribute: false }, compact: { type: Boolean },
    selected: { state: true }, offset: { state: true }, failedImage: { state: true },
  };
  static styles = [sharedStyles, css`
    :host { container-type:inline-size; overflow-wrap:anywhere; font-variant-numeric:var(--f1-numerals,tabular-nums); }
    .brief { border-radius:12px; background:var(--f1-panel); border-block-start:3px solid var(--f1-accent); }
    .top { padding:16px; }
    .hero { display:grid; grid-template-columns:minmax(0,1fr) 40%; gap:8px; align-items:center; }
    .hero.single { grid-template-columns:1fr; }
    .outline { width:100%; max-height:160px; object-fit:contain; filter:brightness(0) invert(1); }
    :host([light]) .outline { filter:brightness(0); }
    .eyebrow .flag { width:26px; height:17px; flex-basis:26px; margin:0; object-fit:cover; border-radius:2px; }
    .eyebrow,.sub,.fact,.line { display:flex; gap:8px; align-items:center; }
    .eyebrow { font-size:.8em; font-weight:650; letter-spacing:.03em; flex-wrap:wrap; }
    h3,.count { font:700 2.2em/1.1 var(--f1-heading-font,inherit); text-transform:var(--f1-heading-transform,none); }
    h3 { margin:.25em 0 .45em; }
    .count { font-size:1.75em; margin:4px 0; }
    .date,.sub,.list,.fact,.body { font-size:.9em; }
    .sub,.line,.fact { justify-content:space-between; }
    .sub { margin-top:14px; padding-top:12px; border-top:1px solid var(--f1-divider); flex-wrap:wrap; }
    .heading { font-size:.84em; color:var(--f1-muted); font-weight:600; }
    .tabs { display:flex; flex-wrap:wrap; border-block:1px solid var(--f1-divider); }
    .tabs button { font-size:.84em; font-weight:600; flex:1 1 auto; background:transparent; color:var(--f1-muted);
      border:none; border-radius:0; padding:6px 8px; }
    .tabs button[aria-pressed=true] { color:var(--f1-text); box-shadow:inset 0 -3px var(--f1-accent); }
    .tabs button:hover,button.more:hover { background:var(--f1-hover,rgba(127,127,127,.15)); }
    .body { padding:14px 16px; }
    h4 { font-size:1.15em; margin:0 0 6px; }
    .fact { min-height:46px; }
    button.more { border-radius:50%; font-size:1.5em; padding:0; background:transparent; }
    .list { margin:0; padding:0; list-style:none; font-size:1em; }
    .list li,.line { padding-block:8px; border-bottom:1px solid var(--f1-divider); }
    .list li:last-child,.line:last-child { border-bottom:0; }
    .list li { display:grid; align-items:center; grid-template-columns:auto 1fr auto; gap:10px; }
    .list li > :last-child { text-align:end; }
    small,.sub span { color:var(--f1-muted); }
    small { display:block; font-size:.9em; }
    .upcoming { font-weight:700; }
    a { display:inline-flex; min-height:44px; align-items:center; }
    summary { cursor:pointer; padding:12px 0; min-height:44px; font-weight:600; }
    .source { padding:0 16px 14px; font-size:.8em; color:var(--f1-muted); }
    :host([compact]) .top,:host([compact]) .body { padding:10px; }
    :host([compact]) .outline { max-height:98px; }
    :host([compact]) h3 { margin:3px 0 8px; font-size:1.6em; }
    :host([compact]) .count { font-size:1.4em; }
    :host([compact]) .list li { padding-block:4px; }
    @container (max-width:360px) {
      .top,.body { padding:12px; }
      h3 { font-size:1.7em; }
      .count { font-size:1.4em; }
      .tabs button { font-size:.8em; padding-inline:5px; }
      .tabs { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); }
      .tabs button:last-child:nth-child(odd) { grid-column:1/-1; }
      .list li { gap:6px; }
    }
    @container (max-width:240px) {
      .hero { grid-template-columns:1fr; }
      .outline { display:none; }
      .list li { grid-template-columns:1fr; gap:2px; }
      .list li > :last-child { text-align:start; }
    }
  `];

  w(key, values) { return words(this.settings.language, key, values); }
  number(value, digits = 0) {
    const format = { minimumFractionDigits: digits, maximumFractionDigits: digits };
    try { return value.toLocaleString(this.settings.language, format); }
    catch { return value.toLocaleString('en', format); }
  }
  stamp(row) {
    if (!row?.date && !row?.start) return '';
    if (!row.start || row.estimated) return dateTime(row.date, this.settings, { dateStyle: 'medium', timeZone: 'UTC' });
    return dateTime(row.start, this.settings, { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
  }
  countdown({ target, remaining, calendarDays }) {
    const plural = (key, value) => translatePlural(this.settings.language, key, value, { count: this.number(value) });
    if (!target?.start) return this.w('modular.start_time_not_published');
    if (calendarDays !== null) {
      if (calendarDays < 0) return this.w('modular.published_date_passed');
      return calendarDays ? plural('modular.day_count', calendarDays) : this.w('modular.briefing_today');
    }
    if (remaining <= 0) return this.w('modular.scheduled_start_passed');
    if (remaining < 60000) return this.w('modular.briefing_under_minute');
    const days = Math.floor(remaining / 86400000);
    const hours = Math.floor(remaining / 3600000) % 24, minutes = Math.floor(remaining / 60000) % 60;
    const values = days ? [plural('modular.day_count', days), hours && plural('modular.hour_count', hours)]
      : [hours && plural('modular.hour_count', hours), minutes && plural('modular.briefing_minute_count', minutes)];
    return values.filter(Boolean).join(' ');
  }
  hero(info) {
    const { attrs } = this.model, { target, secondary, winter } = info;
    const outline = safeImageUrl(attrs.circuit_outline_url);
    const flag = this.settings.appearance.flags && safeImageUrl(attrs.country_flag_url);
    const showMap = outline && this.failedImage !== outline;
    const headline = target?.session === 'race'
      ? this.w(positiveInteger(attrs.round) === 1 ? 'modular.briefing_opener_countdown' : 'modular.briefing_race_countdown')
      : this.w(target?.label ?? 'modular.briefing_next_session');
    return html`<div class="top">
      <div class="eyebrow">${flag ? html`<img class="flag" alt="" src=${flag} @error=${event => { event.target.hidden = true; }} @load=${event => { event.target.hidden = false; }}>` : ''}
        ${attrs.race_name}
        ${positiveInteger(attrs.round) ? html`<span class="muted">${this.w('modular.briefing_round', { round: attrs.round })}</span>` : ''}
      </div>
      <div class="hero ${showMap ? '' : 'single'}"><div>
        <h3>${attrs.circuit_locality || attrs.circuit_name || attrs.circuit_country}</h3>
        <div class="heading">${headline}</div>
        <div class="count">${this.countdown(info)}</div>
        <div class="date">${this.stamp(target)}</div>
      </div>
      ${showMap ? html`<img class="outline" loading="lazy" src=${outline} alt=${attrs.circuit_name || this.w('modular.circuit_map')}
        @error=${() => { this.failedImage = outline; }}>` : ''}</div>
      ${secondary ? html`<div class="sub"><strong>${secondary.session === 'race' ? this.w('modular.briefing_race_start') : this.w(secondary.label)}</strong>
        <span>${this.stamp(secondary)} ${!secondary.start ? this.w('modular.start_time_not_published') : ''}</span></div>` : ''}
      ${winter ? html`<div class="sub"><strong>${this.w('modular.briefing_sprint_weekend')}</strong>
        <span>${this.w('modular.briefing_weekend_dates', { start: dateTime('2027-03-12', this.settings, { month: 'short', day: 'numeric', timeZone: 'UTC' }), end: this.stamp(target) })}</span></div>` : ''}
    </div>`;
  }
  frontRow(grid) {
    if (!grid) return '';
    const confirmed = grid.status === 'confirmed';
    const title = grid.sprint
      ? confirmed ? 'modular.briefing_sprint_confirmed' : 'modular.briefing_sprint_provisional'
      : confirmed ? 'modular.briefing_gp_confirmed' : 'modular.briefing_gp_provisional';
    return html`<section class="body front-row">
      <h4>${this.w(title)}</h4>
      <ol class="list">${grid.drivers.map(row => html`<li>
        <strong>${this.w('modular.briefing_position', { position: row.position })}</strong>
        <div><strong>${row.name}</strong><small>${row.team}</small></div>
        ${row.qualifying ? html`<span>${this.w('modular.briefing_qualified', { position: row.qualifying })}</span>` : ''}
      </li>`)}</ol>
    </section>`;
  }
  fact({ facts, daily }) {
    if (!facts.length) return '';
    const fact = facts[(daily + this.offset) % facts.length];
    return html`<div class="fact"><span>${this.w(fact.key, fact.values)}</span>
        ${facts.length > 1 ? html`<button class="more" aria-label=${this.w('modular.briefing_next_fact')} @click=${() => { this.offset = (this.offset + 1) % facts.length; }}>›</button>` : ''}</div>`;
  }
  visit(row, races) {
    return races.some(other => other !== row && row.season === other.season)
      ? this.w('modular.briefing_season_round', { year: row.season, round: row.round }) : row.season;
  }
  history(info, fastest) {
    const { races } = info;
    return html`<h4>${this.w(fastest ? 'modular.briefing_fastest_title' : 'modular.recent_winners')}</h4>
      ${!fastest && !this.compact ? this.fact(info) : ''}
      <ol class="list">${races.map(row => {
        const driver = fastest ? row.fastest_lap : row.winner;
        if (!driver?.driver_name || (fastest && !driver.time)) return '';
        return html`<li><span class="muted">${this.visit(row, races)}</span><div><strong>${driver.driver_name}</strong><small>${driver.constructor_name}</small></div>
          <div>${fastest ? html`<strong>${driver.time}</strong><small>${this.w('modular.briefing_lap', { lap: driver.lap })}</small>`
            : positiveInteger(driver.grid) ? this.w('modular.briefing_from_grid', { grid: driver.grid }) : ''}</div></li>`;
      })}</ol>`;
  }
  circuit({ history, circuit, races }) {
    const { attrs } = this.model;
    const lines = [
      ['modular.first_f1_race', history.first_f1_race_here?.season],
      ['modular.races_held', positiveInteger(history.races_held_here)],
      ['modular.briefing_format', circuit.format && this.w(circuit.format)],
      ['modular.briefing_laps', circuit.laps],
      ['modular.briefing_sprint_laps', circuit.sprintLaps],
      ['modular.briefing_track_length', circuit.length && this.w('modular.briefing_kilometres', { distance: this.number(circuit.length, 3) })],
    ];
    const previous = races[0];
    const tables = [
      ['modular.most_driver_wins_here', history.top_5_driver_wins_here],
      ['modular.most_constructor_wins_here', history.top_5_constructor_wins_here],
    ];
    return html`<h4>${attrs.circuit_name ?? attrs.race_name}</h4>
      <p class="muted">${[attrs.circuit_locality, attrs.circuit_country].filter(Boolean).join(', ')}</p>
      ${lines.filter(([, value]) => value).map(([name, value]) => html`<div class="line"><span>${this.w(name)}</span><strong>${value}</strong></div>`)}
      ${circuit.distance ? html`<div class="line"><span>${this.w('modular.briefing_distance', { year: circuit.year })}</span>
        <strong>${this.w('modular.briefing_kilometres', { distance: this.number(circuit.distance, 3) })}</strong></div>` : ''}
      ${circuit.record ? html`<div class="line"><span>${this.w('modular.briefing_record')}</span>
        <div><strong>${circuit.record.time}</strong><small>${this.w('modular.briefing_record_holder', circuit.record)}</small></div></div>` : ''}
      ${previous?.gap_ms > 0 ? html`<div class="line"><span>${this.w('modular.briefing_margin', { year: this.visit(previous, races) })}</span>
        <strong>${this.w('modular.briefing_gap', { seconds: this.number(previous.gap_ms / 1000, 3) })}</strong></div>` : ''}
      ${tables.map(([label, list]) => Array.isArray(list) && list.length ? html`<details>
        <summary>${this.w(label)}</summary>
        ${list.map(row => html`<div class="line"><span>${row.driver_name ?? row.constructor_name}</span><strong>${row.wins}</strong></div>`)}
      </details>` : '')}`;
  }
  schedule(winter) {
    return html`${winter ? html`<p>${this.w('modular.briefing_schedule_pending')}</p>` : ''}
      ${(winter ? openerSchedule : this.model.rows).map(row => html`<div class="line ${row.past ? 'muted' : ''} ${row.next ? 'upcoming' : ''}">
        <span>${this.w(row.label)}${row.next && !row.estimated ? html`<small>${this.w('modular.next_session')}</small>` : ''}</span>
        <div>${this.stamp(row)}${!winter && !row.start ? html`<small>${this.w('modular.start_time_not_published')}</small>` : ''}</div></div>`)}
      ${winter ? html`<a href="https://www.formula1.com/en/racing/2027/bahrain" target="_blank" rel="noopener noreferrer">
        ${this.w('modular.briefing_opener_schedule')}</a>` : ''}`;
  }
  willUpdate() {
    this.toggleAttribute('light', this.settings.mode === 'light');
    this.info = raceBriefing(this.model, this.settings);
    if (this.key !== this.info.key) {
      this.key = this.info.key;
      this.selected = null;
      this.offset = 0;
    }
  }
  panels(info) {
    const tab = info.tabs.includes(this.selected) ? this.selected : info.defaultTab;
    return html`<div class="tabs" role="group" aria-label=${this.w('modular.briefing_mode_next')}>
        ${info.tabs.map(key => html`<button aria-pressed=${String(key === tab)} @click=${() => { this.selected = key; }}>${this.w(titles[key])}</button>`)}
      </div>
      <div class="body">
        ${tab === 'schedule' ? this.schedule(info.winter) : tab === 'circuit' ? this.circuit(info) : this.history(info, tab === 'fastest')}
      </div>`;
  }
  render() {
    const info = this.info;
    return html`<div class="brief">
      ${this.hero(info)}
      ${this.frontRow(this.model.frontRow)}
      ${this.compact ? html`<div class="body">
        ${this.fact(info)}
        <details><summary>${this.w('modular.details')}</summary>${this.panels(info)}</details>
      </div>` : this.panels(info)}
      ${info.races.length ? html`<div class="source">${this.w(info.winter ? 'modular.briefing_winter_source' : 'modular.briefing_attribution')}</div>` : ''}
    </div>`;
  }
}
if (!customElements.get('f1-race-briefing')) customElements.define('f1-race-briefing', F1RaceBriefing);
