const version = new URL(import.meta.url).searchParams.get('v');
const load = path => import(`${path}${version ? `?v=${encodeURIComponent(version)}` : ''}`);
const [{ LitElement, html, css, repeat }, { sharedStyles, words }, { FIELDS, label, MODULES }] = await Promise.all([
  load('../f1-lit-3.3.2.js'), load('./view.js'), load('./catalog.js'),
]);

const sourceLabels = {
  team_gp_stats: 'modular.grand_prix', team_sprint_stats: 'legacy.modular.sprint',
  team_qualifying: 'modular.qualifying', constructor_standings: 'modular.team_view_championship',
};
const statusLabels = {
  dnf: 'modular.duel_dnf', dns: 'modular.duel_dns', dsq: 'modular.duel_dsq', unknown_status: 'modular.duel_unknown_status',
};
const alwaysShowSample = new Set(['team_avg_finish', 'team_avg_qualifying', 'team_qualifying_gain', 'team_qualifying_gap', 'team_finish_rate', 'team_distance_pct']);
const ascending = new Set(['team_pit_fastest', 'team_pit_median', 'team_pit_slowest', 'team_pit_spread', 'team_pit_gap', 'team_pit_five_plus_pct',
  'team_position', 'team_best_finish', 'team_avg_finish', 'team_avg_qualifying', 'team_qualifying_gap',
  'team_dnf', 'team_double_dnf', 'team_dns', 'team_dsq', 'team_sprint_dnf', 'team_unclassified', 'team_no_points', 'team_scoreless_weekends']);

// Keep the large results table and its controls out of dashboards which don't use them.
export class F1TeamStatisticsView extends LitElement {
  static properties = {
    module: { attribute: false }, model: { attribute: false }, settings: { attribute: false },
    expanded: { state: true }, round: { state: true },
  };
  static styles = [sharedStyles, css`
    :host { container-type:inline-size; overflow-wrap:anywhere; font-variant-numeric:var(--f1-numerals,tabular-nums); --row-pad:9px; }
    :host([compact]) { font-size:max(.875rem,14px); --row-pad:5px; }
    .content { display:grid; grid-template-columns:minmax(0,1fr); gap:14px; }
    :host([compact]) .content { gap:8px; }
    .controls { display:grid; grid-template-columns:minmax(0,1fr); gap:8px; }
    .modes { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:3px; padding:3px; border-radius:10px; background:var(--f1-panel); }
    .modes button { border:1px solid transparent; background:transparent; min-width:0; font-size:.9em; font-weight:550; padding:4px; }
    .modes button[aria-pressed=true] { border-color:var(--f1-border); background:var(--f1-surface); font-weight:700; }
    .pickers,.choices { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,158px),1fr)); gap:8px 12px; }
    .pickers label { min-width:0; display:grid; gap:4px; align-content:start; }
    .pickers label > span,small { color:var(--f1-muted); font-size:max(.82em,12px); }
    select { min-width:0; width:100%; min-height:44px; padding:6px; border:1px solid var(--f1-border); border-radius:8px; background:var(--f1-surface); }
    summary { cursor:pointer; padding:10px 0; min-height:44px; font-size:.92em; font-weight:600; }
    summary:focus-visible { outline:3px solid var(--f1-focus); outline-offset:2px; }
    .choices { gap:0 12px; }
    .choices label { display:flex; align-items:center; min-height:44px; gap:8px; font-size:.9em; cursor:pointer; }
    .choices input { width:18px; height:18px; margin:0; flex:none; }
    .notes { display:grid; gap:4px; font-size:.87em; color:var(--f1-muted); }
    .identity { display:flex; align-items:center; gap:8px; color:var(--f1-text); font-weight:650; }
    .identity::before { content:''; background:var(--team-color); width:4px; height:1.15em; border-radius:3px; flex:none; }
    .profile .identity { font-size:1.1em; }
    .metrics { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,125px),1fr)); margin:8px 0 0; gap:0 14px; }
    .metrics > div { border-top:1px solid var(--f1-divider); padding:var(--row-pad) 0; display:flex; flex-direction:column; justify-content:space-between; }
    dt { color:var(--f1-muted); font-size:.86em; }
    dd { margin:2px 0 0; font-size:1.22em; font-weight:650; }
    :is(td,dd) small { font-size:max(.78rem,12px); font-weight:400; display:block; }
    th,td { white-space:normal; padding:var(--row-pad) 7px; text-align:center; }
    th:first-child { text-align:start; }
    tbody th { background:transparent; font-weight:450; }
    tbody tr:last-child th { border-bottom:0; }
    .compare { table-layout:fixed; }
    .compare thead th { background:transparent; color:var(--f1-text); font-size:.94em; vertical-align:bottom; }
    .compare thead th:not(:first-child)::before { content:''; display:block; margin:0 auto 6px; width:min(34px,100%); height:4px; background:var(--team-color); border-radius:3px; }
    .compare th:first-child { padding-inline-start:0; width:40%; }
    .compare td { font-weight:550; }
    .compare td[data-metric=team_points] { font-size:1.27em; font-weight:700; }
    .table-scroll { scrollbar-gutter:auto; }
    .standings th:first-child { position:sticky; inset-inline-start:0; background:var(--f1-panel); min-width:min(36cqi,9rem); border-inline-end:1px solid var(--f1-divider); }
    .standings thead th:not(:first-child) { min-width:6.25rem; padding:0; }
    .standings button { width:100%; min-width:min-content; overflow-wrap:normal; border:0; border-radius:0; font-weight:600; background:transparent; padding:7px; color:var(--f1-text); line-height:1.3; }
    .standings button:focus-visible { outline-offset:-3px; }
    .standings th[aria-sort]:not([aria-sort=none]) button { text-decoration:underline; text-underline-offset:.2em; }
    .standings th[aria-sort=ascending] button::after { content:' ↑'; }
    .standings th[aria-sort=descending] button::after { content:' ↓'; }
    .standings td[data-metric=team_points] { font-weight:700; }
    .form { table-layout:fixed; font-size:.9em; }
    .form th:first-child { width:30%; padding-inline-start:0; }
    .form :is(th,td) { padding:3px; background:transparent; border:0; }
    .form td span { display:block; border-radius:5px; background:color-mix(in srgb,var(--team-color) 12%,var(--f1-panel)); padding:6px 0; font-weight:600; }
    .gap { display:grid; gap:10px; grid-template-columns:minmax(0,1fr); }
    .details { border-top:1px solid var(--f1-divider); padding-block-start:10px; }
    .cars { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,11rem),1fr)); gap:6px 14px; margin-top:5px; }
    .cars p { font-size:.87em; }
    .cars b { font-weight:600; }
    .drivers table { table-layout:fixed; }
    .drivers h3,.form-title { font-size:.93em; margin-bottom:5px; }
    .drivers .identity { font-size:.9em; }
    @container (max-width:400px) {
      .pickers { grid-template-columns:repeat(auto-fit,minmax(min(100%,125px),1fr)); gap:6px; }
      .compare :is(th,td) { padding-inline:3px; font-size:max(.83em,12px); }
      .compare thead th { font-size:max(.8em,12px); }
      .compare th:first-child { width:35%; }
      .compare:has(.pit-sample) th:first-child { width:31%; }
      .compare th:has(.pit-sample) { padding-inline:1px; }
      .compare td[data-metric=team_points] { font-size:1.05em; }
      .form :is(th,td) { padding:2px; }
      .standings thead th:not(:first-child) { min-width:4.5rem; }
      .standings button { padding-inline:5px; }
      .identity { gap:5px; }
    }
    .pit-form { display:flex; flex-wrap:wrap; gap:4px; justify-content:flex-end; white-space:normal; }
    .pit-form span { display:grid; min-width:0; padding:2px 4px; border-inline-start:2px solid var(--team-color); }
    .standings .pit-form { min-width:12rem; max-width:22rem; }
    .pit-sample { display:block; font-size:.8em; font-weight:400; white-space:normal; color:var(--f1-muted); }
    @media(forced-colors:active) { .identity::before,.compare thead th:not(:first-child)::before { background:CanvasText; } }
  `];

  get language() { return this.settings?.language ?? 'en'; }
  w(key, args) { return words(this.language, key, args); }
  willUpdate() {
    if (this.session !== this.model?.season || !this.module?.options.show_rounds) {
      this.expanded = false;
      this.round = null;
      this.session = this.model?.season;
    }
    if (this.formatLanguage !== this.language) {
      this.formatLanguage = this.language;
      this.numbers = new Intl.NumberFormat(this.language, { maximumFractionDigits: 2 });
      this.percentages = new Intl.NumberFormat(this.language, { style: 'percent', maximumFractionDigits: 1 });
      this.pitSeconds = new Intl.NumberFormat(this.language, { minimumFractionDigits: 2, maximumFractionDigits: 4 });
      this.seconds = new Intl.NumberFormat(this.language, { minimumFractionDigits: 3, maximumFractionDigits: 3 });
    }
  }
  choose(value) {
    this.dispatchEvent(new CustomEvent('f1-module-choice', {
      bubbles: true, composed: true, detail: { module: this.module.id, key: 'team_options', value },
    }));
  }
  number(value) { return Number.isFinite(value) ? this.numbers.format(value) : '—'; }
  percentage(value) { return Number.isFinite(value) ? this.percentages.format(value / 100) : '—'; }
  position(value) { return this.w('modular.team_view_position', { position: this.number(value) }); }
  roundLabel(round) { return this.w('modular.team_view_round', { round }); }
  metricLabel(id) {
    if (id === 'team_points' && this.model.period !== 'season') return this.w('modular.team_view_points');
    return label(FIELDS[id], this.language);
  }
  metric(row, id) {
    const value = row.stats[id];
    if (id === 'team_pit_form' && Array.isArray(value)) {
      return html`<div class="pit-form">${value.map((time, index) => html`<span>
        <small>${this.roundLabel(this.model.rounds[index].round)}</small>
        ${Number.isFinite(time) ? this.w('modular.archive_pits_seconds', { value: this.pitSeconds.format(time) }) : '—'}
      </span>`)}</div>`;
    }
    let formatted = this.number(value);
    if (Number.isFinite(value)) {
      if (id.startsWith('team_pit_') && FIELDS[id].unit === 's') {
        const sign = id === 'team_pit_gap' && value > 0 ? '+' : '';
        formatted = this.w('modular.archive_pits_seconds', { value: sign + this.pitSeconds.format(value) });
      }
      if (FIELDS[id].unit === '%') formatted = this.percentage(value);
      if (id === 'team_qualifying_gap') formatted = this.w('modular.team_view_gap', { seconds: this.seconds.format(value) });
      if (id === 'team_position' || id === 'team_best_finish') formatted = this.position(value);
      if (id === 'team_qualifying_gain' && value > 0) formatted = `+${formatted}`;
    }
    const unclear = id === 'team_sprint_dnf' ? row.stats.team_sprint_unknown
      : ['team_dnf', 'team_double_dnf', 'team_finish_rate', 'team_finish_streak'].includes(id) ? row.stats.team_unknown : 0;
    const weekend = id === 'team_best_weekend' ? row.best_weekend : id === 'team_worst_weekend' ? row.worst_weekend : null;
    const count = row.samples[id];
    const expected = id === 'team_fastest_laps' ? row.rounds.length * 2 :
      id.startsWith('team_sprint_') ? row.rounds.filter(item => item.sprint_scheduled).length : row.rounds.length;
    const sample = Number.isFinite(count) && count > 0 && (alwaysShowSample.has(id) || count < expected);
    return html`${formatted}${weekend ? html`<small>${this.roundLabel(weekend.round)}</small>` : ''}
      ${sample ? html`<small>${this.w('modular.team_view_samples', { count })}</small>` : ''}
      ${unclear ? html`<small>${this.w('modular.team_view_unknown', { count: unclear })}</small>` : ''}`;
  }
  color(row) {
    return `--team-color:${this.module.options.team_colors !== false && this.settings?.appearance?.team_colors !== false &&
      /^#[\da-f]{6}$/i.test(row.color) ? row.color : 'var(--f1-border)'}`;
  }
  picker(key, title, value, options, action) {
    return html`<label><span>${title}</span>
      <select aria-label=${title} data-focus=${`team-${key}`} .value=${String(value)} @change=${event => action(event.target.value)}>
        ${options.map(([id, name]) => html`<option value=${String(id)} .selected=${String(id) === String(value)}>${name}</option>`)}
      </select></label>`;
  }
  selector() {
    const { teams, rows, selected, allRounds, period } = this.model;
    const options = this.module.options;
    const showTeams = options.show_selector && teams.length > 0;
    const showPeriod = options.show_period && allRounds.length > 0;
    if (!showTeams && !showPeriod) return '';
    const chosen = selected.filter(id => teams.some(team => team.id === id));
    const ids = [...new Set([...chosen, ...rows.map(row => row.id), ...teams.map(team => team.id)])];
    const mode = !selected.length ? 'all' : selected.length === 1 ? 'single' : 'compare';
    const choose = next => this.choose({ selected: next, presentation: 'auto' });
    const roundOptions = allRounds.map(item => [item.round, [item.round, item.race_name].filter(Boolean).join(' · ')]);
    return html`<div class="controls" part="team-controls">
      ${showTeams ? html`<div class="modes" role="group" aria-label=${this.w('legacy.modular.teams')}>
        <button data-selection="single" aria-pressed=${String(mode === 'single')} @click=${() => choose(ids.slice(0, 1))}>${this.w('modular.team_view_single')}</button>
        <button data-selection="compare" aria-pressed=${String(mode === 'compare')} ?disabled=${teams.length < 2}
          @click=${() => choose(mode === 'compare' && chosen.length >= 2 ? selected : ids.slice(0, 2))}>${this.w('modular.team_view_compare')}</button>
        <button data-selection="all" aria-pressed=${String(mode === 'all')} @click=${() => choose([])}>${this.w('modular.team_view_all', { count: teams.length })}</button>
      </div>` : ''}
      ${showTeams && mode === 'compare' ? html`<details part="team-picker">
        <summary>${this.w('modular.team_view_choices', { count: chosen.length })}</summary>
        ${chosen.length <= 2 ? html`<small>${this.w('modular.team_view_minimum')}</small>` : ''}
        <div class="choices">${repeat(teams, team => team.id, team => html`<label>
          <input type="checkbox" data-team-toggle=${team.id} .checked=${chosen.includes(team.id)}
            ?disabled=${chosen.length <= 2 && chosen.includes(team.id)}
            @change=${event => this.choose({ selected: event.target.checked ? [...chosen, team.id] : chosen.filter(id => id !== team.id) })}>
          ${team.name}</label>`)}</div>
      </details>` : ''}
      <div class="pickers">
        ${showTeams && mode === 'single' ? this.picker('single', this.w('modular.choose_a_team'), chosen[0] ?? '',
          [...(chosen.length ? [] : [['', this.w('modular.saved_selection_unavailable')]]), ...teams.map(item => [item.id, item.name])], id => { if (id) this.choose({ selected: [id] }); }) : ''}
        ${showPeriod ? this.picker('period', this.w('modular.team_view_period'), period,
          MODULES.team_statistics.options.period.values.map(id => [id, this.w(`modular.team_period_${id}`)]), id => this.choose({ period: id })) : ''}
      </div>
      ${showPeriod && period === 'custom' ? html`<div class="pickers">
        ${this.picker('start', this.w('legacy.modular.first_round'), options.start_round, [['', this.w('legacy.modular.first_round')], ...roundOptions],
          start_round => this.choose({ start_round }))}
        ${this.picker('end', this.w('legacy.modular.last_round'), options.end_round, [['', this.w('legacy.modular.last_round')], ...roundOptions],
          end_round => this.choose({ end_round }))}
      </div>` : ''}
    </div>`;
  }
  notices(fields) {
    const { missingSources, incompleteGroups, missingTeams, rounds, allRounds, standingsRound, period, sprintScheduled } = this.model;
    const notes = [];
    const sourceList = keys => keys.map(key => this.w(sourceLabels[key])).join(', ');
    if (rounds.length && period !== 'season') {
      notes.push(rounds.length === 1 ? this.roundLabel(rounds[0].round) :
        this.w('modular.team_view_range', { first: rounds[0].round, last: rounds.at(-1).round }));
    }
    if (period === 'season' && standingsRound && standingsRound !== allRounds.at(-1)?.round &&
      fields.some(id => FIELDS[id].source === 'constructor_standings')) {
      notes.push(this.w('modular.team_view_standings_round', { round: standingsRound }));
    }
    if (missingTeams.length) {
      const teams = missingTeams.join(', ');
      notes.push(this.w('modular.team_view_missing', { teams }));
    }
    if (missingSources.length) notes.push(this.w('modular.team_view_unavailable', { sources: sourceList(missingSources) }));
    if (incompleteGroups.length) notes.push(this.w('modular.team_view_incomplete', { sources: sourceList(incompleteGroups) }));
    if (sprintScheduled === false && fields.some(id => id.startsWith('team_sprint_'))) notes.push(this.w('modular.team_view_no_sprints'));
    return notes.length ? html`<div class="notes" part="team-coverage" role="status">${notes.map(note => html`<p>${note}</p>`)}</div>` : '';
  }
  pitSample(row) {
    return row.pits ? html`<small class="pit-sample">${this.w('modular.pit_samples', row.pits)}</small>` : '';
  }
  profile(row, fields) {
    return html`<section class="profile" part="team-profile" data-team=${row.id} style=${this.color(row)}>
      <h3 class="identity">${row.name}</h3>${this.pitSample(row)}
      <dl class="metrics">${fields.map(id => html`<div><dt>${this.metricLabel(id)}</dt><dd data-metric=${id}>${this.metric(row, id)}</dd></div>`)}</dl>
    </section>`;
  }
  comparison(rows, fields) {
    return html`<div part="team-comparison"><table class="compare" aria-label=${this.w('modular.comparison')}>
      <thead><tr><th scope="col">${this.w('modular.team_view_metric')}</th>
        ${rows.map(row => html`<th scope="col" data-team=${row.id} style=${this.color(row)}>${row.name}${this.pitSample(row)}</th>`)}</tr></thead>
      <tbody>${fields.map(id => html`<tr><th scope="row">${this.metricLabel(id)}</th>
        ${rows.map(row => html`<td data-team=${row.id} data-metric=${id}>${this.metric(row, id)}</td>`)}</tr>`)}</tbody>
    </table></div>`;
  }
  sortHeader(id) {
    if (!FIELDS[id].sortable) return html`<th scope="col">${this.metricLabel(id)}</th>`;
    const { sort, direction } = this.model;
    const asc = id === sort ? direction !== 'asc' : ascending.has(id);
    return html`<th scope="col" aria-sort=${id !== sort ? 'none' : direction === 'asc' ? 'ascending' : 'descending'}>
      <button data-sort=${id} aria-label=${this.w('modular.team_view_sort', { metric: this.metricLabel(id) })}
        @click=${() => this.choose({ sort: id, direction: asc ? 'asc' : 'desc' })}>${this.metricLabel(id)}</button>
    </th>`;
  }
  standings(rows, fields) {
    const title = this.w('modular.team_view_results');
    return html`<div class="table-scroll" part="team-table" role="region" aria-label=${title} tabindex="0">
      <table class="standings" part="table" aria-label=${title}>
        <thead><tr><th scope="col">${this.w('legacy.modular.team')}</th>${fields.map(id => this.sortHeader(id))}</tr></thead>
        <tbody>${repeat(rows, row => row.id, row => html`<tr data-team=${row.id} style=${this.color(row)}>
          <th scope="row"><span class="identity">${row.name}</span>${this.pitSample(row)}</th>
          ${fields.map(id => html`<td data-metric=${id}>${this.metric(row, id)}</td>`)}</tr>`)}</tbody>
      </table>
    </div>`;
  }
  form(rows) {
    const recent = this.model.rounds.slice(-5);
    const title = this.w('modular.team_view_form');
    return html`<section part="team-form"><h3 class="form-title">${title}</h3>
      <table class="form" aria-label=${title}>
        <thead><tr><th scope="col">${this.w('legacy.modular.team')}</th>${recent.map(item =>
          html`<th scope="col" title=${item.race_name ?? ''}>${this.roundLabel(item.round)}<span class="sr"> ${item.race_name}</span></th>`)}</tr></thead>
        <tbody>${repeat(rows, row => row.id, row => html`<tr data-team=${row.id} style=${this.color(row)}>
          <th scope="row"><span class="identity">${row.name}</span></th>
          ${row.rounds.slice(-5).map(item => html`<td data-round=${item.round}><span>${this.number(item.gp_points)}</span></td>`)}
        </tr>`)}</tbody>
      </table></section>`;
  }
  drivers(rows) {
    const title = this.w('modular.team_view_drivers');
    return html`<section class="drivers gap" part="team-drivers"><h3>${title}</h3>
      ${repeat(rows, row => row.id, row => html`<table aria-label=${`${row.name} · ${title}`} data-team=${row.id}>
        <thead><tr><th scope="col"><span class="identity" style=${this.color(row)}>${row.name}</span></th>
          <th scope="col">${this.w('legacy.modular.points')}</th><th scope="col">${this.w('modular.team_view_driver_share')}</th></tr></thead>
        <tbody>${row.drivers.map(driver => html`<tr><th scope="row">${driver.code || driver.id}</th>
          <td>${this.number(driver.points)}</td><td>${this.percentage(driver.share)}</td></tr>`)}</tbody>
      </table>`)}</section>`;
  }
  carResult(car) {
    const result = [];
    if (Number.isFinite(car.position)) result.push(this.position(car.position));
    if (statusLabels[car.status]) result.push(this.w(statusLabels[car.status]));
    if (!result.length) result.push(this.w('modular.team_view_not_classified'));
    return html`<p><b>${car.code || car.id}</b> · ${result.join(' · ')} · ${this.w('modular.team_view_points_unit', { points: this.number(car.points) })}</p>`;
  }
  roundResults(rows) {
    const { rounds } = this.model;
    const selected = rounds.find(item => item.round === this.round) ?? rounds.at(-1);
    const choices = rounds.map(item => [item.round, [item.round, item.race_name].filter(Boolean).join(' · ')]);
    return html`<section class="gap" part="team-results">
      <button data-focus="team-rounds" aria-controls="team-rounds" aria-expanded=${String(Boolean(this.expanded))}
        @click=${() => { this.expanded = !this.expanded; }}>${this.w(this.expanded ? 'modular.duel_hide_rounds' : 'modular.duel_show_rounds')}</button>
      <div id="team-rounds" ?hidden=${!this.expanded}>${this.expanded ? html`<div class="gap" role="group" aria-label=${this.w('modular.team_view_rounds')}>
        <div class="pickers">${this.picker('round', this.w('modular.round'), selected.round, choices, id => { this.round = Number(id); })}</div>
        ${repeat(rows, row => row.id, row => {
          const item = row.rounds.find(round => round.round === selected.round);
          if (!item) return '';
          return html`<section class="details" data-team=${row.id} data-round=${item.round}>
            <h3 class="identity" style=${this.color(row)}>${row.name}</h3>
            <div class="cars">${['gp', 'sprint'].map(key => {
              if (key === 'sprint' && !item.sprint.length && !item.sprint_scheduled) return '';
              return html`<div><small>${this.w(key === 'gp' ? 'modular.grand_prix' : 'legacy.modular.sprint')}</small>
                ${item[key].length ? item[key].map(car => this.carResult(car)) : html`<p>${this.w('modular.duel_section_unavailable')}</p>`}</div>`;
            })}</div>
          </section>`;
        })}
      </div>` : ''}</div></section>`;
  }
  render() {
    if (!this.model || !this.module) return '';
    const { rows, rounds, presentation, invalidRange, period } = this.model;
    const { fields, options } = this.module;
    const visible = this.model.visibleFields;
    let message;
    if (invalidRange) message = 'modular.team_view_range_error';
    else if (!rounds.length && !rows.some(row => visible.some(id => Number.isFinite(row.stats[id])))) {
      message = this.model.missingSources.includes('team_gp_stats') ? 'modular.duel_section_unavailable' : 'modular.duel_no_rounds';
    }
    else if (!rows.length) message = 'modular.no_competitors_match_this_selection';
    else if (!visible.length) message = period !== 'season' && fields.includes('team_position')
      ? 'modular.team_position_season_only' : 'modular.choose_fields_in_the_editor';
    return html`<div class="content">
      ${this.selector()}
      ${this.notices(visible)}
      ${message ? html`<p class="empty" part="empty-state">${this.w(message)}</p>` : html`
        ${presentation === 'profile' ? repeat(rows, row => row.id, row => this.profile(row, visible))
          : presentation === 'comparison' ? this.comparison(rows, visible) : this.standings(rows, visible)}
        ${options.show_form && rounds.length ? this.form(rows) : ''}
        ${options.show_drivers && rounds.length ? this.drivers(rows) : ''}
        ${options.show_rounds && rounds.length ? this.roundResults(rows) : ''}
      `}
    </div>`;
  }
}
if (!customElements.get('f1-team-statistics-view')) customElements.define('f1-team-statistics-view', F1TeamStatisticsView);
