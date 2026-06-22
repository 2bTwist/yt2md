"""Run the parser against the WebVTT conformance suites (robustness check).

Clones the w3c/webvtt.js and web-platform-tests WebVTT suites to a temp dir and
parses every .vtt. Intentionally-malformed files that parse to zero segments are
fine; an unhandled exception is a real bug. Exits non-zero if anything crashes.

Usage: uv run python bench/conformance.py
"""

from __future__ import annotations

import glob
import subprocess
import sys
import tempfile

from yt2md.vtt import parse_vtt

SUITES = [
    ("w3c/webvtt.js", "https://github.com/w3c/webvtt.js", None),
    ("web-platform-tests", "https://github.com/web-platform-tests/wpt", "webvtt"),
]


def _clone(url: str, dest: str, sparse: str | None) -> None:
    cmd = ["git", "clone", "-q", "--depth", "1"]
    if sparse:
        cmd += ["--filter=blob:none", "--sparse"]
    cmd += [url, dest]
    subprocess.run(cmd, check=True)
    if sparse:
        subprocess.run(["git", "-C", dest, "sparse-checkout", "set", sparse], check=True)


def main() -> int:
    total = with_segments = empty = 0
    crashes: list[tuple[str, str, str]] = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, (name, url, sparse) in enumerate(SUITES):
            dest = f"{tmp}/suite{i}"
            print(f"cloning {name} ...", flush=True)
            try:
                _clone(url, dest, sparse)
            except subprocess.CalledProcessError as e:
                print(f"  clone failed ({e}); skipping")
                continue
            root = f"{dest}/{sparse}" if sparse else dest
            for f in sorted(glob.glob(f"{root}/**/*.vtt", recursive=True)):
                total += 1
                try:
                    if parse_vtt(f):
                        with_segments += 1
                    else:
                        empty += 1
                except Exception as e:  # any crash here is the bug we hunt
                    crashes.append((f.rsplit("/", 1)[-1], type(e).__name__, str(e)[:90]))

    print(f"\ntotal={total}  with-segments={with_segments}  empty={empty}  CRASHED={len(crashes)}")
    for fname, etype, msg in crashes:
        print(f"  CRASH {etype}: {fname} | {msg}")
    return 1 if crashes else 0


if __name__ == "__main__":
    sys.exit(main())
