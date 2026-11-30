/**
 * Centralized version configuration for EOL/EOS versions.
 *
 * MAINTAINER NOTE: Update this file when archiving docs versions.
 * Both desktop sidebar and mobile TOC read from here.
 *
 * Active versions are managed in docusaurus.config.js under each plugin's
 * `versions` and `onlyIncludeVersions` config.
 */

/**
 * Docs versions for releases in limited availability, keyed by docs plugin ID
 * and version name. DocVersionBanner shows a notice on every page of a listed
 * version. Remove an entry when its release becomes generally available.
 */
export const limitedAvailabilityVersions = {};

export const limitedAvailabilityContactUrl =
  "https://www.vcluster.com/enterprise-demo";

// Archive branch: this build serves a single version, so there is no version
// dropdown to populate. Emptying the EOL lists leaves the dropdown empty.
export const vclusterHiddenVersions = [];
export const platformHiddenVersions = [];

export const vclusterEOLVersions = [];

export const platformEOLVersions = [];

// Desktop sidebar uses arrow suffix
export const getDesktopVersions = (versions) =>
  versions.map(v => ({ ...v, label: `${v.label} ↗` }));
