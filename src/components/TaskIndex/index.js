import {translate} from '@docusaurus/Translate';
import React from 'react';
import Link from '@docusaurus/Link';
import Arrow from '@site/static/img/home/arrow-right.svg';
import styles from './styles.module.css';

const setup = [
  [translate({id: "website.7a5c4ab755d257be", message: "Install F1 Sensor"}), '/getting-started/installation'],
  [translate({id: "website.778dc3d86a74869c", message: "Choose your settings"}), '/getting-started/add-integration'],
  [translate({id: "website.2c3961ce15267ded", message: "Build your first dashboard"}), '/getting-started/first-dashboard'],
];

const groups = [
  ['guides-and-automations', translate({id: "website.68be45f197abd02e", message: "Watch live"}), [
    [translate({id: "website.93844848d8d03238", message: "Enable Live Timing"}), '/features/live-timing'],
    [translate({id: "website.269e99392cdbba9d", message: "Sync with your TV using Live Delay"}), '/features/live-delay'],
    [translate({id: "website.0c95431eb5ad576b", message: "Follow cars on Track Map"}), '/features/track-map'],
    [translate({id: "website.87d42c412f55785f", message: "Listen to Team Radio"}), '/cards/team-radio'],
    [translate({id: "website.54b25b260517979b", message: "Check which features need F1TV"}), '/features/f1tv-auth'],
  ]],
  ['watch-later', translate({id: "website.22e75bd847e0228b", message: "Watch later"}), [
    [translate({id: "website.6c835d24e8fd63d6", message: "Turn on No Spoiler Mode"}), '/features/no-spoiler-mode'],
    [translate({id: "website.ea22b93f126af77b", message: "Load a session in Replay Mode"}), '/features/replay-mode'],
    [translate({id: "website.81fb71b660a48dbe", message: "Sync a replay to a lap"}), '/features/replay-seeking'],
    [translate({id: "website.41d047cb5fd9b878", message: "Compare laps and strategy"}), '/features/weekend-analysis'],
    [translate({id: "website.80eeb6d5af4c9c56", message: "Find past results"}), '/features/historical-results'],
  ]],
  ['dashboards', translate({id: "website.2e0cd7e01420ba6a", message: "Build a dashboard"}), [
    [translate({id: "website.36f3a6809445ac78", message: "Find a module"}), '/cards/cards-overview#find-a-module'],
    [translate({id: "website.2f311e68c3112f27", message: "Choose a preset"}), '/cards/modular#start-with-a-preset'],
    [translate({id: "website.bfd82f4b729c326b", message: "Change timing columns"}), '/cards/timing'],
    [translate({id: "website.fd91c9601b0b0550", message: "Arrange modules"}), '/cards/layout'],
    [translate({id: "website.2b66d08ab729960f", message: "Replace older cards"}), '/cards/modular-migration'],
  ]],
  ['automations', translate({id: "website.be837367bbd2e8ab", message: "Automate your home"}), [
    [translate({id: "website.b6e2296915a0e662", message: "Change lights with track flags"}), '/blueprints/track-status-light'],
    [translate({id: "website.e3c3e8f19cb85945", message: "Get Race Control notifications"}), '/blueprints/race-control-notifications'],
    [translate({id: "website.462e7e55b1f0cd7c", message: "Set up incident alerts"}), '/blueprints/incident-notifications'],
    [translate({id: "website.a89c050d433ea266", message: "Pause a replay with your TV"}), '/blueprints/replay-sync'],
    [translate({id: "website.cc91ecb512420dff", message: "Build your own automation"}), '/automation'],
  ]],
  ['reference', translate({id: "website.ab78edb3e5a542dc", message: "Look up a value"}), [
    [translate({id: "website.3e22dadb51d0979d", message: "Find an entity ID or attribute"}), '/reference/overview'],
    [translate({id: "website.d4623bb0dad2509a", message: "Check flag and session states"}), '/reference/values'],
    [translate({id: "website.bbda24a9a7a17fc4", message: "Browse device triggers"}), '/reference/device-triggers'],
    [translate({id: "website.1ce9e66d3725b9e2", message: "Read event payloads"}), '/entities/events'],
    [translate({id: "website.694c5cef485b6087", message: "Compare card data and sensors"}), '/features/card-data-and-sensors'],
  ]],
  ['help', translate({id: "website.7a0dcd5a607fedbc", message: "Fix a problem"}), [
    [translate({id: "website.eab319ad79f14977", message: "No live data"}), '/help/overview#no-live-updates'],
    [translate({id: "website.3cad4c2cfe4ce0a3", message: "Card missing after an update"}), '/cards/installation#card-loading-checks'],
    [translate({id: "website.35fa9063eabb0186", message: "F1TV pairing failed"}), '/help/f1tv-token-helper#troubleshooting'],
    [translate({id: "website.6c662147b1195723", message: "Replay session missing"}), '/help/overview#a-replay-session-is-missing'],
    [translate({id: "website.fd64e81bf74ddf97", message: "Get help"}), '/help/contact'],
  ]],
];

export default function TaskIndex() {
  return (
    <nav className={styles.tasks} aria-label={translate({id: "website.bf484b2b543c80e4", message: "Documentation by task"})}>
      <section id="get-started" className={styles.start}>
        <h2>{translate({id: "website.077fb963921c6138", message: "Set up F1 Sensor in Home Assistant"})}</h2>
        <ol role="list">
          {setup.map(([title, to], i) => <li key={to}>
            <Link to={to}><span aria-hidden="true">0{i + 1}</span>{title}<Arrow aria-hidden="true" /></Link>
          </li>)}
        </ol>
      </section>
      <p>{translate({id: "website.b17ff3d64104a6c0", message: "Already installed?"})} <Link to="/getting-started/release-channels#upgrading-an-existing-setup">{translate({id: "website.5694aaccf1d916a7", message: "Update F1 Sensor"})}</Link> {translate({id: "website.7175517a370b5cd2", message: "or"})} <Link to="/features/whats-new">{translate({id: "website.e885396deb540857", message: "see what’s new"})}</Link>.</p>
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
