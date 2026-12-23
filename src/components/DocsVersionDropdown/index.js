import React from 'react';
import {usePluginData} from '@docusaurus/useGlobalData';
import {
  useActiveDocContext,
  useDocsPreferredVersion,
  useDocsVersionCandidates,
} from '@docusaurus/plugin-content-docs/client';
import {useHistorySelector} from '@docusaurus/theme-common';
import DropdownNavbarItem from '@theme/NavbarItem/DropdownNavbarItem';
import {findDocInVersion} from './findDocInVersion.mjs';

/**
 * The Docusaurus version dropdown, except that it also follows pages that moved
 * between versions. The stock dropdown sends readers to the landing page unless
 * the page has the same file path in both versions.
 */
export default function DocsVersionDropdown({docsPluginId, versions, dropdownItemsAfter = []}) {
  const search = useHistorySelector((history) => history.location.search);
  const hash = useHistorySelector((history) => history.location.hash);
  const {activeDoc, activeVersion} = useActiveDocContext(docsPluginId);
  const versionCandidates = useDocsVersionCandidates(docsPluginId);
  const {savePreferredVersionName} = useDocsPreferredVersion(docsPluginId);
  const map = usePluginData('version-switch-map')[docsPluginId];

  const getTargetPath = (version) => {
    const doc =
      findDocInVersion(version, activeDoc?.id, map) ??
      version.docs.find(({id}) => id === version.mainDocId);
    return doc.path;
  };

  const displayedVersion =
    versionCandidates.find((version) => versions.includes(version)) ?? versions[0];

  const items = [
    ...versions.map((version) => ({
      label: version.label,
      to: `${getTargetPath(version)}${search}${hash}`,
      isActive: () => version === activeVersion,
      onClick: () => savePreferredVersionName(version.name),
    })),
    ...dropdownItemsAfter,
  ];

  return (
    <DropdownNavbarItem
      label={displayedVersion.label}
      to={getTargetPath(displayedVersion)}
      items={items}
    />
  );
}
