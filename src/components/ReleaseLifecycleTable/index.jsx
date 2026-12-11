import React from 'react';
import platformPartial from '!!raw-loader!@site/docs/_partials/platform_supported_versions.mdx';
import vclusterPartial from '!!raw-loader!@site/docs/_partials/vcluster_supported_versions.mdx';
import { joinLifecycle, filterPlatformRange, datesMatch } from './joinLifecycle';
import styles from './styles.module.css';

// Rows come from the supported-versions partials at build time. Edit those
// partials, not this component, when release dates or defaults change.
const allRows = joinLifecycle(platformPartial, vclusterPartial);

function ReleaseName({ row }) {
  return (
    <>
      v{row.platform}
      {row.ltsPair && <> <a href="#lts-releases"><strong>(LTS pair)</strong></a></>}
    </>
  );
}

// The default comes first and is labeled, so the column also answers which
// version a new cluster gets without a separate column.
function KubernetesPair({ row }) {
  const [defaultVersion, ...others] = row.kubernetesSupported;
  return <>{[`${defaultVersion} (default)`, ...others].join(', ')}</>;
}

// Wide containers get the table; narrow ones get one card per Platform
// release. CSS shows exactly one of the two, and display: none also hides the
// other from screen readers.
//
// `since` and `before` limit the Platform releases shown, for example
// since="5.0" for the v5 line and before="5.0" for the v4 line.
//
// When every row's Platform and vCluster dates match, the table shows one EOS
// and one EOL column instead of one per product. See datesMatch.
export default function ReleaseLifecycleTable({ since, before }) {
  const rows = filterPlatformRange(allRows, { since, before });
  const shared = datesMatch(rows);
  return (
    <div className={styles.wrapper}>
      <table className={styles.table}>
        <thead>
          <tr>
            <th>Platform</th>
            <th>Default vCluster</th>
            <th>Supported Kubernetes</th>
            {shared ? (
              <>
                <th>EOS</th>
                <th>EOL</th>
              </>
            ) : (
              <>
                <th>Platform EOS</th>
                <th>Platform EOL</th>
                <th>vCluster EOS</th>
                <th>vCluster EOL</th>
              </>
            )}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.platform}>
              <td><ReleaseName row={row} /></td>
              <td>v{row.vcluster}</td>
              <td><KubernetesPair row={row} /></td>
              <td>{row.platformEos}</td>
              <td>{row.platformEol}</td>
              {!shared && (
                <>
                  <td>{row.vclusterEos}</td>
                  <td>{row.vclusterEol}</td>
                </>
              )}
            </tr>
          ))}
        </tbody>
      </table>

      <ul className={styles.cards}>
        {rows.map((row) => (
          <li key={row.platform} className={styles.card}>
            <p className={styles.cardTitle}>Platform <ReleaseName row={row} /></p>
            <dl className={styles.defaults}>
              <dt>Default vCluster</dt>
              <dd>v{row.vcluster}</dd>
              <dt>Supported Kubernetes</dt>
              <dd><KubernetesPair row={row} /></dd>
              {shared && (
                <>
                  <dt>EOS</dt>
                  <dd>{row.platformEos}</dd>
                  <dt>EOL</dt>
                  <dd>{row.platformEol}</dd>
                </>
              )}
            </dl>
            {!shared && (
              <table className={styles.dates}>
                <thead>
                  <tr>
                    <td />
                    <th scope="col">EOS</th>
                    <th scope="col">EOL</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <th scope="row">Platform</th>
                    <td>{row.platformEos}</td>
                    <td>{row.platformEol}</td>
                  </tr>
                  <tr>
                    <th scope="row">vCluster</th>
                    <td>{row.vclusterEos}</td>
                    <td>{row.vclusterEol}</td>
                  </tr>
                </tbody>
              </table>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
