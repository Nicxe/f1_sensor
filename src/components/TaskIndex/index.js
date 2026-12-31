import React from 'react';
import Link from '@docusaurus/Link';
import Arrow from '@site/static/img/home/arrow-right.svg';
import styles from './styles.module.css';

const setup = [
  ['Install F1 Sensor', '/getting-started/installation'],
  ['Choose your settings', '/getting-started/add-integration'],
  ['Build your first dashboard', '/getting-started/first-dashboard'],
];

const groups = [
  ['guides-and-automations', 'Watch live', [
    ['Enable Live Timing', '/features/live-timing'],
    ['Sync with your TV using Live Delay', '/features/live-delay'],
    ['Follow cars on Track Map', '/features/track-map'],
    ['Listen to Team Radio', '/cards/team-radio'],
    ['Check which features need F1TV', '/features/f1tv-auth'],
  ]],
  ['watch-later', 'Watch later', [
    ['Turn on No Spoiler Mode', '/features/no-spoiler-mode'],
    ['Load a session in Replay Mode', '/features/replay-mode'],
    ['Sync a replay to a lap', '/features/replay-seeking'],
    ['Compare laps and strategy', '/features/weekend-analysis'],
    ['Find past results', '/features/historical-results'],
  ]],
  ['dashboards', 'Build a dashboard', [
    ['Find a module', '/cards/cards-overview#find-a-module'],
    ['Choose a preset', '/cards/modular#start-with-a-preset'],
    ['Change timing columns', '/cards/timing'],
    ['Arrange modules', '/cards/layout'],
    ['Replace older cards', '/cards/modular-migration'],
  ]],
  ['automations', 'Automate your home', [
    ['Change lights with track flags', '/blueprints/track-status-light'],
    ['Get Race Control notifications', '/blueprints/race-control-notifications'],
    ['Set up incident alerts', '/blueprints/incident-notifications'],
    ['Pause a replay with your TV', '/blueprints/replay-sync'],
    ['Build your own automation', '/automation'],
  ]],
  ['reference', 'Look up a value', [
    ['Find an entity ID or attribute', '/reference/overview'],
    ['Check flag and session states', '/reference/values'],
    ['Browse device triggers', '/reference/device-triggers'],
    ['Read event payloads', '/entities/events'],
    ['Compare card data and sensors', '/features/card-data-and-sensors'],
  ]],
  ['help', 'Fix a problem', [
    ['No live data', '/help/overview#no-live-updates'],
    ['Card missing after an update', '/cards/installation#card-loading-checks'],
    ['F1TV pairing failed', '/help/f1tv-token-helper#troubleshooting'],
    ['Replay session missing', '/help/overview#a-replay-session-is-missing'],
    ['Get help', '/help/contact'],
  ]],
];

export default function TaskIndex() {
  return (
    <nav className={styles.tasks} aria-label="Documentation by task">
      <section id="get-started" className={styles.start}>
        <h2>Set up F1 Sensor in Home Assistant</h2>
        <ol role="list">
          {setup.map(([title, to], i) => <li key={to}>
            <Link to={to}><span aria-hidden="true">0{i + 1}</span>{title}<Arrow aria-hidden="true" /></Link>
          </li>)}
        </ol>
      </section>
      <p>Already installed? <Link to="/getting-started/release-channels#upgrading-an-existing-setup">Update F1 Sensor</Link> or <Link to="/features/whats-new">see what’s new</Link>.</p>
      <div className={styles.groups}>
        {groups.map(([id, title, links]) => (
          <section id={id} key={id}>
            <h2>{title}</h2>
            <ul role="list">
              {links.map(([label, to]) => <li key={to}>
                <Link to={to}>{label}<Arrow aria-hidden="true" /></Link>
              </li>)}
            </ul>
          </section>
        ))}
      </div>
    </nav>
  );
}
