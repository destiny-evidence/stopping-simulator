"""Assemble the versioned site from the `site-v*` tags and the working tree.

Run as `uv run python -m stopping_sim.pages _site` in `site/`.
Each tag's `site/web/` is copied to `<version>/` and the working tree's to `dev/`.
Each page of the newest release that is not a pre-release,
or of `dev/` while there is no such release,
gets a page at its unversioned address that redirects to it.
Each copy gets a `version.json` with its version, its directory
and the path up to the site root,
and the root gets a `versions.json` with the newest release, the dev version
and every release.
"""

from __future__ import annotations

import html
import importlib.metadata
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

from packaging.version import InvalidVersion, Version

TAG_PREFIX = "site-v"
WEB = "site/web"
DEV = "dev"
REDIRECT = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>buscar</title>
<link rel="canonical" href="{href}">
<noscript><meta http-equiv="refresh" content="0; url={href}"></noscript>
<script>location.replace({js} + location.search + location.hash);</script>
</head>
<body>
<p>The current version of this page is at <a href="{href}">{href}</a>.</p>
</body>
</html>
"""


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
    ).stdout


def releases(repo: Path) -> dict[Version, str]:
    """Maps the version of each `site-v*` tag to the tag, as hatch-vcs reads it.

    Tags that are not versions are skipped.
    """
    found: dict[Version, str] = {}
    for tag in git(repo, "tag", "--list", f"{TAG_PREFIX}*").split():
        try:
            version = Version(tag.removeprefix(TAG_PREFIX))
        except InvalidVersion:
            print(f"Skipping {tag}, which is not a version", file=sys.stderr)
            continue
        if version in found:
            raise SystemExit(f"{tag} and {found[version]} give the same version")
        found[version] = tag
    return found


def extract(repo: Path, tag: str, dest: Path) -> None:
    """Copies `site/web` as of tag to dest, with links replaced by their targets.

    The whole tree is extracted,
    since `site/web` holds links to files elsewhere in the repository.
    """
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "tree.tar"
        git(repo, "archive", f"--output={archive}", tag)
        with tarfile.open(archive) as tar:
            tar.extractall(tmp, filter="data")
        shutil.copytree(Path(tmp) / WEB, dest)


def write_version(copy: Path, version: str, directory: str) -> None:
    info = {"version": version, "dir": directory, "root": "../"}
    (copy / "version.json").write_text(json.dumps(info, indent=2) + "\n")


def redirect(page: PurePosixPath, top: str) -> str:
    """HTML for the unversioned address of page, which redirects to page in version top.

    The redirect keeps the query and the hash, which holds the page's inputs.
    """
    path = (
        page.parent.as_posix() + "/" if page.name == "index.html" else page.as_posix()
    )
    target = "../" * (len(page.parts) - 1) + f"{top}/" + path.removeprefix("./")
    return REDIRECT.format(href=html.escape(target), js=json.dumps(target))


def build(repo: Path, out: Path, dev_version: str) -> dict:
    """Writes the versioned site of repo to out, which must not exist.

    Returns the contents of `versions.json`.
    """
    tags = releases(repo)
    ordered = sorted(tags, reverse=True)
    out.mkdir(parents=True)
    for version in ordered:
        extract(repo, tags[version], out / str(version))
        write_version(out / str(version), str(version), str(version))
    # copytree follows links, so the copy holds their targets
    shutil.copytree(repo / WEB, out / DEV)
    write_version(out / DEV, dev_version, DEV)

    latest = next((v for v in ordered if not v.is_prerelease), None)
    top = str(latest) if latest else DEV
    html_pages = sorted(
        PurePosixPath(p.relative_to(out / top).as_posix())
        for p in (out / top).rglob("*.html")
    )
    clash = sorted({p.parts[0] for p in html_pages if (out / p.parts[0]).exists()})
    if clash:
        raise SystemExit(f"Redirects to {top} would overwrite {', '.join(clash)}")
    for page in html_pages:
        (out / page).parent.mkdir(parents=True, exist_ok=True)
        (out / page).write_text(redirect(page, top))

    index = {
        "latest": str(latest) if latest else None,
        "dev": dev_version,
        "releases": [str(v) for v in ordered],
    }
    (out / "versions.json").write_text(json.dumps(index, indent=2) + "\n")
    return index


def main(argv: list[str]) -> None:
    out = Path(argv[0])
    if out.exists():
        if not (out / "versions.json").exists():
            raise SystemExit(
                f"{out} exists and holds no versions.json, so it is left in place"
            )
        shutil.rmtree(out)
    repo = Path(git(Path(), "rev-parse", "--show-toplevel").strip())
    index = build(repo, out, importlib.metadata.version("stopping-sim"))
    print(f"Wrote {out}: {json.dumps(index)}")


if __name__ == "__main__":
    main(sys.argv[1:])
