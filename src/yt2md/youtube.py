"""Caption acquisition via the yt-dlp Python library.

Using the library (not the CLI) extracts video info exactly once and exposes the
caption-track URLs directly, so we fetch the chosen VTT with a single HTTP GET
instead of paying yt-dlp's video-info extraction twice (~2x faster, verified).
"""

from __future__ import annotations

import time
import urllib.error
import urllib.request
from typing import Any

import yt_dlp

_YDL_OPTS = {"skip_download": True, "quiet": True, "no_warnings": True}
_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) yt2md"


class CaptionError(RuntimeError):
    """Network or extraction failure while fetching captions."""


def lang_candidates(prefer: str, language: str, manual: set[str], auto: set[str]) -> list[str]:
    """Ordered langs to try. Metadata lists ~150 auto-translation targets that
    often won't yield content, so we order by reliability and the caller tries each
    until one returns a VTT. Base-match languages (strip region: de-DE -> de)."""
    orig = (language or "").split("-")[0]

    def match(langs: set[str], target: str) -> str | None:
        if not target:
            return None
        for lang in sorted(langs):
            if lang.split("-")[0] == target.split("-")[0]:
                return lang
        return None

    ordered = [
        match(manual, prefer),  # 1. manual subs in requested language
        match(manual, orig),  # 2. manual subs in original language
        match(auto, prefer),  # 3. auto in requested language (may be translation)
        match(auto, orig),  # 4. auto in original language (reliable)
        sorted(manual)[0] if manual else None,  # 5. any manual
        sorted(auto)[0] if auto else None,  # 6. any auto
    ]
    out: list[str] = []
    for c in ordered:
        if c and c not in out:
            out.append(c)
    return out


def _extract(url: str) -> dict[str, Any]:
    try:
        with yt_dlp.YoutubeDL(_YDL_OPTS) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as e:
        raise CaptionError(f"could not load video: {e}") from e
    if not isinstance(info, dict):
        raise CaptionError("no video information was returned")
    if info.get("_type") == "playlist":
        raise CaptionError("that looks like a playlist — pass a single video URL")
    return info


def _meta(info: dict[str, Any]) -> tuple[str, str, dict[str, Any], dict[str, Any]]:
    title = info.get("title") or "Transcript"
    language = info.get("language") or ""
    language = "" if language in ("", "NA", "none", None) else language
    return title, language, info.get("subtitles") or {}, info.get("automatic_captions") or {}


def _vtt_url(tracks: dict[str, Any], lang: str) -> str | None:
    for fmt in tracks.get(lang, []):
        if fmt.get("ext") == "vtt":
            url: str | None = fmt.get("url")
            return url
    return None


def _http_get(url: str, retries: int = 3) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:  # noqa: S310
                text: str = r.read().decode("utf-8", "replace")
            return text
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < retries - 1:
                time.sleep(1.5 * (attempt + 1))  # transient: back off and retry
                continue
            raise CaptionError(f"caption download failed (HTTP {e.code})") from e
        except urllib.error.URLError as e:
            raise CaptionError(f"network error: {e.reason}") from e
    raise CaptionError("caption download failed after retries")


def fetch_transcript(
    url: str, prefer_lang: str = "en"
) -> tuple[str, str | None, str, str, list[str]]:
    """Return (title, chosen_lang, vtt_text, original_lang, manual_langs).

    One yt-dlp extraction; then GET candidate languages' VTT URLs in priority
    order (manual before auto for a given lang) until one returns real content.
    """
    title, language, manual, auto = _meta(_extract(url))
    for lang in lang_candidates(prefer_lang, language, set(manual), set(auto)):
        vtt_url = _vtt_url(manual, lang) or _vtt_url(auto, lang)
        if not vtt_url:
            continue
        text = _http_get(vtt_url)
        if "-->" in text:
            return title, lang, text, language, sorted(manual)
    return title, None, "", language, sorted(manual)
