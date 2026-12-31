import React, {useId, useRef, useState} from 'react';
import Link from '@docusaurus/Link';
import useBaseUrl from '@docusaurus/useBaseUrl';
import {entityCatalog, getEntityReference} from '@site/src/data/docsCatalog';
import styles from './styles.module.css';

function searchText(value) {
  return value.toLowerCase().replace(/[._-]+/g, ' ').trim();
}

function matches(query, fields) {
  const text = searchText(fields.join(' '));
  return searchText(query).split(/\s+/).every(term => text.includes(term));
}

export function EntityMeta({id}) {
  const entry = getEntityReference(id);
  if (!entry) return null;
  return (
    <div className={styles.entityMeta}>
      <p><strong>Standard {entry.entityIds.length === 1 ? 'entity ID' : 'entity IDs'}</strong>{' '}{entry.entityIds.map(entityId => <code key={entityId}>{entityId}</code>)}</p>
      <p><Link to={entry.scope === 'replay' ? '/features/replay-mode#replay-marshal-flags' : entry.scope === 'live' ? '/entities/live-data#availability-model' : '/entities/static-data'}>{entry.availability}</Link><span aria-hidden="true"> · </span><Link to="/reference/overview#entity-ids">Your IDs may differ</Link></p>
    </div>
  );
}

export function RelatedReferences({id}) {
  const entry = getEntityReference(id);
  if (!entry?.related?.length) return null;
  return <ul className={styles.relatedReferences}>{entry.related.map(link => <li key={link.href}><Link to={link.href}>{link.label}</Link></li>)}</ul>;
}

export function EntityCatalog({scope, children}) {
  const id = useId();
  const search = useRef(null);
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('All topics');
  const [availability, setAvailability] = useState('All data sources');
  const topicOrder = ['Schedule and weather', 'Session and track', 'Drivers and timing', 'Results and championship', 'Officials and incidents'];
  const entries = entityCatalog.filter(entry => !scope || entry.scope === scope).sort((first, second) => (
    topicOrder.indexOf(first.category) - topicOrder.indexOf(second.category)
    || first.title.localeCompare(second.title, 'en')
  ));
  // Literal MDX anchors stay discoverable by Docusaurus; place them at their matching result.
  const anchorIds = React.Children.toArray(children).filter(React.isValidElement).map(child => child.props.id).filter(Boolean);
  const slug = value => value.toLowerCase().replace(/[^a-z0-9 _-]/g, '').replace(/ /g, '-');
  const anchorsFor = entry => anchorIds.filter(anchor => anchor === entry.id
    || (entry.id === 'starting-grid' && ['grid-context-and-source', 'weekend-flow'].includes(anchor))
    || (anchor === slug(entry.category) && entries.find(item => item.category === entry.category)?.id === entry.id));
  const categories = [...new Set(entries.map(entry => entry.category))];
  const sources = [...new Set(entries.map(entry => entry.availability))];
  const visible = entries.filter(entry => (
    (category === 'All topics' || entry.category === category)
    && (availability === 'All data sources' || entry.availability === availability)
    && matches(query, [entry.title, entry.description, entry.category, entry.availability, entry.keywords, ...entry.entityIds])
  ));
  const filtered = query.trim() || category !== 'All topics' || availability !== 'All data sources';
  return (
    <section className={styles.entityCatalogue} aria-label="Entity reference catalogue">
      <div className={styles.catalogControls}>
        <div className={styles.catalogSearch}><label htmlFor={`${id}-search`}>Find an entity or attribute</label><input ref={search} id={`${id}-search`} type="search" value={query} onChange={event => setQuery(event.target.value)} placeholder="Try yellow, weather, f1_pitstops…" /></div>
        <div><label htmlFor={`${id}-topic`}>Topic</label><select id={`${id}-topic`} value={category} onChange={event => setCategory(event.target.value)}><option>All topics</option>{categories.map(item => <option key={item}>{item}</option>)}</select></div>
        <div><label htmlFor={`${id}-source`}>Data source</label><select id={`${id}-source`} value={availability} onChange={event => setAvailability(event.target.value)}><option>All data sources</option>{sources.map(item => <option key={item}>{item}</option>)}</select></div>
      </div>
      <div className={styles.catalogSummary}><p className={styles.count} role="status">{visible.length} of {entries.length} entity references</p>{filtered && <button type="button" onClick={() => {search.current?.focus(); setQuery(''); setCategory('All topics'); setAvailability('All data sources');}}>Clear filters</button>}</div>
      {visible.length === 0 ? (
        <p>No matching entities. Try a shorter term or clear the filters.</p>
      ) : (
        <ul className={styles.entityList} role="list">
          {visible.map(entry => (
            <li key={entry.id}>
              {anchorsFor(entry).map(anchor => <Link key={anchor} id={anchor} aria-hidden="true" className={styles.catalogAnchor} />)}
              <article>
                <div className={styles.entityCardHeader}>
                  <h3><Link to={entry.href}>{entry.title}</Link></h3>
                  <span className={styles.sourceLabel}>{entry.availability}</span>
                </div>
                <p>{entry.description}</p>
                <div className={styles.entityIds}>
                  {entry.entityIds.map(entityId => <code key={entityId}>{entityId}</code>)}
                </div>
              </article>
            </li>
          ))}
        </ul>
      )}
      <p className={styles.catalogNote}>Data-source labels are a starting point. Each reference keeps its exact session requirements, unavailable states and exceptions.</p>
    </section>
  );
}

export function Figure({src, alt, caption, width, height, enlarge = true}) {
  const imageUrl = useBaseUrl(src);
  const picture = <img src={imageUrl} alt={alt} width={width} height={height} loading="lazy" decoding="async" />;
  return (
    <figure className={styles.figure}>
      {enlarge ? <a href={imageUrl} target="_blank" rel="noreferrer" aria-label={`Open full-size image: ${alt} (new tab)`}>{picture}</a> : picture}
      {(caption || enlarge) && <figcaption>{caption}{enlarge && <span className={styles.imageHint}>Select the image to open it full size.</span>}</figcaption>}
    </figure>
  );
}

export function ModuleCatalog({cards}) {
  const id = useId();
  const search = useRef(null);
  const [category, setCategory] = useState('');
  const [query, setQuery] = useState('');
  const topics = [...new Set(cards.map(card => card.category))];
  const visible = cards.filter(card =>
    (!category || card.category === category)
    && matches(query, [card.id, card.title, card.category, card.description,
      card.keywords, ...card.sources, ...card.availability])
  );

  return (
    <section className={styles.catalogue} aria-label="Dashboard module catalogue">
      <div className={styles.cardFinderControls}>
        <div>
          <label htmlFor={`${id}-search`}>Find a module</label>
          <input ref={search} id={`${id}-search`} type="search" value={query} onChange={event => setQuery(event.target.value)} placeholder="Try radio, leaderboard, strategy…" />
        </div>
        <div>
          <label htmlFor={`${id}-topic`}>Module topic</label>
          <select id={`${id}-topic`} value={category} onChange={event => setCategory(event.target.value)}>
            <option value="">All modules</option>
            {topics.map(topic => <option key={topic}>{topic}</option>)}
          </select>
        </div>
      </div>
      <div className={styles.catalogSummary}>
        <p className={styles.count} role="status">{visible.length} of {cards.length} modules</p>
        {(query || category) && <button type="button" onClick={() => {search.current?.focus(); setQuery(''); setCategory('');}}>Clear filters</button>}
      </div>
      {visible.length === 0 && <p>No matching modules. Try a shorter term or clear the filters.</p>}
      <div className={styles.moduleList}>
        {visible.map(card => (
          <article key={card.id}>
            <h3><Link to={card.href}>{card.title}</Link></h3>
            <div>
              <p>{card.description}</p>
              <span className={styles.sourceLabel}>{card.availability.join(' · ')}</span>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}

export function DelayDemo({id = 'live-delay-example'}) {
  const [delay, setDelay] = useState(30);
  return (
    <section className={styles.delay} aria-labelledby={`${id}-title`}>
      <span id="_R_5a7dalbah_" aria-hidden="true" />
      <span id="_R_5a7dalbah_-title" aria-hidden="true" />
      <div className={styles.eyebrow}>Try an example</div>
      <h3 id={`${id}-title`}>Same moment. Same reaction.</h3>
      <p>A flag changes at the circuit. Your broadcast shows it later. Live Delay holds the Home Assistant update for the number of seconds you choose.</p>
      <label className={styles.sliderLabel} htmlFor={id}>Example broadcast delay <output htmlFor={id}>{delay} seconds</output></label>
      <input id={id} className={styles.slider} type="range" min="0" max="90" step="5" value={delay} onChange={event => setDelay(Number(event.target.value))} />
      <div className={styles.timeline} aria-hidden="true">
        <div className={styles.timelineRow}><span>At the circuit</span><div className={styles.track}><i className={styles.event} style={{left: '0%'}} /></div><b>0 s</b></div>
        <div className={styles.timelineRow}><span>On your TV</span><div className={styles.track}><i className={styles.event} style={{left: `${delay}%`}} /></div><b>+{delay} s</b></div>
        <div className={styles.timelineRow}><span>In your home</span><div className={styles.track}><i className={styles.homeEvent} style={{left: `${delay}%`}} /></div><b>+{delay} s</b></div>
      </div>
      <p className={styles.delayResult} role="status">With a {delay}-second delay, the TV picture and Home Assistant update both arrive {delay === 0 ? 'at the circuit event time' : `${delay} seconds after the circuit event`}.</p>
      <p className={styles.note}>Illustration only. This does not measure your broadcast or change Home Assistant. Replay uses its own playback controls.</p>
    </section>
  );
}

export function FlowSteps({steps, label = 'Steps at a glance'}) {
  return (
    <ol className={styles.flowSteps} aria-label={label}>
      {steps.map((step, index) => <li key={step.title}><span className={styles.stepNumber} aria-hidden="true">{String(index + 1).padStart(2, '0')}</span><div><strong>{step.title}</strong><p>{step.description}</p></div></li>)}
    </ol>
  );
}

const blueprintFlags = [
  {code: 'CLEAR', title: 'Track clear', description: 'Normal racing conditions', color: 'green'},
  {code: 'YELLOW', title: 'Yellow flag', description: 'Caution or a hazard on track', color: 'yellow'},
  {code: 'RED', title: 'Red flag', description: 'Session stopped', color: 'red'},
  {code: 'VSC', title: 'Virtual Safety Car', description: 'Virtual Safety Car deployed', color: 'yellow'},
  {code: 'SC', title: 'Safety Car', description: 'Safety Car deployed', color: 'red'},
];

export function FlagLegend() {
  return (
    <figure className={styles.flagLegend}>
      <figcaption>Track status → default blueprint light color</figcaption>
      <dl>{blueprintFlags.map(flag => <div key={flag.code}><dt><span className={`${styles.flagSwatch} ${styles[flag.color]}`}>{flag.code}</span><strong>{flag.title}</strong></dt><dd>{flag.description}<small>Default light: {flag.color}</small></dd></div>)}</dl>
      <p>These are the blueprint’s default light colors. You can change them and choose steady light, timed flashing or restoration behavior in the automation settings.</p>
    </figure>
  );
}
