"""Assemble the versioned site from the `site-v*` tags and the working tree.

Run as `uv run python -m stopping_sim.pages _site` in `site/`.
Each tag's `site/web/` is copied to `<version>/` and the working tree's to `dev/`.
The newest release that is not a pre-release is also copied to the root,
or `dev/` while there is no such release.
Each copy gets a `version.json` with its version, its directory
and the path up to the site root,
and the root gets a `versions.json` with the newest release, the dev version
and every release.
"""

from __future__ import annotations

import importlib.metadata
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from packaging.version import InvalidVersion, Version

TAG_PREFIX = "site-v"
WEB = "site/web"
DEV = "dev"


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


def write_version(copy: Path, version: str, directory: str, root: str) -> None:
    info = {"version": version, "dir": directory, "root": root}
    (copy / "version.json").write_text(json.dumps(info, indent=2) + "\n")


def build(repo: Path, out: Path, dev_version: str) -> dict:
    """Writes the versioned site of repo to out, which must not exist.

    Returns the contents of `versions.json`.
    """
    tags = releases(repo)
    ordered = sorted(tags, reverse=True)
    out.mkdir(parents=True)
    for version in ordered:
        extract(repo, tags[version], out / str(version))
        write_version(out / str(version), str(version), str(version), "../")
    # copytree follows links, so the copy holds their targets
    shutil.copytree(repo / WEB, out / DEV)
    write_version(out / DEV, dev_version, DEV, "../")

    latest = next((v for v in ordered if not v.is_prerelease), None)
    top = str(latest) if latest else DEV
    clash = sorted(p.name for p in (out / top).iterdir() if (out / p.name).exists())
    if clash:
        raise SystemExit(
            f"The copy of {top} at the root would overwrite {', '.join(clash)}"
        )
    shutil.copytree(out / top, out, dirs_exist_ok=True)
    write_version(out, top if latest else dev_version, top, "./")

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
