import {translate} from '@docusaurus/Translate';
import React from 'react';
import Link from '@docusaurus/Link';
import useBaseUrl from '@docusaurus/useBaseUrl';
import styles from './styles.module.css';
import FlagDemo from './FlagDemo';
import DownloadIcon from '@site/static/img/home/download.svg';
import PuzzleIcon from '@site/static/img/home/puzzle.svg';
import DesktopIcon from '@site/static/img/home/device-desktop.svg';
import ArrowIcon from '@site/static/img/home/arrow-right.svg';
import ExternalIcon from '@site/static/img/home/arrow-up-right.svg';
import PlayIcon from '@site/static/img/home/player-play.svg';
import FlagIcon from '@site/static/img/home/flag.svg';
import MessageIcon from '@site/static/img/home/message.svg';
import BellIcon from '@site/static/img/home/bell.svg';
import ReplayIcon from '@site/static/img/home/player-track-next.svg';

const paths = [
  {title: translate({id: "website.3c03a6b38ab3a005", message: "Follow a live session"}), href: '/features/live-timing'},
  {title: translate({id: "website.f5f7d55d228f7b09", message: "Match my TV delay"}), href: '/features/live-delay'},
  {title: translate({id: "website.d3a452acce83e3ec", message: "Automate my lights"}), href: '/blueprints/track-status-light'},
  {title: translate({id: "website.726b7a50e132cb0a", message: "Find a sensor or setting"}), href: '/reference/overview'},
  {title: translate({id: "website.6dea8665461080f4", message: "Build and customize my dashboard"}), href: '/cards/cards-overview'},
  {title: translate({id: "website.00ad085d1fcaaf52", message: "Find help with missing data"}), href: '/help/overview#no-live-updates'},
];
const setupSteps = [
  {title: translate({id: "website.569ca49f4aaf7846", message: "Install"}), href: '/getting-started/installation', Icon: DownloadIcon},
  {title: translate({id: "website.c9d7e0bdb3727911", message: "Add F1 Sensor"}), href: '/getting-started/add-integration', Icon: PuzzleIcon},
  {title: translate({id: "website.2c3961ce15267ded", message: "Build your first dashboard"}), href: '/getting-started/first-dashboard', Icon: DesktopIcon},
];
const blueprints = [
  {title: translate({id: "website.d5789ce50b0d2093", message: "Track Status lights"}), text: translate({id: "website.438ef25b23cb9983", message: "Bring the flags into your room"}), href: '/blueprints/track-status-light', Icon: FlagIcon},
  {title: translate({id: "website.247b2abc6b6e296b", message: "Race Control notifications"}), text: translate({id: "website.f57cc56dc08e0708", message: "Choose which messages reach you"}), href: '/blueprints/race-control-notifications', Icon: MessageIcon},
  {title: translate({id: "website.670158ab60cd7190", message: "Incident Notifications"}), text: translate({id: "website.434c4b577388f450", message: "Set up neutral on-track alerts"}), href: '/blueprints/incident-notifications', Icon: BellIcon},
  {title: translate({id: "website.18d77cf08a3de7a9", message: "Replay Sync"}), text: translate({id: "website.2b58c0d4602c3ecf", message: "Coordinate your replay controls"}), href: '/blueprints/replay-sync', Icon: ReplayIcon},
];

export default function Home() {
  const homeAssistantLogoLight = useBaseUrl('/img/home-assistant-wordmark-color-on-light.svg');
  const homeAssistantLogoDark = useBaseUrl('/img/home-assistant-wordmark-color-on-dark.svg');
  const videoThumbnail = useBaseUrl('/img/home/intro-video-maxresdefault.jpg');

  return (
    <div className={`f1-home ${styles.home}`}>
      <div className={styles.platformBrand}>
        <img className={styles.platformLogo} src={homeAssistantLogoLight} alt="Home Assistant" />
        <img className={styles.platformLogoDark} src={homeAssistantLogoDark} alt="Home Assistant" />
        <span>{translate({id: "website.66af5839317cd743", message: "Community integration"})}</span>
      </div>
      <section className={styles.hero} aria-labelledby="your-home-in-sync-with-formula-1">
        <div className={styles.heroCopy}>
          <p className={styles.eyebrow}>{translate({id: "website.1b593e58d067e1cf", message: "Formula 1 meets Home Assistant"})}</p>
          <h1 id="your-home-in-sync-with-formula-1">{translate({id: "website.a3404a4409e591ea", message: "Formula 1."})}<br /><em>{translate({id: "website.dd37e2e3c01fa624", message: "In your home."})}</em></h1>
          <p className={styles.lead}>{translate({id: "website.d7d0e825de4c39ea", message: "Follow the session on your dashboard and let your lights change with the flags."})}</p>
          <div className={styles.actions}>
            <Link className={styles.primary} to="/getting-started/installation">{translate({id: "website.61e8d44ad423a4a0", message: "Get started"})} <ArrowIcon aria-hidden="true" /></Link>
            <Link className={styles.textAction} to="/documentation">{translate({id: "website.5a1d4d7fb569b23a", message: "Browse documentation"})}</Link>
          </div>
          <p className={styles.optional}>{translate({id: "website.36a8bf09786144a4", message: "Start with public live timing."})} <Link to="/features/f1tv-auth">{translate({id: "website.2900a19cf6a9b92b", message: "F1TV Auth is optional."})}</Link></p>
        </div>
        <div className={styles.introductionVideo}>
          <a className={styles.videoLink} href="https://www.youtube.com/watch?v=R72LXKdiNxA" aria-label={translate({id: "website.0714f7e1c42414cd", message: "Watch Meet F1 Sensor: Formula 1 in Home Assistant on YouTube"})}>
            <img src={videoThumbnail} alt={translate({id: "website.3fb1f20d466b9272", message: "F1 at home: Niklas Vilnersson beside a Formula 1 track map"})} width="1280" height="720" fetchPriority="high" />
            <span className={styles.videoPlay} aria-hidden="true"><PlayIcon /></span>
          </a>
          <p className={styles.videoCaption}><a href="https://www.youtube.com/watch?v=R72LXKdiNxA">{translate({id: "website.6c020e9261f42fd1", message: "Watch the introduction on YouTube"})} <ExternalIcon aria-hidden="true" /></a></p>
          <a className={styles.channelLink} href="https://www.youtube.com/@niklasvilnersson">{translate({id: "website.77a2c17416661bd5", message: "More videos by Niklas Vilnersson"})} <ExternalIcon aria-hidden="true" /></a>
        </div>
      </section>

      <nav className={styles.setup} aria-label={translate({id: "website.c3dd9fa677eb91ce", message: "Get started in three steps"})}>
        <ol role="list">
          {setupSteps.map(({title, href, Icon}, index) => (
            <li key={href}>
              <Link to={href}><Icon aria-hidden="true" /><span>{index + 1}. {title}</span></Link>
            </li>
          ))}
        </ol>
      </nav>

      <section className={styles.taskSection} aria-labelledby="getting-started">
        <h2 id="getting-started">{translate({id: "website.fb0d95c2d7d534e6", message: "What would you like to do?"})}</h2>
        <ul className={styles.paths} role="list">
          {paths.map(item => (
            <li key={item.href}>
              <Link to={item.href}><span>{item.title}</span><ArrowIcon aria-hidden="true" /></Link>
            </li>
          ))}
        </ul>
        <p className={styles.smallNote}>{translate({id: "website.f5a322ee31a6b96a", message: "Most users should choose the stable release."})} <Link to="/getting-started/release-channels">{translate({id: "website.de86ca7d5e5f0e52", message: "Compare release channels"})}</Link> {translate({id: "website.2aa9a71f04fe35af", message: "before trying a beta or development build."})}</p>
      </section>

      <FlagDemo />

      <section className={styles.section} aria-labelledby="features">
        <div className={styles.sectionHeading}><div><p className={styles.eyebrow}>{translate({id: "website.616eb476dcfbc9a2", message: "Before. During. After."})}</p><h2 id="features">{translate({id: "website.1deac5908edcf94a", message: "Follow the whole weekend."})}</h2></div><p>{translate({id: "website.7bddc48d8ee616ee", message: "Useful between races."})}<br />{translate({id: "website.e73b1bed4c503d21", message: "Ready when the lights go out."})}</p></div>
        <div className={styles.features}>
          <article><span className={styles.featureNumber}>{translate({id: "website.ed01aeb5a748dd6f", message: "01 / PLAN"})}</span><h3>{translate({id: "website.543950fff9bfa437", message: "Know what’s next."})}</h3><p>{translate({id: "website.e51a9afb3a4060c9", message: "Bring the race calendar, session times, standings and circuit weather into a dashboard you can check at a glance."})}</p><Link to="/entities/static-data">{translate({id: "website.e48f55ca8f85d391", message: "Explore schedules and standings"})} <ArrowIcon aria-hidden="true" /></Link></article>
          <article><span className={styles.featureNumber}>{translate({id: "website.0ed86b8815e8c539", message: "02 / WATCH"})}</span><h3>{translate({id: "website.a643f40595410392", message: "Keep up with the action."})}</h3><p>{translate({id: "website.ebf9de6df3de3287", message: "Follow timing, tyres, track status and Race Control. Use Live Delay to match your TV pictures and keep reactions in sync."})}</p><Link to="/features/live-delay">{translate({id: "website.47746fc5fb8142c9", message: "Sync with your broadcast"})} <ArrowIcon aria-hidden="true" /></Link></article>
          <article><span className={styles.featureNumber}>{translate({id: "website.1a8946552fd2324e", message: "03 / REVISIT"})}</span><h3>{translate({id: "website.44dcfaf80cc443ea", message: "Watch on your time."})}</h3><p>{translate({id: "website.ed0113e253dcafc9", message: "Use No Spoiler Mode to hold back supported updates, then follow a completed session with Replay when archive data is available."})}</p><Link to="/features/replay-mode">{translate({id: "website.5c893cac4c860871", message: "Explore Replay Mode"})} <ArrowIcon aria-hidden="true" /></Link></article>
        </div>
        <div className={styles.relatedLinks}><span>{translate({id: "website.a6e7cf29940fc5ce", message: "Go further"})}</span><Link to="/features/track-map">{translate({id: "website.266537eb866a7066", message: "Track Map"})}</Link><Link to="/features/no-spoiler-mode">{translate({id: "website.29149b6be006ce93", message: "No Spoiler Mode"})}</Link><Link to="/features/incident-detection">{translate({id: "website.71db7a95cc95a1be", message: "Incident Detection"})}</Link></div>
      </section>

      <section className={styles.automation} aria-labelledby="dashboards-and-automations">
        <div><p className={styles.eyebrow}>{translate({id: "website.6c898dc607561ba2", message: "Home Assistant automations"})}</p><h2 id="dashboards-and-automations">{translate({id: "website.4a9ca1d4b9063c1c", message: "React to flags and messages."})}</h2><p>{translate({id: "website.0154ff307db0f11d", message: "Turn track flags into lighting, get session notifications, or build your own ideas with Home Assistant entities, events and device triggers."})}</p><Link className={styles.textAction} to="/automation">{translate({id: "website.47360fe9ab4c38ad", message: "Explore automations"})} <ArrowIcon aria-hidden="true" /></Link></div>
        <div className={styles.blueprints}><h3 id="blueprints">{translate({id: "website.96cf35f07fe71824", message: "Start with a blueprint"})}</h3>{blueprints.map(({title, text, href, Icon}) => <Link to={href} key={href}><Icon className={styles.blueprintIcon} aria-hidden="true" /><span>{title}<small>{text}</small></span><ArrowIcon className={styles.blueprintArrow} aria-hidden="true" /></Link>)}</div>
      </section>

      <section className={styles.section} aria-labelledby="timing-modes">
        <div className={styles.sectionHeading}><div><p className={styles.eyebrow}>{translate({id: "website.f6125e342663d0a3", message: "Understand your data"})}</p><h2 id="timing-modes">{translate({id: "website.fef8930761a000de", message: "Which data can I use?"})}</h2></div></div>
        <div className={styles.modes}>
          <div><h3>{translate({id: "website.fad1b6d8c486f9e1", message: "Public live timing"})}</h3><span className={styles.modeTag}>{translate({id: "website.2adc964c084749b1", message: "Start here"})}</span><p>{translate({id: "website.746e98110c0839c5", message: "Core live timing, weather, Race Control, tyres and confirmed incident alerts work without F1TV Auth during supported sessions."})}</p><Link to="/entities/live-data">{translate({id: "website.f864979d5d51e247", message: "See live entities"})}</Link></div>
          <div><h3>{translate({id: "website.609a12a866b070f8", message: "Optional F1TV Auth"})}</h3><span className={styles.modeTag}>{translate({id: "website.cf86ee4283be9e06", message: "Extra live features"})}</span><p>{translate({id: "website.f17f45c017f60d3c", message: "Add access for features such as live Track Map, Pit Stops, Team Radio and Championship Prediction when the source supplies the data."})}</p><Link to="/features/f1tv-auth">{translate({id: "website.ec7bf63f4d3b2037", message: "Understand optional access"})}</Link></div>
          <div><h3>{translate({id: "website.84e919d1a1eeae8c", message: "Replay Mode"})}</h3><span className={styles.modeTag}>{translate({id: "website.d70b7fdb72b20911", message: "Completed sessions"})}</span><p>{translate({id: "website.27a68e2b63482e22", message: "Follow historical sessions from the archive. Available timing, map and other data depend on what that session contains."})}</p><Link to="/features/replay-mode">{translate({id: "website.60c1443bd3fa4c2d", message: "Set up a replay"})}</Link></div>
        </div>
        <p className={styles.smallNote}>{translate({id: "website.59a9ff198e05516b", message: "Developing or testing the integration?"})} <Link to="/help/developer-mode">{translate({id: "website.6f7c506d045e506d", message: "Developer Mode"})}</Link> {translate({id: "website.1f26d59c848c877c", message: "uses local replay dumps for reproducible tests. It is a separate workflow from watching a TV replay."})}</p>
      </section>

      <section className={styles.bottom}>
        <div><p className={styles.eyebrow}>{translate({id: "website.57a5a75f0b2d9e0a", message: "Keep up to date"})}</p><h2 id="version-54">{translate({id: "website.e2e3aa0ef8a0f924", message: "What’s new?"})}</h2><p>{translate({id: "website.678feda8145c062b", message: "Check what changed before you update your dashboard."})}</p><div className={styles.supportLinks}><Link to="/features/whats-new">{translate({id: "website.4b718ee8b5f0b131", message: "See what’s new"})}</Link><Link to="/getting-started/release-channels">{translate({id: "website.f3e014b0788256ab", message: "Versions and release channels"})}</Link></div></div>
        <div><p className={styles.eyebrow}>{translate({id: "website.880ce3651c9f6f35", message: "Built for the community"})}</p><h2 id="support">{translate({id: "website.3075f6afe9dba1b3", message: "Enjoying your setup?"})}</h2><p>{translate({id: "website.7d337b98d1360487", message: "Share your ideas, ask a question or help support the project’s continued development."})}</p><div className={styles.supportLinks}><Link to="/support">{translate({id: "website.d67c05cd35c4d9ce", message: "Support the project"})}</Link><Link href="https://community.home-assistant.io/t/formula-1-racing-sensor/880842">{translate({id: "website.6eccaf2d65beb056", message: "Join the discussion"})}</Link></div></div>
      </section>
      <p className={styles.disclaimer}>{translate({id: "website.53c835c0d78fb33b", message: "F1 Sensor is an independent community project. It is not affiliated with or endorsed by Home Assistant or the Formula 1 companies. F1, FORMULA ONE, FORMULA 1, FIA FORMULA ONE WORLD CHAMPIONSHIP, GRAND PRIX and related marks are trade marks of Formula One Licensing B.V."})}</p>
    </div>
  );
}
