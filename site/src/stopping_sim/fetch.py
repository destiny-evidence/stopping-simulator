"""Download the stopping-method evaluation results of Repke et al. (2026) from Zenodo.

Run as `uv run python -m stopping_sim.fetch data/zenodo-18303280`.
Files whose MD5 checksum matches the record are skipped, so rerunning the
command completes or repairs a partial download.
"""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

RECORD = "https://zenodo.org/api/records/18303280"


def _open(url: str):
    request = urllib.request.Request(url, headers={"User-Agent": "stopping-sim"})
    return urllib.request.urlopen(request, timeout=60)


def md5(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "md5").hexdigest()


def fetch(record_url: str, dest: Path) -> tuple[int, int]:
    """Download the files of a Zenodo record into dest.

    Returns the numbers of files downloaded and of files already present.
    """
    with _open(record_url) as r:
        files = json.load(r)["files"]
    dest.mkdir(parents=True, exist_ok=True)
    downloaded = 0
    for f in files:
        key = f["key"]
        if Path(key).name != key or key.startswith("."):
            raise ValueError(f"unexpected file name in record: {key!r}")
        algorithm, _, expected = f["checksum"].partition(":")
        if algorithm != "md5":
            raise ValueError(f"unexpected checksum for {key}: {f['checksum']}")
        target = dest / key
        if target.exists() and md5(target) == expected:
            continue
        part = dest / f".{key}.part"
        digest = hashlib.md5()
        with _open(f["links"]["self"]) as r, part.open("wb") as out:
            while chunk := r.read(1 << 20):
                digest.update(chunk)
                out.write(chunk)
        if digest.hexdigest() != expected:
            part.unlink()
            raise ValueError(f"checksum mismatch for {key}")
        part.replace(target)
        downloaded += 1
    return downloaded, len(files) - downloaded


if __name__ == "__main__":
    dest = Path(sys.argv[1] if len(sys.argv) > 1 else "data/zenodo-18303280")
    downloaded, present = fetch(RECORD, dest)
    print(f"{dest}: {downloaded} downloaded, {present} already present")
