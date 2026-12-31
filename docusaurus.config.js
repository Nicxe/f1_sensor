import {themes as prismThemes} from 'prism-react-renderer';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'url';
import path from 'path';
import {existsSync, readFileSync} from 'node:fs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const localeCatalogPath = path.join(__dirname, 'i18n/locales.json');
const localeConfigs = existsSync(localeCatalogPath)
  ? JSON.parse(readFileSync(localeCatalogPath, 'utf8'))
  : {en: {label: 'EN'}};
const locales = Object.keys(localeConfigs);

// Match the documentation to the release lineage, not the npm tooling package.
let version = process.env.F1_DOCS_VERSION;
if (!version) {
  try {
    version = execFileSync('git', ['describe', '--tags', '--abbrev=0', '--match', 'v*'], {
      cwd: __dirname, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'],
    }).trim().replace(/^v/, '');
  } catch {
    version = 'development';
  }
}
// A branch awaiting release stays visibly marked even before its first beta tag.
let branch = process.env.GITHUB_BASE_REF || process.env.GITHUB_REF_NAME;
if (!branch) {
  try {
    branch = execFileSync('git', ['branch', '--show-current'], {
      cwd: __dirname, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'],
    }).trim();
  } catch {
    branch = 'unknown';
  }
}
const GITHUB_ORG_NAME = 'Nicxe';
const GITHUB_REPO_NAME = 'f1_sensor';
const GITHUB_REPO_URL = `https://github.com/${GITHUB_ORG_NAME}/${GITHUB_REPO_NAME}`;
const DOCS_FOLDER = 'docs';
const channel = process.env.F1_DOCS_CHANNEL
  || (branch === 'beta' ? 'beta' : ['main', 'content'].includes(branch) ? 'stable' : 'preview');
const baseUrl = process.env.F1_DOCS_BASE_URL || `/${GITHUB_REPO_NAME}/`;
if (!baseUrl.startsWith('/') || !baseUrl.endsWith('/')) {
  throw new Error('F1_DOCS_BASE_URL must start and end with a slash.');
}
const isBeta = channel === 'beta';
const isPreview = channel !== 'stable';
const editBranch = isBeta ? 'beta' : isPreview ? 'dev' : 'content';
const stableDocsUrl = `https://${GITHUB_ORG_NAME}.github.io/${GITHUB_REPO_NAME}/`;
const betaDocsUrl = `${stableDocsUrl}beta/`;
const versionLabel = isBeta && !version.includes('-') ? 'Beta'
  : version === 'development' ? 'Preview' : `v${version}`;
const versionUrl = (isPreview && !isBeta) || version === 'development' || (isBeta && !version.includes('-'))
  ? `${GITHUB_REPO_URL}/releases`
  : `${GITHUB_REPO_URL}/releases/tag/v${version}`;

const config = {
  title: 'F1 Sensor',
  tagline: 'Home Assistant F1 Sensor Integration',
  customFields: {copyrightYear: new Date().getFullYear()},
  favicon: 'img/favicon.ico',

  future: { v4: true },

  url: `https://${GITHUB_ORG_NAME}.github.io`,
  baseUrl,
  organizationName: GITHUB_ORG_NAME,
  projectName: GITHUB_REPO_NAME,

  trailingSlash: false,
  onBrokenLinks: 'throw',
  onBrokenAnchors: 'throw',
  markdown: { hooks: { onBrokenMarkdownLinks: 'throw' } },

  i18n: { defaultLocale: 'en', locales, localeConfigs },

  presets: [
    [
      'classic',
      ({
        docs: {
          routeBasePath: '/',
          sidebarPath: './sidebars.js',
          editUrl: ({docPath}) =>
            `${GITHUB_REPO_URL}/edit/${editBranch}/${DOCS_FOLDER}/${docPath}`,
        },
        blog: {blogTitle: 'F1 Sensor Blog', blogDescription: 'News and ideas for your F1 Sensor setup', feedOptions: {type: ['rss', 'atom'], copyright: 'F1 Sensor'}},
        theme: { customCss: ['./src/css/fonts.css', './src/css/custom.css'] },
      }),
    ],
  ],

  plugins: ['./scripts/docs/github-stars.cjs'],

  themes: [
    [
      '@easyops-cn/docusaurus-search-local',
      {
        hashed: true,
        language: locales,
        docsRouteBasePath: '/',
        indexBlog: true,
        searchBarShortcut: false,
        searchBarShortcutHint: false,
        highlightSearchTermsOnTargetPage: true,
        explicitSearchResultPath: true,
        // Preserve the old URL while search opens the complete current guide.
        ignoreFiles: ['getting-started/replay-mode'],
      },
    ],
  ],

  themeConfig: {
    docs: {sidebar: {autoCollapseCategories: true}},
    image: 'img/social-card.png',
    announcementBar: isPreview ? {
      id: isBeta ? 'beta-documentation' : 'development-documentation',
      content: isBeta
        ? `Beta documentation · Applies to the beta channel and may describe behavior not in the stable release. <a href="${stableDocsUrl}">View stable documentation</a>.`
        : `Preview documentation · Includes changes awaiting a beta or stable release. <a href="${stableDocsUrl}">View stable documentation</a>.`,
      backgroundColor: '#182129', textColor: '#ffffff', isCloseable: true,
    } : undefined,
    navbar: {
      title: 'F1 Sensor',
      logo: { alt: '', src: 'img/logo.svg' },
      items: [
        {to: '/documentation', label: 'Docs', position: 'left'},

        {to: '/cards/cards-overview', label: 'Dashboards', position: 'left'},
        {to: '/blog', label: 'Blog', position: 'left'},

        {to: '/reference/overview', label: 'Reference', position: 'left'},
        {to: '/help/overview', label: 'Help', position: 'left'},
        {
          label: isPreview && !isBeta ? 'Dev preview' : `${isBeta ? 'Beta' : 'Stable'} · ${versionLabel}`,
          position: 'right',
          className: 'navbar-channel-menu',
          items: [
            {label: 'Stable documentation', href: stableDocsUrl},
            {label: 'Beta documentation', href: betaDocsUrl},
            {label: 'Release notes', href: versionUrl},
          ],
        },
        {type: 'localeDropdown', position: 'right', className: 'f1-language', 'aria-label': 'Language / Språk'},
        {type: 'custom-githubStars', position: 'right'},
        { type: 'search', position: 'right' },
        {to: '/getting-started/installation', label: 'Install', position: 'right', className: 'f1-install'},
      ],
    },
    footer: {
      style: 'dark',
      links: [
        {title: 'Build your setup', items: [
          {label: 'Get started', to: '/getting-started/installation'},
          {label: 'Dashboard card', to: '/cards/cards-overview'},
          {label: 'Automations', to: '/automation'},
        ]},
        {title: 'Find answers', items: [
          {label: 'Browse all documentation', to: '/documentation'},
          {label: 'Troubleshooting', to: '/help/overview'},
          {label: 'Community', to: '/example/overview'},
          {label: 'Support the project', to: '/support'},
        ]},
        {title: 'Project', items: [
          {label: 'GitHub', href: GITHUB_REPO_URL},
          {label: 'Videos by Niklas', href: 'https://www.youtube.com/@niklasvilnersson'},
          {label: 'Contribute', href: `${GITHUB_REPO_URL}/blob/dev/CONTRIBUTING.md`},
          {label: 'Security', href: `${GITHUB_REPO_URL}/security/policy`},
          {label: 'Token Helper privacy', to: '/help/f1tv-token-helper-privacy'},
        ]},
      ],
      copyright: 'Copyright © {year} F1 Sensor. Built with Docusaurus.',
    },
    colorMode: { defaultMode: 'light', disableSwitch: false, respectPrefersColorScheme: true },
    prism: { theme: prismThemes.github, darkTheme: prismThemes.dracula },
  },
};

export default config;
