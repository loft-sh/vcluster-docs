/**
 * Unit tests for src/components/ReleaseLifecycleTable/joinLifecycle.js,
 * which builds the docs/lifecycle.mdx table from the supported-versions
 * partials.
 *
 * Run: node --test tests/release-lifecycle.test.js
 */

const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const path = require('path');

const {
  joinLifecycle,
  parseSupportedVersions,
  toIsoDate,
  compareVersions,
  previousMinor,
  filterPlatformRange,
  datesMatch,
} = require('../src/components/ReleaseLifecycleTable/joinLifecycle');

const ROOT = path.join(__dirname, '..');
const read = (file) => fs.readFileSync(path.join(ROOT, file), 'utf8');

const row = (cells) => `<tr>${cells.map((c) => `<td>${c}</td>`).join('')}</tr>`;
const table = (...rows) => `<table><tbody>${rows.join('\n')}</tbody></table>`;
const divider = '<tr><td colspan="5"><i>Versions below are no longer supported</i></td></tr>';

const platformFixture = table(
  row(['v5.0', '2026 Nov 18', '2027 May 18', '2027 Aug 18', 'v0.38']),
  row(['v4.12 (LTS)', '2026 Sep 08', '2027 Oct 15', '2028 Apr 15', 'v0.37']),
  divider,
  row(['v4.7', '2026 Feb 18', '2026 Aug 18', '2026 Nov 18', 'v0.32']),
);

const vclusterFixture = table(
  row(['v0.38', '2026 Nov 18', '2027 Feb 18', '2027 May 18', 'v1.36 (k8s)']),
  row(['v0.37 (LTS)', '2026 Sep 08', '2027 Oct 15', '2028 Apr 15', 'v1.36 (k8s)']),
);

test('toIsoDate converts the partial date format', () => {
  assert.equal(toIsoDate('2027 Feb 8'), '2027-02-08');
  assert.throws(() => toIsoDate('February 8, 2027'));
});

test('parseSupportedVersions marks rows below the divider as unsupported', () => {
  const rows = parseSupportedVersions(platformFixture);
  assert.deepEqual(rows.map((r) => [r.version, r.lts, r.supported]), [
    ['5.0', false, true],
    ['4.12', true, true],
    ['4.7', false, false],
  ]);
});

test('joinLifecycle joins supported Platform rows to their default vCluster', () => {
  assert.deepEqual(joinLifecycle(platformFixture, vclusterFixture), [
    {
      platform: '5.0', vcluster: '0.38', kubernetes: '1.36',
      kubernetesSupported: ['1.36', '1.35'], ltsPair: false,
      platformEos: '2027-05-18', platformEol: '2027-08-18',
      vclusterEos: '2027-02-18', vclusterEol: '2027-05-18',
    },
    {
      platform: '4.12', vcluster: '0.37', kubernetes: '1.36',
      kubernetesSupported: ['1.36', '1.35'], ltsPair: true,
      platformEos: '2027-10-15', platformEol: '2028-04-15',
      vclusterEos: '2027-10-15', vclusterEol: '2028-04-15',
    },
  ]);
});

test('joinLifecycle throws when a default vCluster row is missing', () => {
  const vclusterWithout037 = table(
    row(['v0.38', '2026 Nov 18', '2027 Feb 18', '2027 May 18', 'v1.36 (k8s)']),
  );
  assert.throws(() => joinLifecycle(platformFixture, vclusterWithout037), /v0\.37/);
});

// Guards the build: the component calls joinLifecycle on the live partials,
// so anything that throws here would fail `npm run build`.
test('live partials join without errors', () => {
  const rows = joinLifecycle(
    read('docs/_partials/platform_supported_versions.mdx'),
    read('docs/_partials/vcluster_supported_versions.mdx'),
  );
  assert.ok(rows.length > 0);
  for (const r of rows) {
    assert.match(r.kubernetes, /^\d+\.\d+$/);
    assert.equal(r.kubernetesSupported.length, 2);
    assert.equal(r.kubernetesSupported[0], r.kubernetes);
  }
});

test('previousMinor steps back one Kubernetes minor release', () => {
  assert.equal(previousMinor('1.36'), '1.35');
  assert.equal(previousMinor('1.10'), '1.9');
  assert.throws(() => previousMinor('2.0'), /2\.0/);
});

test('compareVersions orders minor versions numerically', () => {
  assert.ok(compareVersions('4.12', '4.9') > 0);
  assert.ok(compareVersions('5.0', '4.12') > 0);
  assert.equal(compareVersions('5.0', '5.0'), 0);
});

test('filterPlatformRange splits rows at a Platform version', () => {
  const rows = [{ platform: '5.1' }, { platform: '5.0' }, { platform: '4.12' }, { platform: '4.9' }];
  const versions = (r) => r.map((x) => x.platform);
  assert.deepEqual(versions(filterPlatformRange(rows, { since: '5.0' })), ['5.1', '5.0']);
  assert.deepEqual(versions(filterPlatformRange(rows, { before: '5.0' })), ['4.12', '4.9']);
  assert.deepEqual(versions(filterPlatformRange(rows)), ['5.1', '5.0', '4.12', '4.9']);
});

const dated = (platformEos, platformEol, vclusterEos, vclusterEol) =>
  ({ platformEos, platformEol, vclusterEos, vclusterEol });

test('datesMatch is true when every row shares EOS and EOL dates', () => {
  assert.equal(datesMatch([
    dated('2027-05-18', '2027-08-18', '2027-05-18', '2027-08-18'),
    dated('2027-09-01', '2027-12-01', '2027-09-01', '2027-12-01'),
  ]), true);
});

test('datesMatch is false when any row differs, so columns stay separate', () => {
  assert.equal(datesMatch([
    dated('2027-05-18', '2027-08-18', '2027-05-18', '2027-08-18'),
    dated('2026-12-15', '2027-03-15', '2026-12-16', '2027-03-16'),
  ]), false);
  assert.equal(datesMatch([]), false);
});

// Only the v4 side is asserted. A future v5 pair that ships on different days
// should fall back to separate columns, not fail CI.
test('live partials: v4 table keeps separate date columns', () => {
  const rows = joinLifecycle(
    read('docs/_partials/platform_supported_versions.mdx'),
    read('docs/_partials/vcluster_supported_versions.mdx'),
  );
  assert.equal(datesMatch(filterPlatformRange(rows, { before: '5.0' })), false);
});
