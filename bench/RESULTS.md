# Parse → Markdown performance

**Metric:** wall-clock of `parse_vtt` + `render_markdown` (paragraph mode), best-of-25
(the floor; noise only inflates, so `min` is the honest CPU number).

**NOT measured:** network / `yt-dlp` download. That path is network-bound and dominates
real end-to-end time; this work targets only the CPU-bound conversion.

**Method (rigor):** an optimization is kept only if (a) output stays **byte-identical**
to the original (golden `.md` + `.json` diff and the 29 edge-case tests) and (b) the
speedup **reproduces** across runs on a fixed corpus (`bench/corpus/`).

## Results (Apple Silicon, Python 3.14.6)

| input | segs | baseline | +pure-Python | +mypyc compiled |
|---|---:|---:|---:|---:|
| clean.vtt | 448 | 5057 ns/seg | 3310 | **3044** |
| rolling.vtt | 1146 | 5945 | 5433 | **3768** |
| big30k.vtt | 30000 | 2738 | 1645 | **1400** |

big30k wall-clock: **82 ms → 49 ms (pure) → 42 ms (compiled)**, ~2× end-to-end.

## What moved the needle

- **Pure-Python (~40%):** fold the 3 cleaning regex passes into 1 combined + precompiled
  regex; guard `html.unescape` behind `"&" in text`; compute `hms` once per segment;
  single-pass de-roll; `Segment` as a `NamedTuple` (C-level construction vs frozen-dataclass
  `__setattr__`). The single biggest win was replacing the `\s+` regex with
  `" ".join(text.split())`.
- **mypyc (~15% more):** compiles the Python glue (loops, the `read_cues` generator,
  call overhead) to a C extension. Upside is bounded because the hot ops (`re.sub`,
  `str.split`, `html.unescape`) are already native C — mypyc cannot speed those.

## Why not "nanoseconds per segment"

The conversion is fundamentally O(characters): every byte is scanned by the tag-strip
regex and the whitespace split, both native ops already. Reaching tens-of-ns/segment
would require a bespoke non-regex scanner (Rust/SIMD), not worth it for a sub-50 ms
30k-segment transcript, and no Rust toolchain is installed. **~1400 ns/seg is the
practical floor** for this algorithm on this stack.

## Optional compiled accelerator

The package ships pure Python (`vtt.py`), installable everywhere, no toolchain. To build
the local accelerator (a same-named `.so` automatically shadows `vtt.py` when present):

```
uv run mypyc src/yt2md/vtt.py
```

Requires a C compiler. The `.so` is gitignored (platform-specific build artifact);
removing it falls back to pure Python with identical behavior.

## Reproduce

```
uv run python bench/gen_corpus.py 30000 bench/corpus/big30k.vtt
uv run python bench/run.py bench/corpus/clean.vtt bench/corpus/rolling.vtt bench/corpus/big30k.vtt
```
