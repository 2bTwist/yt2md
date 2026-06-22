# yt2md

Convert YouTube captions (or any WebVTT file) into clean, **timestamped markdown**
so you can ask an LLM questions about a video and point at specific moments.

```
yt2md "https://www.youtube.com/watch?v=…"   # -> <Title>.md
```

## Install

Python 3.10+. `yt-dlp` is pulled in automatically.

```
uv tool install git+https://github.com/2bTwist/yt2md
# or
pipx install git+https://github.com/2bTwist/yt2md
```

## Usage

```
yt2md <youtube-url>             # paragraph-grouped markdown -> <Title>.md
yt2md <url> --json              # also write <Title>.json (lossless, per-segment)
yt2md <url> --granularity line  # one timestamp per caption segment
yt2md <url> --lang de           # preferred language (falls back to the original)
yt2md <url> --keep-vtt          # also save the raw .vtt
yt2md path/to/file.vtt          # convert a local .vtt directly
yt2md --version
```

## How it works

- Uses the **yt-dlp library** to extract video info once and fetch the chosen
  caption track's VTT directly — ~2.5× faster than shelling out to the CLI twice,
  with retry/backoff on transient (429/5xx) errors.
- **Language-aware:** prefers your `--lang`, falls back to the video's original
  language, and notes when a track is auto-translated.
- **Robust WebVTT parser:** de-rolls YouTube's rolling auto-captions; handles cue
  identifiers, `<v>` voice tags, `NOTE`/`STYLE` blocks, zero-width chars, and
  malformed timestamps. Survives the full WebVTT conformance suite
  (w3c + web-platform-tests, 198 files, zero crashes).

Real-world latency is network-bound (~2s for a YouTube fetch). The parse →
markdown step itself is ~1 ms for a typical video and ~40 ms for a 10-hour one.

## Development

```
uv sync
uv run pytest          # test suite
uv run ruff check .    # lint
uv run ruff format .   # format
uv run mypy            # strict type-check
```

Optional compiled accelerator (the pure-Python `vtt.py` ships and is the fallback):

```
uv run mypyc src/yt2md/vtt.py     # builds a .so that shadows vtt.py when present
```

Benchmarks and the conformance robustness check:

```
uv run python bench/gen_corpus.py 30000 bench/corpus/big30k.vtt
uv run python bench/run.py bench/corpus/*.vtt
uv run python bench/conformance.py   # parser vs the WebVTT conformance suites
```
