const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { buildVersionMap, parseRedirects } = require('../plugins/version-switch-map/build-map');
const overrides = require('../plugins/version-switch-map/overrides.json');

const siteDir = path.join(__dirname, '..');
const finder = import('../src/components/DocsVersionDropdown/findDocInVersion.mjs');

const version = (name, versionPath, ids) => ({
  name,
  path: versionPath,
  docs: ids.map((id) => {
    const permalink = `${versionPath}/${id}`.replace(/\/README$/, '');
    return { id, permalink, path: permalink };
  }),
});

const redirect = (from, to) => ({ from: `/docs/platform${from}`, to: `/docs/platform${to}` });

function setup({ current, stable, old, redirects, overrides: entries }) {
  const versions = [
    version('current', '/docs/platform/next', current ?? stable),
    version('5.0.0', '/docs/platform', stable),
    version('4.12.0', '/docs/platform/4.12.0', old),
  ];
  const map = buildVersionMap({ versions, redirects, root: '/docs/platform', overrides: entries });
  const byName = Object.fromEntries(versions.map((v) => [v.name, v]));
  return async (docId, target) => (await finder).findDocInVersion(byName[target], docId, map)?.id;
}

test('parses redirects and ignores other tables', () => {
  const toml = `[build]\nbase = "/"\n\n[[redirects]]\n  from = "/a" # note\n  to = "/b"\n  status = 301\n\n[[edge_functions]]\npath = "/x"\n`;
  assert.deepEqual(parseRedirects(toml), [{ from: '/a', to: '/b' }]);
});

test('rejects a redirect it cannot read', () => {
  assert.throws(() => parseRedirects(`[[redirects]]\nfrom = '/a'\nto = "/b"\n`), /can't read this redirect/);
});

test('keeps the same page when the doc ID matches', async () => {
  const find = setup({ stable: ['a'], old: ['a'], redirects: [] });
  assert.equal(await find('a', '4.12.0'), 'a');
});

test('follows a moved page in both directions', async () => {
  const find = setup({ stable: ['new/a'], old: ['old/a'], redirects: [redirect('/old/a', '/new/a')] });
  assert.equal(await find('new/a', '4.12.0'), 'old/a');
  assert.equal(await find('old/a', '5.0.0'), 'new/a');
  assert.equal(await find('old/a', 'current'), 'new/a');
});

test('follows wildcards and chains', async () => {
  const find = setup({
    stable: ['c/a'],
    old: ['a/a'],
    redirects: [redirect('/a/*', '/b/:splat'), redirect('/b/a', '/c/a')],
  });
  assert.equal(await find('c/a', '4.12.0'), 'a/a');
});

test('survives a redirect loop', async () => {
  const find = setup({ stable: ['x'], old: ['a'], redirects: [redirect('/a', '/b'), redirect('/b', '/a')] });
  assert.equal(await find('a', '5.0.0'), undefined);
});

test('returns nothing for a page without a counterpart', async () => {
  const find = setup({ stable: ['tenants'], old: ['gone'], redirects: [redirect('/gone', '')] });
  assert.equal(await find('tenants', '4.12.0'), undefined);
  assert.equal(await find('gone', '5.0.0'), undefined);
  assert.equal(await find(undefined, '5.0.0'), undefined);
});

test('uses /next/ redirects for the unreleased version', async () => {
  const find = setup({
    current: ['next/a'],
    stable: ['stable/a'],
    old: ['a'],
    redirects: [redirect('/a', '/stable/a'), redirect('/next/a', '/next/next/a')],
  });
  assert.equal(await find('a', '5.0.0'), 'stable/a');
  assert.equal(await find('a', 'current'), 'next/a');
});

test('prefers the older page that kept its name when pages were merged', async () => {
  const find = setup({
    stable: ['new/upgrade'],
    old: ['a/other', 'b/upgrade'],
    redirects: [redirect('/a/other', '/new/upgrade'), redirect('/b/upgrade', '/new/upgrade')],
  });
  assert.equal(await find('new/upgrade', '4.12.0'), 'b/upgrade');
  assert.equal(await find('a/other', '5.0.0'), 'new/upgrade');
});

test('an override does not change where the older page leads', async () => {
  const find = setup({
    stable: ['restore', 'backup'],
    old: ['backup-restore'],
    redirects: [redirect('/backup-restore', '/backup')],
    overrides: { restore: 'backup-restore', missing: 'backup-restore' },
  });
  assert.equal(await find('restore', '4.12.0'), 'backup-restore');
  assert.equal(await find('backup', '4.12.0'), 'backup-restore');
  assert.equal(await find('backup-restore', '5.0.0'), 'backup');
});

test('reads every redirect in netlify.toml', () => {
  const toml = fs.readFileSync(path.join(siteDir, 'netlify.toml'), 'utf8');
  assert.equal(parseRedirects(toml).length, toml.match(/^\[\[redirects\]\]/gm).length);
});

test('override pages exist in a published version', () => {
  for (const [pluginId, entries] of Object.entries(overrides)) {
    const versionedDocs = path.join(siteDir, `${pluginId}_versioned_docs`);
    const roots = [path.join(siteDir, pluginId), ...fs.readdirSync(versionedDocs).map((dir) => path.join(versionedDocs, dir))];
    for (const id of Object.entries(entries).flat()) {
      const exists = roots.some((root) => ['.mdx', '.md'].some((ext) => fs.existsSync(path.join(root, id + ext))));
      assert.ok(exists, `${pluginId} override page not found: ${id}. Fix or remove it in overrides.json`);
    }
  }
});
