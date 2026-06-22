"""Generate a large, deterministic synthetic VTT for benchmarking.

Usage: python bench/gen_corpus.py <n_cues> <out.vtt>
Deterministic (no randomness) so benchmarks are reproducible.
"""

from __future__ import annotations

import sys

_WORDS = [
    "the",
    "quick",
    "brown",
    "fox",
    "jumps",
    "over",
    "a",
    "lazy",
    "dog",
    "while",
    "pondering",
    "agentic",
    "engineering",
    "workflows",
    "and",
    "caption",
    "parsing",
    "throughput",
    "today",
]


def gen(n: int, path: str) -> None:
    out = ["WEBVTT", ""]
    t = 0
    for i in range(n):
        h, rem = divmod(t, 3600)
        m, s = divmod(rem, 60)
        h2, rem2 = divmod(t + 3, 3600)
        m2, s2 = divmod(rem2, 60)
        text = " ".join(_WORDS[(i + j) % len(_WORDS)] for j in range(8))
        out.append(f"{h:02d}:{m:02d}:{s:02d}.000 --> {h2:02d}:{m2:02d}:{s2:02d}.000")
        out.append(text)
        out.append("")
        t += 3
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))


if __name__ == "__main__":
    gen(int(sys.argv[1]), sys.argv[2])
