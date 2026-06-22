"""Baseline benchmark + profile for the parse->markdown pipeline.

Metric: wall-clock of parse_vtt + render_markdown (paragraph mode), best-of-N
(the floor; noise only inflates, so min is the honest CPU number). Explicitly
NOT measured: network / yt-dlp download (that path is network-bound).
"""

from __future__ import annotations

import cProfile
import io
import pstats
import sys
import time

from yt2md.render import render_markdown
from yt2md.vtt import parse_vtt


def pipeline(path: str) -> tuple[str, int]:
    segs = parse_vtt(path)
    return render_markdown("Bench", "", segs), len(segs)


def timed(path: str, reps: int = 25) -> float:
    _, n = pipeline(path)  # warmup
    times = []
    for _ in range(reps):
        t0 = time.perf_counter()
        pipeline(path)
        times.append(time.perf_counter() - t0)
    best = min(times)
    name = path.rsplit("/", 1)[-1]
    print(
        f"{name:>16}: {n:>7} segs | best {best * 1000:8.3f} ms "
        f"| {n / best:12,.0f} seg/s | {best / n * 1e9:9.1f} ns/seg"
    )
    return best


def profile(path: str, reps: int = 20) -> None:
    pr = cProfile.Profile()
    pr.enable()
    for _ in range(reps):
        pipeline(path)
    pr.disable()
    s = io.StringIO()
    pstats.Stats(pr, stream=s).sort_stats("tottime").print_stats(10)
    print(s.getvalue())


if __name__ == "__main__":
    paths = sys.argv[1:]
    for p in paths:
        timed(p)
    if paths:
        print("=== cProfile (largest input, tottime) ===")
        profile(paths[-1])
