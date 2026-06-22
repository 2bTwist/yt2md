"""Rendering tests — now unit-testable because render is split from file I/O."""

from __future__ import annotations

import json

from yt2md.render import group_paragraphs, render_json, render_markdown
from yt2md.vtt import Segment


def segs() -> list[Segment]:
    return [Segment(0, "00:00:00", "hello world"), Segment(30, "00:00:30", "second part")]


def test_paragraph_grouping_splits_on_window():
    # the boundary-crossing segment closes the current paragraph (included in it),
    # so a split needs a 3rd segment to open the next paragraph
    three = [
        Segment(0, "00:00:00", "a"),
        Segment(30, "00:00:30", "b"),
        Segment(60, "00:01:00", "c"),
    ]
    g = group_paragraphs(three, window=25)
    assert g == [("00:00:00", "a b"), ("00:01:00", "c")]


def test_paragraph_grouping_merges_within_window():
    g = group_paragraphs(segs(), window=60)
    assert len(g) == 1 and g[0][1] == "hello world second part"


def test_render_markdown_para_header_and_body():
    md = render_markdown("T", "http://x", segs())
    assert md.startswith("# T\n\nSource: http://x\n\n")
    assert "**[00:00:00]** hello world" in md
    assert md.endswith("\n\n")


def test_render_markdown_line_one_per_segment():
    md = render_markdown("T", "", segs(), granularity="line")
    assert "_2 segments_" in md and md.count("**[") == 2


def test_render_json_shape():
    j = json.loads(render_json("T", "u", segs()))
    assert j["title"] == "T" and j["source"] == "u"
    assert j["segments"][0] == {"t": "00:00:00", "sec": 0, "text": "hello world"}
