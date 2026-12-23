/**
 * Finds the page to open when a reader switches docs versions: the page with
 * the same doc ID, then the page it moved to or from, then nothing.
 *
 * @param version target version, with `docs: [{id, path}]`
 * @param docId ID of the page being read
 * @param map {older, newer} from plugins/version-switch-map
 */
export function findDocInVersion(version, docId, { older = {}, newer = {} } = {}) {
  if (!docId) {
    return undefined;
  }
  const candidates = [
    docId,
    ...(older[docId] ?? []),
    ...(newer[docId] ?? []),
    ...Object.keys(older).filter((newerId) => older[newerId].includes(docId)),
  ];
  for (const id of candidates) {
    const doc = version.docs.find((candidate) => candidate.id === id);
    if (doc) {
      return doc;
    }
  }
  return undefined;
}
