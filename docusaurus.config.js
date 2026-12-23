// @ts-check
// `@type` JSDoc annotations allow editor autocompletion and type checking
// (when paired with `@ts-check`).
// There are various equivalent ways to declare your Docusaurus config.
// See: https://docusaurus.io/docs/api/docusaurus-config

import vClusterTheme from "./src/prism-theme.js";

const __webpack_public_path__ = "/docs/";

import resolveGlob from "resolve-glob";
import remarkVersionTokens from "./plugins/remark-version-tokens.js";
import rehypeStripComments from "./plugins/rehype-strip-comments.js";
import rehypeStripGlossaryTooltips from "./plugins/rehype-strip-glossary-tooltips.js";

const newDocTemplate = `---
title: Your Document Title
sidebar_label: Short Label
description: Brief description of the document
---

Write your content here...
`;

const isNetlifyProduction = process.env.CONTEXT === 'production';

// Favicons for each color scheme: a 32px PNG for browsers without SVG favicon
// support, then the SVG. Chrome and Safari pick the matching pair from the
// `media` attribute natively, which also works in unfocused tabs.
const faviconLinks = ['light', 'dark'].flatMap((scheme) => {
  const file = `/docs/media/rebranding/vCluster_favicon_docs${scheme === 'dark' ? '_dark' : ''}`;
  const media = `(prefers-color-scheme: ${scheme})`;
  return [
    { tagName: 'link', attributes: { rel: 'icon', href: `${file}.png`, type: 'image/png', sizes: '32x32', media } },
    { tagName: 'link', attributes: { rel: 'icon', href: `${file}.svg`, type: 'image/svg+xml', media } },
  ];
});

// Firefox ignores `media` on icon links and uses the last one in the document
// (https://bugzilla.mozilla.org/show_bug.cgi?id=1603885), so move the icons
// for the current color scheme to the end of <head>. Browsers that honor
// `media` are unaffected by the order.
//
// Runs in the browser: inlined into <head> as source text, so it must not
// reference anything from this file. Written in ES5 with an addListener
// fallback so it also runs in older Safari.
function moveMatchingFaviconsLast() {
  if (!window.matchMedia) return;

  var darkScheme = window.matchMedia('(prefers-color-scheme: dark)');

  function applyScheme() {
    var scheme = darkScheme.matches ? 'dark' : 'light';
    var icons = document.querySelectorAll(
      'link[rel="icon"][media="(prefers-color-scheme: ' + scheme + ')"]'
    );
    for (var i = 0; i < icons.length; i++) {
      document.head.appendChild(icons[i]);
    }
  }

  applyScheme();
  if (darkScheme.addEventListener) {
    darkScheme.addEventListener('change', applyScheme);
  } else {
    darkScheme.addListener(applyScheme);
  }
}

/** @type {import('@docusaurus/types').Config} */
const config = {
  // A light brand suffix, per the AEO review on 2026-09-23. Every page title
  // gets "<page> | <this>", so this has to work on all 2400+ of them. The
  // previous value, "Tenant cluster management", was a positioning phrase:
  // narrow, low search demand, and it undersells what the docs cover. Let the
  // H1 and body copy carry the positioning instead.
  //
  // Docusaurus prints the site title alone when a page's title equals it
  // exactly, so the docs home overrides its own <title> through <Head> rather
  // than reading "vCluster Docs | vCluster".
  title: "vCluster",
  tagline: "Run your AI cloud like a hyperscaler",
  url: "https://www.vcluster.com",
  baseUrl: __webpack_public_path__,
  organizationName: "loft-sh", // Usually your GitHub org/user name.
  projectName: "vcluster-docs", // Usually your repo name.
  headTags: [
    ...faviconLinks,
    {
      tagName: 'link',
      attributes: {
        rel: 'apple-touch-icon',
        href: '/docs/media/rebranding/vCluster_apple_touch_icon.png',
        sizes: '180x180',
      },
    },
    {
      tagName: 'script',
      attributes: {},
      innerHTML: `(${moveMatchingFaviconsLast})()`,
    },
    {
      tagName: 'link',
      attributes: {
        rel: 'stylesheet',
        href: 'https://fonts.googleapis.com/icon?family=Material+Icons+Outlined',
      },
    },
  ],

  onBrokenLinks: "throw",

  // Renaming a heading changes its anchor, and nothing else in CI notices:
  // validate-mdx-links checks link targets, not fragments, and onBrokenLinks
  // does not cover them. Docusaurus defaults this to "warn", which means a
  // broken anchor ships and the build still exits 0. During the DOC-1372
  // terminology sweep that default would have shipped twelve of them.
  onBrokenAnchors: "throw",

  // Even if you don't use internationalization, you can use this field to set
  // useful metadata like html lang. For example, if your site is Chinese, you
  // may want to replace "en" with "zh-Hans".
  i18n: {
    defaultLocale: "en",
    locales: ["en"],
  },

  themes: ["@saucelabs/theme-github-codeblock", "@docusaurus/theme-mermaid"],
  markdown: {
    mermaid: true,
    hooks: {
      onBrokenMarkdownLinks: "warn",
    },
  },

  presets: [
    [
      "classic",
      /** @type {import('@docusaurus/preset-classic').Options} */
      ({
        docs: {
          path: "docs",
          routeBasePath: "/",
          sidebarPath: require.resolve("./sidebars.js"),
          editUrl: "https://github.com/loft-sh/vcluster-docs/edit/main/",
          editCurrentVersion: true,
          beforeDefaultRemarkPlugins: [
            [remarkVersionTokens, { siteDir: __dirname }],
          ],
          lastVersion: "current",
          versions: {
            current: {
              label: "v0.32",
              banner: "none",
              badge: false,
            },
          },
        },
        sitemap: {
          changefreq: 'weekly',
          priority: 0.5,
          ignorePatterns: [
            '/tags/**',
            '/search',
            '/search/**',
            // Standalone kubectl-doc evaluation sandbox (DOC-1512). Not a real
            // docs page; the live example lives on the sync/to-host reference.
            // ignorePatterns matches route.path, which includes the site baseUrl,
            // so these must be prefixed with /docs to match.
            '/docs/kubectl-doc-prototype',
            '/docs/kubectl-doc-prototype/**',
            '*/page/*',
            // Exclude versioned URLs from the sitemap. Unversioned paths (served
            // by lastVersion) are the canonical entry points for search engines.
            // The matching `noindex,follow` meta tag is emitted by the DocItem
            // swizzle at src/theme/DocItem/Layout/index.js. See DOC-1325.
            '/vcluster/[0-9]*.[0-9]*.[0-9]*/**',
            '/platform/[0-9]*.[0-9]*.[0-9]*/**',
            '/vcluster/next/**',
            '/platform/next/**',
          ],
          filename: 'sitemap.xml',
          createSitemapItems: async (params) => {
            const { defaultCreateSitemapItems, ...rest } = params;
            const items = await defaultCreateSitemapItems(rest);

            // Filter out pagination and any remaining versioned URLs that
            // slipped past ignorePatterns. Belt-and-braces: the version regex
            // here catches any X.Y.Z path segment under /vcluster/ or /platform/.
            const filteredItems = items.filter((item) => {
              if (item.url.includes('/page/')) return false;
              if (item.url.match(/\/vcluster\/\d+\.\d+\.\d+\//)) return false;
              if (item.url.match(/\/platform\/\d+\.\d+\.\d+\//)) return false;
              if (item.url.match(/\/vcluster\/next(\/|$)/)) return false;
              if (item.url.match(/\/platform\/next(\/|$)/)) return false;
              return true;
            });

            // Landing pages get highest priority; everything else stays
            // on the default sitemap priority.
            return filteredItems.map((item) => {
              // Compare paths only, so this doesn't depend on the site host.
              const { pathname } = new URL(item.url);
              if (pathname === '/docs/' ||
                  pathname === '/docs/vcluster/' ||
                  pathname === '/docs/platform/') {
                return { ...item, priority: 1.0, changefreq: 'daily' };
              }
              return { ...item, priority: 0.8, changefreq: 'weekly' };
            });
          },
        },
        theme: {
          customCss: resolveGlob.sync(["./src/css/**/*.scss"]),
        },
      }),
    ],
    [
      "redocusaurus",
      {
        specs: [
          {
            spec: "schemas/config-openapi.json",
          },
        ],
        theme: {
          primaryColor: "#ff6600",
          redocOptions: {
            hideDownloadButton: false,
            disableSearch: true,
            colors: {
              border: {
                dark: "#00bdff",
                light: "#00bdff",
              },
            },
          },
        },
      },
    ],
  ],

  plugins: [
    "docusaurus-plugin-sass",
    "plugin-image-zoom",
    // Generates a title share card (og:image) for every page that doesn't set
    // its own `image:` frontmatter. Runs in postBuild on Netlify production
    // deploys only. See the plugin header.
    "./plugins/og-title-cards",
    // Maps moved pages between docs versions for the version dropdown, from
    // the redirects in netlify.toml.
    "./plugins/version-switch-map",
    [
      "@signalwire/docusaurus-plugin-llms-txt",
      {
        content: {
          enableLlmsFullTxt: true,
          includeDocs: true,
          includeBlog: false,
          includePages: false,
          includeVersionedDocs: false,
          excludeRoutes: [
            '/search/**',
            '/tags/**',
            // CLI reference pages are auto-generated --help output; exclude
            // individual entries to keep llms.txt under 50K. The pattern
            // includes the site baseUrl (`/docs/`) because the signalwire
            // plugin matches against the full route path.
            '/docs/vcluster/cli/**',
            // The plugin compiles each entry to an anchored micromatch glob, so
            // an exact path excludes only that route and keeps its sub-pages.
            // A trailing `$` is a literal character and matches nothing.
            // The sync section of the vcluster.yaml reference renders to ~176K;
            // the Configure > Resource synchronization task pages are indexed.
            '/docs/vcluster/reference/vcluster-yaml/sync',
            // Platform API reference renders to ~116K; no sub-pages exist.
            // Silent truncation on a dense API reference causes incorrect answers.
            '/docs/platform/api/resources/project/templates',
          ],
          // Emit absolute URLs (https://www.vcluster.com/docs/...) instead of
          // site-relative paths. Downstream consumers (R2R RAG, LLM agents)
          // surface these links to users in CLI contexts where relative paths
          // are not clickable or resolvable. See ENGAI-58.
          relativePaths: false,
          // Strip React-emitted `<!-- -->` JSX expression markers before the
          // HTML→Markdown conversion. Runs at the hast stage, ahead of
          // rehype-remark, so comment nodes are gone before mdast is built.
          // See DOC-1322.
          beforeDefaultRehypePlugins: [rehypeStripComments, rehypeStripGlossaryTooltips],
        },
        siteTitle: 'vCluster Documentation',
        siteDescription: 'Documentation for vCluster (virtual Kubernetes clusters) and vCluster Platform (multi-cluster management)',
        // Descriptions are disabled to keep llms.txt under the 50K agent
        // truncation threshold (~43K savings). Titles carry sufficient signal
        // for discovery; full content is available at the linked .md URLs.
        enableDescriptions: false,
        depth: 2,
      },
    ],
    function(context, options) {
      return {
        name: 'yaml-loader',
        configureWebpack() {
          return {
            module: {
              rules: [
                {
                  test: /\.ya?ml$/,
                  use: 'yaml-loader',
                },
              ],
            },
          };
        },
      };
    },

    [
      "@docusaurus/plugin-content-docs",
      {
        id: "vcluster",
        path: "vcluster",
        routeBasePath: "vcluster",
        sidebarPath: require.resolve("./sidebarsVCluster.js"),
        editUrl: ({ versionDocsDirPath, docPath }) =>
          `https://github.com/loft-sh/vcluster-docs/edit/main/${versionDocsDirPath}/${docPath}`,
        editCurrentVersion: true,
        beforeDefaultRemarkPlugins: [
          [remarkVersionTokens, { siteDir: __dirname }],
        ],
        lastVersion: "0.38.0",
        onlyIncludeVersions: ["current", "0.38.0", "0.37.0", "0.36.0"],
        versions: {
          current: {
            label: "main 🚧",
          },
          "0.38.0": {
            label: "v0.38 Stable",
            banner: "none",
            badge: true,
          },
          "0.37.0": {
            label: "v0.37 (LTS)",
            banner: "none",
            badge: true,
          },
          "0.36.0": {
            label: "v0.36 (EOS)",
            banner: "none",
            badge: true,
          },
        },
      },
    ],
    [
      "@docusaurus/plugin-content-docs",
      {
        id: "platform",
        path: "platform",
        routeBasePath: "platform",
        sidebarPath: require.resolve("./sidebarsPlatform.js"),
        editUrl: ({ versionDocsDirPath, docPath }) =>
          `https://github.com/loft-sh/vcluster-docs/edit/main/${versionDocsDirPath}/${docPath}`,
        editCurrentVersion: true,
        beforeDefaultRemarkPlugins: [
          [remarkVersionTokens, { siteDir: __dirname }],
        ],
        lastVersion: "5.0.0",
        onlyIncludeVersions: ["current", "5.0.0", "4.12.0", "4.11.0", "4.10.0"],
        versions: {
          current: {
            label: "main 🚧",
          },
          "5.0.0": {
            label: "v5.0 Stable",
            banner: "none",
            badge: true,
          },
          "4.12.0": {
            label: "v4.12 (LTS)",
            banner: "none",
            badge: true,
          },
          "4.11.0": {
            label: "v4.11",
            banner: "none",
            badge: true,
          },
          "4.10.0": {
            label: "v4.10 (EOS)",
            banner: "none",
            badge: true,
          },
        },
      },
    ],
  ],

  scripts: [
    {
      src: "https://cdnjs.cloudflare.com/ajax/libs/clipboard.js/2.0.0/clipboard.min.js",
      async: true,
    },
    ...(isNetlifyProduction
      ? [
          {
            src: "https://www.googletagmanager.com/gtm.js?id=GTM-KGZ3TLD",
            async: true,
          },
        ]
      : []),
  ],
  clientModules: [
    './src/client/MermaidPolyfillsClient.js',
    './src/client/ConfigNavigationClient.js',
    './src/client/DetailsClicksClient.js',
  ],

  themeConfig: (
    /** @type {import('@docusaurus/preset-classic').ThemeConfig} */

    {
      // Default Open Graph and Twitter share image for every page. Not shown
      // on the page itself. A page can override it with `image:` frontmatter.
      image: 'media/social-card.png',
      imageZoom: {
        selector: '.markdown img, .intro-card img',
        options: {
          background: 'rgba(0, 0, 0, 0.8)',
          scrollOffset: 0,
        }
      },
      mermaid: {
        theme: { light: "default", dark: "dark" },
        options: {
          // mermaid v12 changed two defaults that silently restyle every
          // existing diagram: ELK replaced dagre as the layout engine, and
          // the "neo" look replaced "classic". Both are pinned here so the
          // ~70 pages with diagrams keep rendering as authored. Unpin only
          // alongside a deliberate visual review of those pages.
          layout: 'dagre',
          look: 'classic',
          flowchart: {
            htmlLabels: false,
            curve: 'basis'
          },
          fontSize: 14
        },
      },
      tableOfContents: {
        // default is ##, ### so add ####
        minHeadingLevel: 2,
        maxHeadingLevel: 4,
      },
      colorMode: {
        defaultMode: "light",
        disableSwitch: true,
        respectPrefersColorScheme: false,
      },
      navbar: {
        title: "",
        logo: {
          alt: "vCluster",
          src: "/media/rebranding/vCluster_horizontal-orange.svg",
          height: 36,
        },
        items: [
          {
            href: "https://www.vcluster.com/blog",
            label: "Blog",
            position: "right",
            target: "_blank",
          },
          {
            href: "https://www.vcluster.com/releases/en/changelog?hideLogo=true&hideMenu=true&theme=dark&embed=true&c=vCluster",
            label: "Changelog",
            position: "right",
            target: "_blank",
          },
          {
            href: "https://slack.loft.sh/",
            className: "slack-link",
            "aria-label": "Slack",
            position: "right",
          },
          {
            href: "https://github.com/loft-sh/vcluster-docs",
            className: "github-link",
            "aria-label": "GitHub",
            position: "right",
          },
        ],
      },
      algolia: {
        appId: "K85RIQNFGF",
        apiKey: "7c88fbdab6aea75d67f1f52e41b5d456",
        indexName: "vcluster",
        placeholder: "Search...",
        contextualSearch: true,
        searchPagePath: "search",
        externalUrlRegex:
          "(?:loft\\.sh|platform-v4-[0-9]--vcluster-docs-site\\.netlify\\.app)",
      },
      footer: {
        style: "light",
        links: [
          {
            // Use a non-breaking space to prevent any title from showing
            title: "\u00A0",
            items: [
              {
                html: `
                  <a href="https://github.com/loft-sh/vcluster-docs/new/main/staging?filename=your-doc-name.mdx&value=${encodeURIComponent(newDocTemplate)}" target="_blank" class="footer-create-link" aria-label="Create New Doc">
                    Create New Doc
                  </a>
                `
              }
            ]
          },
        ],
        copyright: `Copyright © ${new Date().getFullYear()}<span class="footer-space-before"><a href="https://www.vcluster.com/">vCluster Labs</a></span><span class="footer-separator">|</span>Documentation released under<span class="footer-space-before"><a href="https://creativecommons.org/publicdomain/zero/1.0/">CC0 1.0 Universal</a></span>.`,
      },
      prism: {
        theme: vClusterTheme,
        additionalLanguages: ["bash", "hcl", "toml"],
      },
      // Release announcement for Platform 5.0 and vCluster 0.38 (DOC-1854).
      // Change the id with each release, so readers who closed the previous
      // bar see the new one.
      announcementBar: {
        id: "vcluster-0-38-platform-5-0-release",
        content:
          '<strong>New releases: <a href="/docs/platform/overview/whats-new">vCluster Platform v5.0</a> and <a href="/docs/vcluster/overview/whats-new">vCluster v0.38</a></strong>',
        backgroundColor: "#050b24",
        textColor: "#ffffff",
        isCloseable: true,
      },
    }
  ),

  // Enable faster features with required v4 flags
  future: {
    faster: true,
    v4: {
      removeLegacyPostBuildHeadAttribute: true,
    },
  },
};

export default config;
