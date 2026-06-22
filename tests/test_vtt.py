"""Parsing / cleaning edge cases (ported from the original 16-case harness)."""

from __future__ import annotations

import os

import pytest

from yt2md.vtt import Segment, clean_text, parse_vtt

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def texts(segs: list[Segment]) -> list[str]:
    return [s.text for s in segs]


def test_html_entities_decoded(make_vtt):
    vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nTom &amp; Jerry&nbsp;say it&#39;s &gt;9000\n"
    assert parse_vtt(make_vtt(vtt))[0].text == "Tom & Jerry say it's >9000"


def test_rolling_derolled(make_vtt):
    vtt = (
        "WEBVTT\n\n"
        "00:00:00.100 --> 00:00:02.000\n \nHi<00:00:00.400><c> there</c>\n\n"
        "00:00:02.000 --> 00:00:02.010\nHi there\n \n\n"
        "00:00:02.010 --> 00:00:04.000\nHi there\nfriends<00:00:02.500><c> welcome</c>\n"
    )
    assert texts(parse_vtt(make_vtt(vtt))) == ["Hi there", "friends welcome"]


def test_rolling_short_fractional_seconds(make_vtt):
    vtt = (
        "WEBVTT\n\n"
        "00:00:00.100 --> 00:00:02.000\n \nHi<00:00:00.4><c> there</c>\n\n"
        "00:00:02.010 --> 00:00:04.000\nHi there\nfriends<00:00:02.5><c> welcome</c>\n"
    )
    assert texts(parse_vtt(make_vtt(vtt))) == ["Hi there", "friends welcome"]


def test_music_annotations_preserved(make_vtt):
    vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n[Music]\n\n00:00:02.000 --> 00:00:03.000\n[Applause] hello\n"
    assert texts(parse_vtt(make_vtt(vtt))) == ["[Music]", "[Applause] hello"]


def test_empty_cues_skipped(make_vtt):
    vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n \n\n00:00:02.000 --> 00:00:03.000\nreal text\n"
    assert texts(parse_vtt(make_vtt(vtt))) == ["real text"]


def test_multiline_joined(make_vtt):
    vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nfirst line\nsecond line\n"
    assert parse_vtt(make_vtt(vtt))[0].text == "first line second line"


def test_unicode_preserved(make_vtt):
    vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\nこんにちは 世界\n\n00:00:02.000 --> 00:00:03.000\nمرحبا بالعالم\n"
    segs = parse_vtt(make_vtt(vtt))
    assert segs[0].text == "こんにちは 世界" and segs[1].text == "مرحبا بالعالم"


def test_cue_settings_stripped(make_vtt):
    vtt = "WEBVTT\n\n00:01:05.500 --> 00:01:07.000 align:start position:0%\nhello\n"
    seg = parse_vtt(make_vtt(vtt))[0]
    assert seg.hms == "00:01:05" and seg.sec == 65


def test_consecutive_duplicates_collapsed(make_vtt):
    vtt = (
        "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\nsame\n\n"
        "00:00:02.000 --> 00:00:03.000\nsame\n\n"
        "00:00:03.000 --> 00:00:04.000\ndifferent\n"
    )
    assert texts(parse_vtt(make_vtt(vtt))) == ["same", "different"]


def test_overlapping_cues_in_order(make_vtt):
    vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:05.000\nalpha\n\n00:00:03.000 --> 00:00:07.000\nbeta\n"
    assert [s.hms for s in parse_vtt(make_vtt(vtt))] == ["00:00:01", "00:00:03"]


def test_speaker_labels_preserved(make_vtt):
    vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n>> Kun: hello everyone\n"
    assert parse_vtt(make_vtt(vtt))[0].text == ">> Kun: hello everyone"


def test_hours_timestamp(make_vtt):
    vtt = "WEBVTT\n\n01:02:03.000 --> 01:02:05.000\nlate in video\n"
    seg = parse_vtt(make_vtt(vtt))[0]
    assert seg.hms == "01:02:03" and seg.sec == 3723


def test_zero_width_stripped(make_vtt):
    zw, bom = chr(0x200B), chr(0xFEFF)
    vtt = f"WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n{zw}{zw} {zw}hello{zw} {zw}world{bom}\n"
    assert parse_vtt(make_vtt(vtt))[0].text == "hello world"


def test_clean_text_direct():
    assert clean_text("a &amp; <c>b</c>   c") == "a & b c"


@pytest.mark.skipif(
    not os.path.exists(os.path.join(FIXTURES, "clean.vtt")), reason="fixture absent"
)
def test_real_clean_fixture_parses():
    segs = parse_vtt(os.path.join(FIXTURES, "clean.vtt"))
    assert len(segs) > 100 and all(s.text for s in segs)


@pytest.mark.skipif(
    not os.path.exists(os.path.join(FIXTURES, "rolling.vtt")), reason="fixture absent"
)
def test_real_rolling_fixture_derolled():
    segs = parse_vtt(os.path.join(FIXTURES, "rolling.vtt"))
    seen = [s.text for s in segs]
    # de-roll must leave no consecutive duplicate lines
    assert all(a != b for a, b in zip(seen, seen[1:], strict=False))


def test_cue_identifier_before_timestamp(make_vtt):
    # standard WebVTT: an identifier line precedes the timestamp (YouTube omits these)
    vtt = (
        "WEBVTT\n\n1\n00:00:01.000 --> 00:00:03.000\nhello\n\n"
        "intro\n00:00:03.000 --> 00:00:05.000\nworld\n"
    )
    assert texts(parse_vtt(make_vtt(vtt))) == ["hello", "world"]


def test_note_and_style_blocks_skipped(make_vtt):
    vtt = (
        "WEBVTT\n\nNOTE this is a comment\n\nSTYLE\n::cue { color: white }\n\n"
        "1\n00:00:01.000 --> 00:00:03.000\nreal cue\n"
    )
    assert texts(parse_vtt(make_vtt(vtt))) == ["real cue"]


def test_voice_tag_stripped(make_vtt):
    vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\n<v Roger Bingham>Hello there</v>\n"
    assert parse_vtt(make_vtt(vtt))[0].text == "Hello there"


@pytest.mark.parametrize("name", ["sintel-en.vtt", "sintel-de.vtt", "videojs-en.vtt"])
def test_real_world_vtt_parses(name):
    path = os.path.join(FIXTURES, name)
    if not os.path.exists(path):
        pytest.skip(f"{name} absent")
    segs = parse_vtt(path)
    assert len(segs) > 5 and all(s.text for s in segs)


def test_malformed_timestamps_dont_crash(make_vtt):
    # garbage / empty timestamps and a stray "-->" (HTML comment) must skip the
    # cue rather than raise — found via the WebVTT conformance suite
    vtt = (
        "WEBVTT\n\n"
        "xx:yy:zz --> 00:00:03.000\nbad start\n\n"
        "00:00:05.000 --> 00:00:07.000\ngood one\n\n"
        " --> \nempty\n\n"
        "STYLE\n<!-- a --> comment -->\n::cue { color: red }\n"
    )
    assert texts(parse_vtt(make_vtt(vtt))) == ["good one"]


def test_cues_without_blank_line_split(make_vtt):
    # two cues jammed together with no blank line between them -> two cues, not one
    vtt = (
        "WEBVTT\n\n"
        "00:00:01.000 --> 00:00:03.000\nfirst\n"
        "00:00:03.000 --> 00:00:05.000\nsecond\n"
    )
    assert texts(parse_vtt(make_vtt(vtt))) == ["first", "second"]
