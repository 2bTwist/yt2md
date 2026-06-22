"""CLI orchestration tests — fetch is mocked, no network."""

from __future__ import annotations

import sys

import pytest

from yt2md import cli


def _run(argv, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["yt2md", *argv])
    cli.main()


def test_local_vtt(monkeypatch, tmp_path):
    vtt = tmp_path / "in.vtt"
    vtt.write_text("WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nhello world\n")
    _run([str(vtt), "-o", "out"], monkeypatch, tmp_path)
    assert "hello world" in (tmp_path / "out.md").read_text()


def test_url_writes_md_json_and_keep_vtt(monkeypatch, tmp_path):
    vtt_text = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nfrom url\n"
    monkeypatch.setattr(
        cli, "fetch_transcript", lambda url, lang: ("Vid", "en", vtt_text, "en", ["en"])
    )
    _run(["https://x/watch?v=1", "-o", "out", "--json", "--keep-vtt"], monkeypatch, tmp_path)
    assert "from url" in (tmp_path / "out.md").read_text()
    assert (tmp_path / "out.json").exists()
    assert (tmp_path / "out.vtt").read_text() == vtt_text  # raw .vtt saved verbatim


def test_translation_note_in_output(monkeypatch, tmp_path, capsys):
    vtt_text = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\ntranslated\n"
    monkeypatch.setattr(
        cli, "fetch_transcript", lambda url, lang: ("Vid", "en", vtt_text, "de", [])
    )
    _run(["https://x/watch?v=1", "-o", "out"], monkeypatch, tmp_path)
    assert "auto-translated from original de" in capsys.readouterr().out


def test_fetch_error_exits_cleanly(monkeypatch, tmp_path):
    def boom(url, lang):
        raise cli.CaptionError("caption download failed (HTTP 429)")

    monkeypatch.setattr(cli, "fetch_transcript", boom)
    with pytest.raises(SystemExit):
        _run(["https://x/watch?v=1"], monkeypatch, tmp_path)


def test_no_captions_exits(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "fetch_transcript", lambda url, lang: ("Vid", None, "", "de", ["de"]))
    with pytest.raises(SystemExit):
        _run(["https://x/watch?v=1"], monkeypatch, tmp_path)
