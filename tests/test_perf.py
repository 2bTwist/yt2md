"""Loose perf-regression floor: trips on algorithmic blowups (O(n^2)), not CI jitter.

Passes for both the pure-Python module and the mypyc-compiled .so (same source).
"""

from __future__ import annotations

import time

from yt2md.render import render_markdown
from yt2md.vtt import parse_vtt


def _make_big(tmp_path, n: int) -> str:
    out = ["WEBVTT", ""]
    t = 0
    for i in range(n):
        h, rem = divmod(t, 3600)
        m, s = divmod(rem, 60)
        out.append(f"{h:02d}:{m:02d}:{s:02d}.000 --> {h:02d}:{m:02d}:{s:02d}.500")
        out.append(f"word{i} more body text for the caption segment here")
        out.append("")
        t += 2
    p = tmp_path / "big.vtt"
    p.write_text("\n".join(out), encoding="utf-8")
    return str(p)


def test_parse_render_throughput_floor(tmp_path):
    n = 5000
    path = _make_big(tmp_path, n)
    parse_vtt(path)  # warmup
    t0 = time.perf_counter()
    segs = parse_vtt(path)
    md = render_markdown("T", "", segs)
    dt = time.perf_counter() - t0
    assert len(segs) == n and md
    # very loose floor: >25k seg/s (we measure >300k pure, >600k compiled);
    # only an algorithmic regression (e.g. O(n^2)) can breach this.
    assert dt < n / 25_000, f"parse+render too slow: {dt * 1000:.1f}ms for {n} segments"
