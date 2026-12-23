/**
 * Docusaurus plugin: tells the version dropdown where a page lives in other
 * docs versions, so switching versions keeps readers on the same page after a
 * move.
 *
 * Docusaurus only matches pages whose doc ID (file path) is the same in both
 * versions. This plugin matches moved pages from the redirects in netlify.toml,
 * so a page moved with a redirect needs nothing extra. Use overrides.json for
 * pages the redirects can't match, such as a page split in two. Each entry maps
 * a doc ID in the newer version to a doc ID in the older one.
 *
 * src/components/DocsVersionDropdown reads the result.
 */
const fs = require('node:fs/promises');
const path = require('node:path');
const { buildVersionMap, parseRedirects } = require('./build-map');
const overrides = require('./overrides.json');

const PLUGIN_NAME = 'version-switch-map';

module.exports = function versionSwitchMap({ siteDir, baseUrl }) {
  const netlifyConfig = path.join(siteDir, 'netlify.toml');

  return {
    name: PLUGIN_NAME,

    getPathsToWatch() {
      return [netlifyConfig];
    },

    async allContentLoaded({ allContent, actions }) {
      const redirects = parseRedirects(await fs.readFile(netlifyConfig, 'utf8'));
      const docsPlugins = allContent['docusaurus-plugin-content-docs'];
      const maps = {};
      for (const pluginId of ['vcluster', 'platform']) {
        maps[pluginId] = buildVersionMap({
          versions: docsPlugins[pluginId].loadedVersions.map((version) => ({
            name: version.versionName,
            path: version.path,
            docs: version.docs,
          })),
          redirects,
          root: `${baseUrl}${pluginId}`,
          overrides: overrides[pluginId],
        });
      }
      actions.setGlobalData(maps);
    },
  };
};
