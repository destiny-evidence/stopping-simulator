// Version picker and banner of the versioned site that stopping_sim.pages builds.
// Each copy of the site holds a version.json next to this module, with its version,
// its directory and the path up to the site root, where versions.json lists the versions.
// Without version.json, as under `mise run serve`, the pages show neither.

/**
 * @typedef {object} CopyInfo
 * @property {string} version Version of this copy.
 * @property {string} dir Directory of this version under the site root.
 * @property {string} root Path from this copy up to the site root.
 */

/**
 * @typedef {object} VersionIndex
 * @property {string | null} latest Newest release that is not a pre-release.
 * @property {string} dev Version of the dev directory.
 * @property {string[]} releases Every release, newest first.
 */

export const DEV = "dev";

/**
 * Address of the same page in another version, with the same query and hash.
 * @param {URL} copyRoot Root of this copy.
 * @param {URL} siteRoot Root of the site.
 * @param {string} dir Directory of the other version.
 * @param {{ pathname: string, search: string, hash: string }} page Address of this page.
 */
export function versionURL(copyRoot, siteRoot, dir, page) {
  const path = page.pathname.startsWith(copyRoot.pathname)
    ? page.pathname.slice(copyRoot.pathname.length)
    : "";
  const url = new URL(`${dir}/${path}`, siteRoot);
  url.search = page.search;
  url.hash = page.hash;
  return url.href;
}

/**
 * Options of the picker: dev, then the releases from the newest.
 * @param {VersionIndex} index
 * @returns {{ dir: string, label: string }[]}
 */
export function pickerOptions(index) {
  return [
    { dir: DEV, label: DEV },
    ...index.releases.map((v) => ({ dir: v, label: v === index.latest ? `${v} (latest)` : v })),
  ];
}

/**
 * Text of the banner, or null on the latest release.
 * @param {CopyInfo} info
 * @param {VersionIndex} index
 * @returns {string | null}
 */
export function bannerText(info, index) {
  if (info.dir === index.latest) return null;
  if (info.dir === DEV) {
    return `Development version ${info.version} of the site, which may change before the next release.`;
  }
  const newer =
    index.latest === null ||
    index.releases.indexOf(info.dir) < index.releases.indexOf(index.latest);
  return newer
    ? `Pre-release ${info.version} of the site.`
    : `Version ${info.version} of the site, an earlier release.`;
}

/**
 * Address of a page if it exists, or else the fallback.
 * @param {string} url
 * @param {string} fallback
 */
async function existing(url, fallback) {
  try {
    return (await fetch(url, { method: "HEAD" })).ok ? url : fallback;
  } catch {
    return url;
  }
}

/** @type {Promise<CopyInfo | null> | undefined} */
let loaded;

/**
 * The version.json of this copy, or null without one, read once per page.
 * @returns {Promise<CopyInfo | null>}
 */
export function copyInfo() {
  loaded ??= fetch(new URL("version.json", import.meta.url), { cache: "no-cache" }).then(
    (response) => (response.ok ? response.json() : null),
  );
  return loaded;
}

/** Adds the picker to the end of the nav bar, and the banner below the bar. */
export async function showVersions() {
  const info = await copyInfo();
  if (info === null) return;
  const copyRoot = new URL("./", import.meta.url);
  const siteRoot = new URL(info.root, copyRoot);
  /** @type {VersionIndex} */
  const index = await (
    await fetch(new URL("versions.json", siteRoot), { cache: "no-cache" })
  ).json();
  const target = (/** @type {string} */ dir) => versionURL(copyRoot, siteRoot, dir, location);

  const nav = /** @type {HTMLElement} */ (document.querySelector(".site-nav"));
  const select = document.createElement("select");
  select.className = "version";
  select.setAttribute("aria-label", "Version of the site");
  for (const { dir, label } of pickerOptions(index)) {
    select.add(new Option(label, dir, dir === info.dir, dir === info.dir));
  }
  // A page missing from the chosen version opens that version's landing page
  select.addEventListener("change", async () => {
    location.href = await existing(
      target(select.value),
      new URL(`${select.value}/`, siteRoot).href,
    );
  });
  // A page restored from the back-forward cache shows its own version again
  window.addEventListener("pageshow", () => {
    select.value = info.dir;
  });
  nav.append(select);

  const text = bannerText(info, index);
  if (text === null) return;
  const banner = document.createElement("p");
  banner.className = "version-notice";
  banner.setAttribute("role", "note");
  banner.append(text);
  const latest = index.latest;
  if (latest !== null) {
    // The link follows the inputs, which the pages write to the hash
    const link = document.createElement("a");
    link.textContent = latest;
    const refresh = () => {
      link.href = target(latest);
    };
    refresh();
    link.addEventListener("pointerdown", refresh);
    link.addEventListener("focus", refresh);
    banner.append(" The latest release is ", link, ".");
  }
  nav.after(banner);
}
