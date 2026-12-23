import React from 'react';
import clsx from 'clsx';
import Link from '@docusaurus/Link';
import {useLocation} from '@docusaurus/router';
import {useVersions} from '@docusaurus/plugin-content-docs/client';
import DocsVersionDropdown from '@site/src/components/DocsVersionDropdown';
import {
  getArchivedDropdownItems,
  platformEOLVersions,
  platformHiddenVersions,
  vclusterEOLVersions,
  vclusterHiddenVersions,
} from '@site/src/config/versionConfig';
import styles from './styles.module.css';

const sections = [
  {label: 'Docs overview', to: '/', id: 'overview', icon: 'home'},
  {label: 'vCluster', to: '/vcluster/', id: 'vcluster'},
  {label: 'vMetal', to: '/platform/vmetal/overview', id: 'vmetal'},
  {label: 'Platform', to: '/platform/', id: 'platform'},
];

function HomeIcon() {
  return (
    <svg
      className={styles.homeIcon}
      viewBox="0 0 24 24"
      aria-hidden="true">
      <path d="M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z" />
    </svg>
  );
}

function getActiveSection(pathname) {
  if (pathname.startsWith('/docs/vcluster')) {
    return 'vcluster';
  }

  if (/^\/docs\/platform\/(?:next\/|[^/]+\/)?vmetal(?:\/|$)/.test(pathname)) {
    return 'vmetal';
  }

  if (pathname.startsWith('/docs/platform')) {
    return 'platform';
  }

  return 'overview';
}

function VersionSelector({docsPluginId, dropdownItemsAfter, hiddenVersions = []}) {
  const versions = useVersions(docsPluginId)
    .filter((version) => !hiddenVersions.includes(version.name));

  return (
    <div className={styles.versionSelector}>
      <DocsVersionDropdown
        docsPluginId={docsPluginId}
        dropdownItemsAfter={dropdownItemsAfter}
        versions={versions}
      />
    </div>
  );
}

export default function DocsSidebarControls({className}) {
  const {pathname} = useLocation();
  const activeSection = getActiveSection(pathname);

  return (
    <div className={clsx(styles.controls, className)}>
      <nav className={styles.sectionSwitcher} aria-label="Documentation sections">
        {sections.map((section) => {
          const active = section.id === activeSection;

          return (
            <Link
              key={section.id}
              to={section.to}
              className={clsx(styles.sectionLink, active && styles.sectionLinkActive)}
              aria-label={section.icon ? section.label : undefined}
              title={section.icon ? section.label : undefined}
              aria-current={active ? 'page' : undefined}>
              {section.icon === 'home' ? <HomeIcon /> : section.label}
            </Link>
          );
        })}
      </nav>

      {activeSection === 'vcluster' && (
        <VersionSelector
          docsPluginId="vcluster"
          dropdownItemsAfter={getArchivedDropdownItems(vclusterEOLVersions)}
          hiddenVersions={vclusterHiddenVersions}
        />
      )}
      {(activeSection === 'platform' || activeSection === 'vmetal') && (
        <VersionSelector
          docsPluginId="platform"
          dropdownItemsAfter={getArchivedDropdownItems(platformEOLVersions)}
          hiddenVersions={platformHiddenVersions}
        />
      )}
    </div>
  );
}
