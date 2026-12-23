import platformLifecycle from '@site/static/api/lifecycle/platform.json';
import vclusterLifecycle from '@site/static/api/lifecycle/vcluster.json';
import {
  getArchivedDropdownItems,
  getArchivedRows,
  platformEOLVersions,
  vclusterEOLVersions,
} from '../versionConfig';

const versions = [
  { to: 'https://example.com/v2.1', label: 'v2.1 (EOS)' },
  { to: 'https://example.com/v2.0', label: 'v2.0 (EOL)' },
];
const lifecycle = {
  product: 'Example',
  versions: [
    { version: '2.1.0', eolDate: '2027-01-29' },
    { version: '2.0.0', eolDate: '2026-12-16' },
  ],
};

describe('getArchivedDropdownItems', () => {
  it('keeps archived versions that are not EOL and ends with the archive link', () => {
    expect(getArchivedDropdownItems(versions)).toEqual([
      { to: 'https://example.com/v2.1', label: 'v2.1 (EOS) ↗' },
      { to: '/archived-versions', label: 'Archived versions' },
    ]);
  });

  it('shows only the archive link when every archived version is EOL', () => {
    expect(getArchivedDropdownItems(versions.slice(1))).toEqual([
      { to: '/archived-versions', label: 'Archived versions' },
    ]);
  });
});

describe('getArchivedRows', () => {
  it('lists every archived version with its status and EOL date', () => {
    expect(getArchivedRows(versions, lifecycle)).toEqual([
      { to: 'https://example.com/v2.1', version: 'v2.1', status: 'EOS', eolDate: '2027-01-29' },
      { to: 'https://example.com/v2.0', version: 'v2.0', status: 'EOL', eolDate: '2026-12-16' },
    ]);
  });

  it('throws when a version has no lifecycle entry', () => {
    expect(() => getArchivedRows(
      [{ to: 'https://example.com/v1.0', label: 'v1.0 (EOL)' }], lifecycle,
    )).toThrow('v1.0');
  });

  it('throws when a label has no EOS or EOL suffix', () => {
    expect(() => getArchivedRows(
      [{ to: 'https://example.com/v2.0', label: 'v2.0' }], lifecycle,
    )).toThrow('v2.0');
  });

  it('resolves every version in the real config', () => {
    expect(getArchivedRows(vclusterEOLVersions, vclusterLifecycle))
      .toHaveLength(vclusterEOLVersions.length);
    expect(getArchivedRows(platformEOLVersions, platformLifecycle))
      .toHaveLength(platformEOLVersions.length);
  });
});
