/**
 * Build the release lifecycle table rows from the two supported-versions
 * partials, so docs/lifecycle.mdx never needs a hand-maintained copy.
 *
 * Sources:
 *   - docs/_partials/platform_supported_versions.mdx
 *     (Release, Release Date, EOS, EOL, Default vCluster Version)
 *   - docs/_partials/vcluster_supported_versions.mdx
 *     (Release, Release Date, EOS, EOL, Default Kubernetes Version)
 *
 * Platform rows above the "no longer supported" divider are included, joined
 * to the vCluster row for their default vCluster version. Each row lists the
 * two supported Kubernetes minor releases: the vCluster release's default
 * and the minor release before it (n, n-1). A missing join
 * throws, so a broken partial fails the build instead of rendering a gap.
 *
 * CommonJS so the component and `node --test` can both load it.
 */

const MONTHS = {
  Jan: '01', Feb: '02', Mar: '03', Apr: '04', May: '05', Jun: '06',
  Jul: '07', Aug: '08', Sep: '09', Oct: '10', Nov: '11', Dec: '12',
};

function toIsoDate(text) {
  const m = text.match(/^(\d{4})\s+([A-Z][a-z]{2})\s+(\d{1,2})$/);
  if (!m || !MONTHS[m[2]]) {
    throw new Error(`Unexpected date format in supported-versions partial: "${text}"`);
  }
  return `${m[1]}-${MONTHS[m[2]]}-${m[3].padStart(2, '0')}`;
}

function parseSupportedVersions(content) {
  const tbody = content.match(/<tbody>([\s\S]*?)<\/tbody>/);
  if (!tbody) throw new Error('No <tbody> found in supported-versions partial');

  const rows = [];
  let supported = true;
  for (const [, body] of tbody[1].matchAll(/<tr>([\s\S]*?)<\/tr>/g)) {
    if (/colspan=/.test(body)) {
      if (/no longer supported/i.test(body)) supported = false;
      continue;
    }
    const cells = [...body.matchAll(/<td[^>]*>([\s\S]*?)<\/td>/g)]
      .map(([, cell]) => cell.replace(/<[^>]+>/g, '').trim());
    if (cells.length < 5) continue;
    const release = cells[0].match(/^v(\d+\.\d+)(\s+\(LTS\))?$/);
    if (!release) continue;
    rows.push({
      version: release[1],
      lts: Boolean(release[2]),
      supported,
      eos: cells[2],
      eol: cells[3],
      defaultVersion: cells[4],
    });
  }
  return rows;
}

// The minor release before a "major.minor" Kubernetes version ("1.36" -> "1.35").
function previousMinor(version) {
  const [major, minor] = version.split('.').map(Number);
  if (minor === 0) throw new Error(`No previous minor release for Kubernetes ${version}`);
  return `${major}.${minor - 1}`;
}

function joinLifecycle(platformContent, vclusterContent) {
  const vclusterRows = new Map(
    parseSupportedVersions(vclusterContent).map((row) => [row.version, row]),
  );

  return parseSupportedVersions(platformContent)
    .filter((row) => row.supported)
    .map((platform) => {
      const vclusterMatch = platform.defaultVersion.match(/^v(\d+\.\d+)$/);
      if (!vclusterMatch) {
        throw new Error(`Platform v${platform.version} has an unexpected default vCluster version: "${platform.defaultVersion}"`);
      }
      const vcluster = vclusterRows.get(vclusterMatch[1]);
      if (!vcluster) {
        throw new Error(`Platform v${platform.version} defaults to vCluster v${vclusterMatch[1]}, which has no row in the vCluster supported-versions partial`);
      }
      const k8s = vcluster.defaultVersion.match(/^v(\d+\.\d+)\s+\(k8s\)$/);
      if (!k8s) {
        throw new Error(`vCluster v${vcluster.version} has an unexpected default Kubernetes version: "${vcluster.defaultVersion}"`);
      }
      return {
        platform: platform.version,
        vcluster: vcluster.version,
        kubernetes: k8s[1],
        kubernetesSupported: [k8s[1], previousMinor(k8s[1])],
        ltsPair: platform.lts && vcluster.lts,
        platformEos: toIsoDate(platform.eos),
        platformEol: toIsoDate(platform.eol),
        vclusterEos: toIsoDate(vcluster.eos),
        vclusterEol: toIsoDate(vcluster.eol),
      };
    });
}

// Compare "major.minor" strings numerically ("4.12" > "4.9").
function compareVersions(a, b) {
  const [aMajor, aMinor] = a.split('.').map(Number);
  const [bMajor, bMinor] = b.split('.').map(Number);
  return aMajor - bMajor || aMinor - bMinor;
}

// Keep Platform rows with since <= version < before. Either bound is optional.
function filterPlatformRange(rows, { since, before } = {}) {
  return rows.filter((row) =>
    (!since || compareVersions(row.platform, since) >= 0) &&
    (!before || compareVersions(row.platform, before) < 0));
}

// True when every row's Platform and default vCluster share EOS and EOL dates.
// From Platform v5.0 and vCluster v0.38 both follow 6+3, so dates match when
// the pair ships on the same day. The table then shows one EOS and one EOL
// column. A pair that ships on different days keeps separate columns.
function datesMatch(rows) {
  return rows.length > 0 && rows.every((row) =>
    row.platformEos === row.vclusterEos && row.platformEol === row.vclusterEol);
}

module.exports = {
  parseSupportedVersions,
  joinLifecycle,
  toIsoDate,
  compareVersions,
  previousMinor,
  filterPlatformRange,
  datesMatch,
};
