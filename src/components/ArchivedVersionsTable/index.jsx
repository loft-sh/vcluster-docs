import React from 'react';
import Link from '@docusaurus/Link';
import platformLifecycle from '@site/static/api/lifecycle/platform.json';
import vclusterLifecycle from '@site/static/api/lifecycle/vcluster.json';
import {
  getArchivedRows,
  platformEOLVersions,
  vclusterEOLVersions,
} from '@site/src/config/versionConfig';

// Links and statuses come from src/config/versionConfig.js, the same list the
// version dropdowns read. EOL dates come from the generated lifecycle JSON.
const rowsByProduct = {
  vcluster: getArchivedRows(vclusterEOLVersions, vclusterLifecycle),
  platform: getArchivedRows(platformEOLVersions, platformLifecycle),
};

export default function ArchivedVersionsTable({ product }) {
  return (
    <table>
      <thead>
        <tr>
          <th>Version</th>
          <th>Status</th>
          <th>EOL date</th>
        </tr>
      </thead>
      <tbody>
        {rowsByProduct[product].map((row) => (
          <tr key={row.version}>
            <td><Link to={row.to}>{row.version}</Link></td>
            <td>{row.status}</td>
            <td>{row.eolDate}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
