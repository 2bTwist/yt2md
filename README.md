# yt2md

Convert YouTube captions into clean, **timestamped markdown** so you can ask an LLM questions about a video and point at specific moments.

- Pulls the best caption track via `yt-dlp` (prefers a clean track; de-rolls raw auto-captions).
- Emits paragraph-grouped markdown by default; `--json` adds a lossless per-segment sidecar.
- Language-aware: prefers your language, falls back to the original and tells you.

`yt-dlp` is installed automatically as a dependency.

## Usage

```
yt2md <youtube-url>             # -> <Title>.md  (paragraph-grouped)
yt2md <url> --json              # also write <Title>.json
yt2md <url> --granularity line  # per-segment timestamps
yt2md <url> --lang de           # preferred caption language (default: en)
yt2md path/to/file.vtt          # convert a local .vtt directly
```

## Status

Early package extraction of a working single-file tool. Module decomposition,
pytest suite, lint/type tooling, CI, and a compiled fast-path are tracked in the
implementation plan.
