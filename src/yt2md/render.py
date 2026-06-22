"""Render Segments to markdown / JSON strings. Pure; file writing is separate."""

from __future__ import annotations

import json

from yt2md.vtt import Segment


def group_paragraphs(segments: list[Segment], window: int = 25) -> list[tuple[str, str]]:
    """Merge consecutive segments into ~`window`-second (hms, text) paragraphs."""
    paras: list[tuple[str, str]] = []
    cur: list[str] = []
    start_sec: int | None = None
    start_hms = ""
    for seg in segments:
        if start_sec is None:
            start_sec, start_hms = seg.sec, seg.hms
        cur.append(seg.text)
        if seg.sec - start_sec >= window:
            paras.append((start_hms, " ".join(cur)))
            cur, start_sec = [], None
    if cur:
        paras.append((start_hms, " ".join(cur)))
    return paras


def render_markdown(
    title: str,
    url: str,
    segments: list[Segment],
    granularity: str = "para",
    window: int = 25,
) -> str:
    parts = [f"# {title}\n\n"]
    if url:
        parts.append(f"Source: {url}\n\n")
    if granularity == "line":
        parts.append(f"_{len(segments)} segments_\n\n")
        parts += [f"**[{seg.hms}]** {seg.text}\n\n" for seg in segments]
    else:
        paras = group_paragraphs(segments, window)
        parts.append(f"_{len(paras)} paragraphs from {len(segments)} segments_\n\n")
        parts += [f"**[{t}]** {text}\n\n" for t, text in paras]
    return "".join(parts)


def render_json(title: str, url: str, segments: list[Segment]) -> str:
    data = {
        "title": title,
        "source": url,
        "segments": [{"t": seg.hms, "sec": seg.sec, "text": seg.text} for seg in segments],
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def write_text(path: str, content: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
