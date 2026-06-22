"""WebVTT parsing and text cleaning — pure functions, no I/O."""

from __future__ import annotations

import html
import re
from collections.abc import Iterable, Iterator
from typing import NamedTuple

WORDTAG = re.compile(r"<\d{1,2}:\d{2}:\d{2}\.\d{1,3}>")
# Zero-width / invisible format chars some caption tracks use for positioning.
# Python's \s does NOT match these, so collapsing whitespace alone leaves them.
_ZERO_WIDTH = (0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF, 0x00AD, 0x180E)
_ZW_CLASS = "".join(map(chr, _ZERO_WIDTH))
# One pass strips HTML/VTT tags OR zero-width chars. Ordered alternation tries
# the tag branch first at each position, so the result is identical to removing
# tags first and zero-width chars second.
_STRIP = re.compile(r"<[^>]+>|[" + _ZW_CLASS + "]")


class Segment(NamedTuple):
    """One caption segment: start time (seconds + HH:MM:SS) and cleaned text."""

    sec: int
    hms: str
    text: str


def hms(t: str) -> str:
    """'00:01:23.456 align:start' -> '00:01:23'."""
    return t.strip().split(" ")[0].split(".")[0]


def _secs_from_hms(h: str) -> int:
    parts = [int(p) for p in h.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0)
    return parts[-3] * 3600 + parts[-2] * 60 + parts[-1]


def to_secs(t: str) -> int:
    return _secs_from_hms(hms(t))


def clean_text(text: str) -> str:
    if "&" in text:  # html.unescape is a no-op without an entity; skip it
        text = html.unescape(text)
    text = _STRIP.sub("", text)
    return " ".join(text.split())  # collapse whitespace + strip, faster than \s+ regex


def _split_cues(lines: Iterable[str]) -> Iterator[list[str]]:
    """Yield raw cue blocks. WebVTT cues split on truly empty lines only;
    a whitespace-only line stays inside the cue."""
    block: list[str] = []
    for raw in lines:
        line = raw.rstrip("\r\n")
        if line == "":
            if block:
                yield block
                block = []
        else:
            block.append(line)
    if block:
        yield block


def _parse_cues(blocks: Iterable[list[str]]) -> list[Segment]:
    out: list[Segment] = []
    last: str | None = None
    for block in blocks:
        # every line with "-->" starts a cue. A block normally holds one, but cues
        # not separated by a blank line share a block, so split on each timestamp.
        # (header/NOTE/STYLE/REGION blocks have no "-->" line and are skipped.)
        ts_indices = [i for i, line in enumerate(block) if "-->" in line]
        for j, ti in enumerate(ts_indices):
            h = hms(block[ti].split("-->")[0])
            try:
                sec = _secs_from_hms(h)
            except ValueError:
                continue  # malformed timestamp (or stray "-->") — skip, don't crash
            end = ts_indices[j + 1] if j + 1 < len(ts_indices) else len(block)
            body = block[ti + 1 : end]
            tagged = [line for line in body if WORDTAG.search(line)]
            if tagged:  # rolling auto-caption: keep only the new-content lines
                body = tagged
            text = clean_text(" ".join(body))
            if not text or text == last:
                continue
            out.append(Segment(sec, h, text))
            last = text
    return out


def parse_vtt_text(text: str) -> list[Segment]:
    """Parse WebVTT content (a string), de-rolling rolling auto-captions."""
    return _parse_cues(_split_cues(text.splitlines(keepends=True)))


def parse_vtt(path: str) -> list[Segment]:
    """Parse a WebVTT file, de-rolling rolling auto-captions."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        return _parse_cues(_split_cues(fh))
