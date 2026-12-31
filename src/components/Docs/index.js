import {translate} from '@docusaurus/Translate';
import React, {useId, useRef, useState} from 'react';
import Link from '@docusaurus/Link';
import useBaseUrl from '@docusaurus/useBaseUrl';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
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
      <p><strong>{translate({id: "website.ef6691545d2c5523", message: "Standard"})} {entry.entityIds.length === 1 ? translate({id: "website.ca5f7f1d08c4e72c", message: "entity ID"}) : translate({id: "website.bbf9d611e52d2c87", message: "entity IDs"})}</strong>{' '}{entry.entityIds.map(entityId => <code key={entityId}>{entityId}</code>)}</p>
      <p><Link to={entry.scope === 'replay' ? '/features/replay-mode#replay-marshal-flags' : entry.scope === 'live' ? '/entities/live-data#availability-model' : '/entities/static-data'}>{entry.availability}</Link><span aria-hidden="true"> · </span><Link to="/reference/overview#entity-ids">{translate({id: "website.ab403389d4230e90", message: "Your IDs may differ"})}</Link></p>
    </div>
  );
}

export function RelatedReferences({id}) {
  const entry = getEntityReference(id);
  if (!entry?.related?.length) return null;
  return <ul className={styles.relatedReferences}>{entry.related.map(link => <li key={link.href}><Link to={link.href}>{link.label}</Link></li>)}</ul>;
}

export function EntityCatalog({scope, children}) {
  const {i18n: {currentLocale}} = useDocusaurusContext();
  const id = useId();
  const search = useRef(null);
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState(translate({id: "website.29366ff59789ad75", message: "All topics"}));
  const [availability, setAvailability] = useState(translate({id: "website.55a4d4564b77df91", message: "All data sources"}));
  const topicOrder = [translate({id: "website.15ce9f64e1e01b23", message: "Schedule and weather"}), translate({id: "website.81c5150c385ea40e", message: "Session and track"}), translate({id: "website.bf6ceb83a5bc999d", message: "Drivers and timing"}), translate({id: "website.76070922e65f97a9", message: "Results and championship"}), translate({id: "website.d18f8cce2035ca45", message: "Officials and incidents"})];
  const entries = entityCatalog.filter(entry => !scope || entry.scope === scope).sort((first, second) => (
    topicOrder.indexOf(first.category) - topicOrder.indexOf(second.category)
    || first.title.localeCompare(second.title, currentLocale)
  ));
  // Literal MDX anchors stay discoverable by Docusaurus; place them at their matching result.
  const anchorIds = React.Children.toArray(children).filter(React.isValidElement).map(child => child.props.id).filter(Boolean);
  const slug = value => value.toLowerCase().replace(/[^a-z0-9 _-]/g, '').replace(/ /g, '-');
  const anchorsFor = entry => anchorIds.filter(anchor => anchor === entry.id
    || (entry.id === 'starting-grid' && ['grid-context-and-source', 'weekend-flow'].includes(anchor))
    || (anchor === slug(entry.anchorCategory || entry.category) && entries.find(item => item.category === entry.category)?.id === entry.id));
  const categories = [...new Set(entries.map(entry => entry.category))];
  const sources = [...new Set(entries.map(entry => entry.availability))];
  const visible = entries.filter(entry => (
    (category === translate({id: "website.29366ff59789ad75", message: "All topics"}) || entry.category === category)
    && (availability === translate({id: "website.55a4d4564b77df91", message: "All data sources"}) || entry.availability === availability)
    && matches(query, [entry.title, entry.description, entry.category, entry.availability, entry.keywords, ...entry.entityIds])
  ));
  const filtered = query.trim() || category !== translate({id: "website.29366ff59789ad75", message: "All topics"}) || availability !== translate({id: "website.55a4d4564b77df91", message: "All data sources"});
  return (
    <section className={styles.entityCatalogue} aria-label={translate({id: "website.35d1f692cbc1ba5d", message: "Entity reference catalogue"})}>
      <div className={styles.catalogControls}>
        <div className={styles.catalogSearch}><label htmlFor={`${id}-search`}>{translate({id: "website.71bc478833f1d9af", message: "Find an entity or attribute"})}</label><input ref={search} id={`${id}-search`} type="search" value={query} onChange={event => setQuery(event.target.value)} placeholder={translate({id: "website.50ec0ada854b761f", message: "Try yellow, weather, f1_pitstops…"})} /></div>
        <div><label htmlFor={`${id}-topic`}>{translate({id: "website.7e61847d61d65d9e", message: "Topic"})}</label><select id={`${id}-topic`} value={category} onChange={event => setCategory(event.target.value)}><option>{translate({id: "website.29366ff59789ad75", message: "All topics"})}</option>{categories.map(item => <option key={item}>{item}</option>)}</select></div>
        <div><label htmlFor={`${id}-source`}>{translate({id: "website.548c5b4d99727c76", message: "Data source"})}</label><select id={`${id}-source`} value={availability} onChange={event => setAvailability(event.target.value)}><option>{translate({id: "website.55a4d4564b77df91", message: "All data sources"})}</option>{sources.map(item => <option key={item}>{item}</option>)}</select></div>
      </div>
      <div className={styles.catalogSummary}><p className={styles.count} role="status">{visible.length} {translate({id: "website.28391d3bc64ec15c", message: "of"})} {entries.length} {translate({id: "website.7f427eee80d717de", message: "entity references"})}</p>{filtered && <button type="button" onClick={() => {search.current?.focus(); setQuery(''); setCategory(translate({id: "website.29366ff59789ad75", message: "All topics"})); setAvailability(translate({id: "website.55a4d4564b77df91", message: "All data sources"}));}}>{translate({id: "website.7179ea0035fca783", message: "Clear filters"})}</button>}</div>
      {visible.length === 0 ? (
        <p>{translate({id: "website.8fe063797f0000e3", message: "No matching entities. Try a shorter term or clear the filters."})}</p>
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
      <p className={styles.catalogNote}>{translate({id: "website.ab578d0ac13a7a09", message: "Data-source labels are a starting point. Each reference keeps its exact session requirements, unavailable states and exceptions."})}</p>
    </section>
  );
}

export function Figure({src, alt, caption, width, height, enlarge = true}) {
  const imageUrl = useBaseUrl(src);
  const picture = <img src={imageUrl} alt={alt} width={width} height={height} loading="lazy" decoding="async" />;
  return (
    <figure className={styles.figure}>
      {enlarge ? <a href={imageUrl} target="_blank" rel="noreferrer" aria-label={translate({id: "website.fullSizeImage", message: "Open full-size image: {alt} (new tab)"}, {alt})}>{picture}</a> : picture}
      {(caption || enlarge) && <figcaption>{caption}{enlarge && <span className={styles.imageHint}>{translate({id: "website.5f01a6b6386c2fcc", message: "Select the image to open it full size."})}</span>}</figcaption>}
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
    <section className={styles.catalogue} aria-label={translate({id: "website.4937a9b2f203ef56", message: "Dashboard module catalogue"})}>
      <div className={styles.cardFinderControls}>
        <div>
          <label htmlFor={`${id}-search`}>{translate({id: "website.36f3a6809445ac78", message: "Find a module"})}</label>
          <input ref={search} id={`${id}-search`} type="search" value={query} onChange={event => setQuery(event.target.value)} placeholder={translate({id: "website.ee91b502b65d71a4", message: "Try radio, leaderboard, strategy…"})} />
        </div>
        <div>
          <label htmlFor={`${id}-topic`}>{translate({id: "website.dd57d9274ded468e", message: "Module topic"})}</label>
          <select id={`${id}-topic`} value={category} onChange={event => setCategory(event.target.value)}>
            <option value="">{translate({id: "website.ae390de39ea17829", message: "All modules"})}</option>
            {topics.map(topic => <option key={topic}>{topic}</option>)}
          </select>
        </div>
      </div>
      <div className={styles.catalogSummary}>
        <p className={styles.count} role="status">{visible.length} {translate({id: "website.28391d3bc64ec15c", message: "of"})} {cards.length} {translate({id: "website.fbc6c1d4c3b6db8f", message: "modules"})}</p>
        {(query || category) && <button type="button" onClick={() => {search.current?.focus(); setQuery(''); setCategory('');}}>{translate({id: "website.7179ea0035fca783", message: "Clear filters"})}</button>}
      </div>
      {visible.length === 0 && <p>{translate({id: "website.072baafe66664875", message: "No matching modules. Try a shorter term or clear the filters."})}</p>}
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
      <div className={styles.eyebrow}>{translate({id: "website.2530c04512b78dcc", message: "Try an example"})}</div>
      <h3 id={`${id}-title`}>{translate({id: "website.3b738f991e149173", message: "Same moment. Same reaction."})}</h3>
      <p>{translate({id: "website.ddf9a7bee6a3528e", message: "A flag changes at the circuit. Your broadcast shows it later. Live Delay holds the Home Assistant update for the number of seconds you choose."})}</p>
      <label className={styles.sliderLabel} htmlFor={id}>{translate({id: "website.416613ca24ba832d", message: "Example broadcast delay"})} <output htmlFor={id}>{delay} {translate({id: "website.59f006d63bd009b7", message: "seconds"})}</output></label>
      <input id={id} className={styles.slider} type="range" min="0" max="90" step="5" value={delay} onChange={event => setDelay(Number(event.target.value))} />
      <div className={styles.timeline} aria-hidden="true">
        <div className={styles.timelineRow}><span>{translate({id: "website.dc89f2dafd27b0de", message: "At the circuit"})}</span><div className={styles.track}><i className={styles.event} style={{left: '0%'}} /></div><b>0 s</b></div>
        <div className={styles.timelineRow}><span>{translate({id: "website.57bd2108337e50be", message: "On your TV"})}</span><div className={styles.track}><i className={styles.event} style={{left: `${delay}%`}} /></div><b>+{delay} s</b></div>
        <div className={styles.timelineRow}><span>{translate({id: "website.e20650443c26cb34", message: "In your home"})}</span><div className={styles.track}><i className={styles.homeEvent} style={{left: `${delay}%`}} /></div><b>+{delay} s</b></div>
      </div>
      <p className={styles.delayResult} role="status">{translate({id: 'website.delayResult', message: 'With a {delay}-second delay, the TV picture and Home Assistant update both arrive {when}.'}, {delay, when: delay === 0 ? translate({id: 'website.delayZero', message: 'at the circuit event time'}) : translate({id: 'website.delayAfter', message: '{delay} seconds after the circuit event'}, {delay})})}</p>
      <p className={styles.note}>{translate({id: "website.640651f7a94f9d3b", message: "Illustration only. This does not measure your broadcast or change Home Assistant. Replay uses its own playback controls."})}</p>
    </section>
  );
}

export function FlowSteps({steps, label = translate({id: "website.d318a38e8d10caad", message: "Steps at a glance"})}) {
  return (
    <ol className={styles.flowSteps} aria-label={label}>
      {steps.map((step, index) => <li key={step.title}><span className={styles.stepNumber} aria-hidden="true">{String(index + 1).padStart(2, '0')}</span><div><strong>{step.title}</strong><p>{step.description}</p></div></li>)}
    </ol>
  );
}

const blueprintFlags = [
  {code: 'CLEAR', title: translate({id: "website.a4a24091f5de97ba", message: "Track clear"}), description: translate({id: "website.5d3b4a7d3d3fd948", message: "Normal racing conditions"}), color: 'green'},
  {code: 'YELLOW', title: translate({id: "website.008dadf18b9551b0", message: "Yellow flag"}), description: translate({id: "website.6d66365c4887e8b0", message: "Caution or a hazard on track"}), color: 'yellow'},
  {code: 'RED', title: translate({id: "website.98943f0922abeb98", message: "Red flag"}), description: translate({id: "website.ca2fc686e1e0fecc", message: "Session stopped"}), color: 'red'},
  {code: 'VSC', title: translate({id: "website.cc558f51d4c27ede", message: "Virtual Safety Car"}), description: translate({id: "website.537bb4b42e723fef", message: "Virtual Safety Car deployed"}), color: 'yellow'},
  {code: 'SC', title: translate({id: "website.8c5ab4afd440ec9a", message: "Safety Car"}), description: translate({id: "website.174173f3ce2645ed", message: "Safety Car deployed"}), color: 'red'},
];

export function FlagLegend() {
  const colors = {
    green: translate({id: 'website.color.green', message: 'green'}),
    yellow: translate({id: 'website.color.yellow', message: 'yellow'}),
    red: translate({id: 'website.color.red', message: 'red'}),
  };
  return (
    <figure className={styles.flagLegend}>
      <figcaption>{translate({id: "website.350efd2a56d344a2", message: "Track status → default blueprint light color"})}</figcaption>
      <dl>{blueprintFlags.map(flag => <div key={flag.code}><dt><span className={`${styles.flagSwatch} ${styles[flag.color]}`}>{flag.code}</span><strong>{flag.title}</strong></dt><dd>{flag.description}<small>{translate({id: "website.cfec72df70a5888c", message: "Default light:"})} {colors[flag.color]}</small></dd></div>)}</dl>
      <p>{translate({id: "website.81ef7a91d3722a65", message: "These are the blueprint’s default light colors. You can change them and choose steady light, timed flashing or restoration behavior in the automation settings."})}</p>
    </figure>
  );
}
