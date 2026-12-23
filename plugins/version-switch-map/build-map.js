/**
 * Builds the page map behind the version dropdown from the redirects in
 * netlify.toml. Kept apart from the plugin so tests can run it without a build.
 */

// Every redirect in netlify.toml is a [[redirects]] block with double-quoted
// `from` and `to` values. A block that isn't throws, so a new format fails the
// build instead of silently dropping moves.
function parseRedirects(toml) {
  return toml
    .split(/^\[\[redirects\]\][^\n]*$/m)
    .slice(1)
    .map((chunk) => {
      const block = chunk.split(/^\[/m)[0];
      const value = (key) => block.match(new RegExp(`^\\s*${key}\\s*=\\s*"([^"]*)"`, 'm'))?.[1];
      const from = value('from');
      const to = value('to');
      if (!from || !to) {
        throw new Error(`version-switch-map: can't read this redirect in netlify.toml:\n${block.trim()}`);
      }
      return { from, to };
    });
}

const normalize = (url) =>
  url.replace(/^https:\/\/www\.vcluster\.com/, '').replace(/[?#].*$/, '').replace(/\/(README)?$/, '');

// Redirects for one docs plugin, as paths relative to the plugin root. Rules
// for a pinned version (/docs/platform/4.12.0/...) don't describe moves
// between versions, so they're left out.
function pluginRules(redirects, root) {
  const rules = { next: [], stable: [] };
  const relative = (url) => {
    const path = normalize(url);
    if (path !== root && !path.startsWith(`${root}/`)) return null;
    const rest = path.slice(root.length);
    const next = /^\/next(?=\/|$)/.test(rest);
    return { path: next ? rest.slice('/next'.length) : rest, next };
  };
  for (const { from, to } of redirects) {
    const source = relative(from);
    const target = relative(to);
    if (!source || !target || /^\/\d+\.\d+/.test(source.path)) continue;
    rules[source.next ? 'next' : 'stable'].push({ from: source.path, to: target.path });
  }
  return rules;
}

function createFollower(rules) {
  const exact = new Map();
  const wildcards = [];
  for (const { from, to } of rules) {
    if (from.endsWith('*')) wildcards.push({ prefix: from.slice(0, -1), to });
    else if (!exact.has(from)) exact.set(from, to);
  }
  const step = (path) => {
    if (exact.has(path)) return exact.get(path);
    const rule = wildcards.find(({ prefix }) => path.startsWith(prefix));
    return rule?.to.replace(':splat', path.slice(rule.prefix.length));
  };
  // Follow redirects until one lands on a page that exists in the target.
  return (path, targetPaths) => {
    const seen = new Set();
    let current = path;
    while (current !== undefined && !seen.has(current)) {
      if (targetPaths.has(current)) return targetPaths.get(current);
      seen.add(current);
      current = step(current);
    }
    return undefined;
  };
}

const lastSegment = (id) => id.replace(/\/(README|index)$/i, '').split('/').pop().toLowerCase();

/**
 * @param versions newest first: [{name, path, docs: [{id, permalink}]}]
 * @param overrides {newerDocId: olderDocId}, for pages the redirects can't match.
 * @returns {older, newer}. `older` maps a newer doc ID to its older IDs, best
 *   match first. The dropdown searches it backward to go from old to new, so
 *   `newer` only lists the older IDs whose redirect must win over an override.
 */
function buildVersionMap({ versions, redirects, root, overrides = {} }) {
  const { next, stable } = pluginRules(redirects, root);
  const older = {};
  const pathsOf = (version) =>
    new Map(version.docs.map((doc) => [normalize(doc.permalink).slice(normalize(version.path).length), doc.id]));
  const loaded = versions.map((version) => ({
    name: version.name,
    paths: pathsOf(version),
    ids: new Set(version.docs.map((doc) => doc.id)),
  }));

  loaded.forEach((target, index) => {
    const follow = createFollower(target.name === 'current' ? [...next, ...stable] : [...stable, ...next]);
    // The landing page is already the fallback, so it's never a mapped page.
    const targetPaths = new Map([...target.paths].filter(([path]) => path !== ''));
    for (const source of loaded.slice(index + 1)) {
      for (const [path, id] of source.paths) {
        if (path === '' || target.ids.has(id)) continue;
        const newerId = follow(path, targetPaths);
        if (newerId === undefined) continue;
        older[newerId] ??= [];
        if (!older[newerId].includes(id)) older[newerId].push(id);
      }
    }
  });

  // When pages were merged, prefer the older page that kept its name.
  for (const [newerId, ids] of Object.entries(older)) {
    const sameName = (id) => Number(lastSegment(id) === lastSegment(newerId));
    ids.sort((a, b) => sameName(b) - sameName(a) || a.localeCompare(b));
  }

  const knownIds = new Set(loaded.flatMap(({ ids }) => [...ids]));
  const redirected = structuredClone(older);
  const newer = {};
  for (const [newerId, olderId] of Object.entries(overrides)) {
    // Archiving a version can remove either page, so skip stale entries.
    if (!knownIds.has(newerId) || !knownIds.has(olderId)) continue;
    const targets = Object.keys(redirected).filter((id) => redirected[id].includes(olderId));
    if (targets.length > 0) newer[olderId] = targets;
    older[newerId] = [olderId, ...(older[newerId] ?? []).filter((id) => id !== olderId)];
  }
  return { older, newer };
}

module.exports = { parseRedirects, buildVersionMap };
