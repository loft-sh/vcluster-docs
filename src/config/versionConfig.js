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
export const limitedAvailabilityVersions = {
  platform: { "5.0.0": "vCluster Platform 5.0" },
  vcluster: { "0.38.0": "vCluster 0.38" },
};

export const limitedAvailabilityContactUrl =
  "https://www.vcluster.com/enterprise-demo";

export const vclusterHiddenVersions = [];
export const platformHiddenVersions = [];

export const vclusterEOLVersions = [
  { to: "https://www.vcluster.com/docs/v0.35", label: "v0.35 (EOS)" },
  { to: "https://www.vcluster.com/docs/v0.34", label: "v0.34 (EOL)" },
  { to: "https://www.vcluster.com/docs/v0.33", label: "v0.33 (EOL)" },
  { to: "https://www.vcluster.com/docs/v0.32", label: "v0.32 (EOL)" },
  { to: "https://www.vcluster.com/docs/v0.31", label: "v0.31 (EOL)" },
  { to: "https://www.vcluster.com/docs/v0.30", label: "v0.30 (EOL)" },
  { to: "https://www.vcluster.com/docs/v0.29", label: "v0.29 (EOL)" },
  { to: "https://www.vcluster.com/docs/v0.28", label: "v0.28 (EOL)" },
  { to: "https://www.vcluster.com/docs/v0.27", label: "v0.27 (EOL)" },
  { to: "https://www.vcluster.com/docs/v0.26", label: "v0.26 (EOL)" },
  { to: "https://www.vcluster.com/docs/v0.25", label: "v0.25 (EOL)" },
  { to: "https://www.vcluster.com/docs/v0.24", label: "v0.24 (EOL)" },
  { to: "https://www.vcluster.com/docs/v0.23", label: "v0.23 (EOL)" },
  { to: "https://www.vcluster.com/docs/v0.22", label: "v0.22 (EOL)" },
  { to: "https://www.vcluster.com/docs/v0.21", label: "v0.21 (EOL)" },
  { to: "https://www.vcluster.com/docs/v0.20", label: "v0.20 (EOL)" },
  { to: "https://www.vcluster.com/docs/v0.19", label: "v0.19 (EOL)" },
];

export const platformEOLVersions = [
  { to: "https://www.vcluster.com/docs/v4.9", label: "v4.9 (EOS)" },
  { to: "https://www.vcluster.com/docs/v4.8", label: "v4.8 (EOS)" },
  { to: "https://www.vcluster.com/docs/v4.7", label: "v4.7 (EOL)" },
  { to: "https://www.vcluster.com/docs/v4.6", label: "v4.6 (EOL)" },
  { to: "https://www.vcluster.com/docs/v4.5", label: "v4.5 (EOL)" },
  { to: "https://www.vcluster.com/docs/v4.4", label: "v4.4 (EOL)" },
  { to: "https://www.vcluster.com/docs/v4.3", label: "v4.3 (EOL)" },
  { to: "https://www.vcluster.com/docs/v4.2", label: "v4.2 (EOL)" },
  { to: "https://loft.sh/docs/getting-started/install", label: "v3.4 (EOL)" },
];

// Desktop sidebar uses arrow suffix
export const getDesktopVersions = (versions) =>
  versions.map(v => ({ ...v, label: `${v.label} ↗` }));
