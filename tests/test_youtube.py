"""yt-dlp library boundary tests — fully mocked, zero network."""

from __future__ import annotations

import urllib.error

import pytest

from yt2md import youtube
from yt2md.youtube import fetch_transcript, lang_candidates

# ---- pure language-priority logic ----


def test_lang_candidates_manual_wins():
    assert lang_candidates("en", "en", {"en", "es"}, {"en", "fr", "de"})[0] == "en"


def test_lang_candidates_original_fallback():
    # German video: prefer en, original de-DE, no manual, auto has en+de
    assert lang_candidates("en", "de-DE", set(), {"en", "de", "fr"})[:2] == ["en", "de"]


def test_lang_candidates_region_stripped():
    assert lang_candidates("de", "de-DE", {"de"}, set())[0] == "de"


# ---- mocked library boundary ----


def _info(language, manual, auto):
    """Build a fake yt-dlp info dict. Manual URLs are prefixed 'm-', auto 'a-'."""

    def tracks(prefix, langs):
        return {
            lang: [
                {"ext": "json3", "url": f"{prefix}-{lang}-json"},
                {"ext": "vtt", "url": f"{prefix}-{lang}-vtt"},
            ]
            for lang in langs
        }

    return {
        "title": "Vid",
        "language": language,
        "subtitles": tracks("m", manual),
        "automatic_captions": tracks("a", auto),
    }


def _patch(monkeypatch, info, good_urls):
    """good_urls = set of VTT URLs that return real content; others return ''."""
    monkeypatch.setattr(youtube, "_extract", lambda url: info)
    vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nhello\n"
    monkeypatch.setattr(youtube, "_http_get", lambda url: vtt if url in good_urls else "")


def test_meta_and_fetch(monkeypatch):
    _patch(monkeypatch, _info("en", ["en"], ["en", "fr"]), {"m-en-vtt"})
    title, lang, text, orig, manual = fetch_transcript("u", "en")
    assert title == "Vid" and lang == "en" and "-->" in text and manual == ["en"]


def test_fetch_falls_back_to_original(monkeypatch):
    # English requested, but original is German and only German returns content
    _patch(monkeypatch, _info("de-DE", [], ["en", "de", "fr"]), {"a-de-vtt"})
    _, lang, text, orig, _ = fetch_transcript("u", "en")
    assert lang == "de" and "-->" in text and orig == "de-DE"


def test_fetch_uses_requested_when_available(monkeypatch):
    _patch(monkeypatch, _info("de-DE", [], ["en", "de"]), {"a-en-vtt", "a-de-vtt"})
    _, lang, text, _, _ = fetch_transcript("u", "en")
    assert lang == "en" and "-->" in text


def test_fetch_no_captions(monkeypatch):
    _patch(monkeypatch, _info("de-DE", [], ["en", "de"]), set())
    _, lang, text, _, _ = fetch_transcript("u", "en")
    assert lang is None and text == ""


def test_manual_preferred_over_auto(monkeypatch):
    # same lang in both manual and auto; only the manual URL returns content,
    # so a pass proves manual is tried before auto for a given language
    _patch(monkeypatch, _info("en", ["en"], ["en"]), {"m-en-vtt"})
    _, lang, text, _, _ = fetch_transcript("u", "en")
    assert lang == "en" and "-->" in text


# ---- HTTP robustness (retry on transient errors, clean failure otherwise) ----


class _Resp:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return b"WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nok\n"


def test_http_get_retries_on_429(monkeypatch):
    calls = {"n": 0}

    def urlopen(req, timeout=30):
        calls["n"] += 1
        if calls["n"] < 3:
            raise urllib.error.HTTPError(req.full_url, 429, "rate", {}, None)
        return _Resp()

    monkeypatch.setattr(youtube.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(youtube.time, "sleep", lambda s: None)
    assert "-->" in youtube._http_get("http://x")
    assert calls["n"] == 3  # two 429s, then success


def test_http_get_raises_caption_error_on_persistent_429(monkeypatch):
    def urlopen(req, timeout=30):
        raise urllib.error.HTTPError(req.full_url, 429, "rate", {}, None)

    monkeypatch.setattr(youtube.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(youtube.time, "sleep", lambda s: None)
    with pytest.raises(youtube.CaptionError):
        youtube._http_get("http://x", retries=2)
