import json
import os
import subprocess
from pathlib import Path

import pytest

from stopping_sim import pages


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def commit(repo: Path, page: str, tag: str | None = None) -> None:
    """Commits page as the landing page, and tags the commit when tag is given."""
    (repo / "site/web/index.html").write_text(page)
    git(repo, "add", "-A")
    git(repo, "commit", "-m", page)
    if tag:
        git(repo, "tag", tag)


def read(path: Path):
    return json.loads(path.read_text())


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A repository with the site's layout.

    `site/web` holds links to a directory and a file elsewhere in the repository.
    """
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "test")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "test@example.com")
    repo = tmp_path / "repo"
    (repo / "site/web/check").mkdir(parents=True)
    (repo / "site/web/check/index.html").write_text("check")
    (repo / "js/src").mkdir(parents=True)
    (repo / "js/src/index.mjs").write_text("export {};\n")
    (repo / "site/web/buscar").symlink_to("../../js/src")
    (repo / "site/calibration").mkdir()
    (repo / "site/calibration/reviews.json").write_text("[]\n")
    (repo / "site/web/check/reviews.json").symlink_to("../../calibration/reviews.json")
    git(repo, "init", "-q", "-b", "main")
    return repo


def test_build(repo, tmp_path):
    commit(repo, "0.1.0", "site-v0.1.0")
    commit(repo, "0.2.0rc1", "site-v0.2.0rc1")
    git(repo, "tag", "site-vnext")
    git(repo, "tag", "buscarpy-v9.0.0")
    (repo / "site/web/index.html").write_text("working tree")
    out = tmp_path / "out"
    pages.build(repo, out, "0.2.0rc2.dev1+gabc")

    assert (out / "0.1.0/index.html").read_text() == "0.1.0"
    assert (out / "0.2.0rc1/index.html").read_text() == "0.2.0rc1"
    assert (out / "dev/index.html").read_text() == "working tree"
    assert (out / "index.html").read_text() == "0.1.0"
    assert sorted(p.name for p in out.iterdir()) == [
        "0.1.0",
        "0.2.0rc1",
        "buscar",
        "check",
        "dev",
        "index.html",
        "version.json",
        "versions.json",
    ]
    for copy in (out, out / "0.1.0", out / "dev"):
        assert not (copy / "buscar").is_symlink()
        assert (copy / "buscar/index.mjs").read_text() == "export {};\n"
        assert not (copy / "check/reviews.json").is_symlink()
        assert (copy / "check/reviews.json").read_text() == "[]\n"

    assert read(out / "versions.json") == {
        "latest": "0.1.0",
        "dev": "0.2.0rc2.dev1+gabc",
        "releases": ["0.2.0rc1", "0.1.0"],
    }
    assert read(out / "version.json") == {
        "version": "0.1.0",
        "dir": "0.1.0",
        "root": "./",
    }
    assert read(out / "0.1.0/version.json") == {
        "version": "0.1.0",
        "dir": "0.1.0",
        "root": "../",
    }
    assert read(out / "dev/version.json") == {
        "version": "0.2.0rc2.dev1+gabc",
        "dir": "dev",
        "root": "../",
    }


def test_releases_sort_by_version(repo):
    commit(repo, "a", "site-v0.9.0")
    git(repo, "tag", "site-v0.10.0")
    assert [str(v) for v in sorted(pages.releases(repo), reverse=True)] == [
        "0.10.0",
        "0.9.0",
    ]

    git(repo, "tag", "site-v0.10")
    with pytest.raises(SystemExit, match="same version"):
        pages.releases(repo)


def test_without_release_the_root_is_dev(repo, tmp_path):
    commit(repo, "main", "site-v0.1.0rc1")
    out = tmp_path / "out"
    pages.build(repo, out, "0.1.0rc2.dev1+gabc")

    assert (out / "index.html").read_text() == "main"
    assert read(out / "versions.json")["latest"] is None
    assert read(out / "version.json") == {
        "version": "0.1.0rc2.dev1+gabc",
        "dir": "dev",
        "root": "./",
    }


def test_root_copy_must_not_overwrite_a_version(repo, tmp_path):
    (repo / "site/web/dev").mkdir()
    (repo / "site/web/dev/index.html").write_text("a page named dev")
    commit(repo, "main")
    with pytest.raises(SystemExit, match="overwrite dev"):
        pages.build(repo, tmp_path / "out", "0.1.dev1+gabc")


def test_main_leaves_other_directories_in_place(tmp_path):
    (tmp_path / "web").mkdir()
    (tmp_path / "web/index.html").write_text("page")
    with pytest.raises(SystemExit, match="left in place"):
        pages.main([str(tmp_path / "web")])
    assert (tmp_path / "web/index.html").exists()
