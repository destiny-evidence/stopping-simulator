// Checks the version picker and banner logic in web/versions.mjs.
// Run with `node --test tests/js/versions.test.mjs`.
import assert from "node:assert/strict";
import { test } from "node:test";

import { bannerText, pickerOptions, versionURL } from "../../web/versions.mjs";

const site = new URL("https://example.org/buscar/");
const index = { latest: "0.2.0", dev: "0.3.0.dev4+gabc", releases: ["0.3.0rc1", "0.2.0", "0.1.0"] };

test("versionURL keeps the page, query and hash", () => {
  const page = new URL("https://example.org/buscar/check/?q=1#N=2000&tau=95");
  assert.equal(
    versionURL(site, site, "0.2.0", page),
    "https://example.org/buscar/0.2.0/check/?q=1#N=2000&tau=95",
  );
  const copy = new URL("0.1.0/", site);
  const inCopy = new URL("https://example.org/buscar/0.1.0/plan/index.html");
  assert.equal(
    versionURL(copy, site, "dev", inCopy),
    "https://example.org/buscar/dev/plan/index.html",
  );
  assert.equal(
    versionURL(copy, site, "0.2.0", new URL("https://example.org/buscar/0.1.0/")),
    "https://example.org/buscar/0.2.0/",
  );
});

test("pickerOptions lists dev, then the releases with the latest marked", () => {
  assert.deepEqual(pickerOptions(index), [
    { dir: "dev", label: "dev" },
    { dir: "0.3.0rc1", label: "0.3.0rc1" },
    { dir: "0.2.0", label: "0.2.0 (latest)" },
    { dir: "0.1.0", label: "0.1.0" },
  ]);
});

test("bannerText names dev, pre-releases and earlier releases", () => {
  const info = (version, dir = version) => ({ version, dir, root: "../" });
  assert.equal(bannerText(info("0.2.0"), index), null);
  assert.equal(bannerText({ ...info("0.2.0"), root: "./" }, index), null);
  assert.match(bannerText(info("0.3.0.dev4+gabc", "dev"), index), /^Development version 0\.3\.0/);
  assert.equal(bannerText(info("0.3.0rc1"), index), "Pre-release 0.3.0rc1 of the site.");
  assert.equal(bannerText(info("0.1.0"), index), "Version 0.1.0 of the site, an earlier release.");

  const none = { latest: null, dev: "0.1.0rc2.dev1", releases: ["0.1.0rc1"] };
  assert.equal(bannerText(info("0.1.0rc1"), none), "Pre-release 0.1.0rc1 of the site.");
  assert.match(bannerText(info("0.1.0rc2.dev1", "dev"), none), /^Development version/);
});
