"""yt2md CLI — argparse front-end and orchestration."""

from __future__ import annotations

import argparse
import os
import re
import sys

from yt2md import __version__
from yt2md.render import render_json, render_markdown, write_text
from yt2md.vtt import parse_vtt, parse_vtt_text
from yt2md.youtube import CaptionError, fetch_transcript


def main() -> None:
    ap = argparse.ArgumentParser(prog="yt2md")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    ap.add_argument("src", help="YouTube URL or local .vtt file")
    ap.add_argument("--json", action="store_true", help="also write a .json sidecar")
    ap.add_argument("--granularity", choices=["para", "line"], default="para")
    ap.add_argument("--seconds", type=int, default=25, help="paragraph window seconds")
    ap.add_argument("-o", "--output", help="output basename (no extension)")
    ap.add_argument("--keep-vtt", action="store_true", help="also save the raw .vtt")
    ap.add_argument(
        "--lang",
        default="en",
        help="preferred caption language; falls back to the original language "
        "if absent (default: en)",
    )
    args = ap.parse_args()

    track_lang: str | None = ""
    orig_lang = ""
    vtt_text = ""
    if args.src.endswith(".vtt") and os.path.exists(args.src):
        segments = parse_vtt(args.src)
        title = args.output or os.path.basename(args.src).rsplit(".", 1)[0]
        url = ""
    else:
        try:
            title, track_lang, vtt_text, orig_lang, manual_langs = fetch_transcript(
                args.src, args.lang
            )
        except CaptionError as e:
            sys.exit(f"{e}. YouTube may be rate-limiting — try again shortly.")
        if not vtt_text:
            info = f"original language: {orig_lang or 'unknown'}"
            if manual_langs:
                info += f"; manual subs: {', '.join(manual_langs)}"
            sys.exit(f"No caption track could be downloaded ({info}). Try --lang <code>.")
        segments = parse_vtt_text(vtt_text)
        url = args.src

    if not segments:
        sys.exit("Caption track parsed to zero segments.")

    base = (
        args.output or re.sub(r"[^\w\- ]", "", title).strip().replace(" ", "_")[:80] or "transcript"
    )
    md = base + ".md"
    write_text(md, render_markdown(title, url, segments, args.granularity, args.seconds))
    if args.keep_vtt and vtt_text:
        write_text(base + ".vtt", vtt_text)
    words = sum(len(s.text.split()) for s in segments)
    msg = f"{len(segments)} segments, {words} words -> {md}"
    if args.json:
        js = base + ".json"
        write_text(js, render_json(title, url, segments))
        msg += f", {js}"
    if track_lang:
        bl, ol = track_lang.split("-")[0], (orig_lang or "").split("-")[0]
        if ol and bl != ol:
            msg += f"  [transcript in {track_lang}, auto-translated from original {orig_lang}]"
        elif not (track_lang == args.lang or track_lang.startswith(args.lang + "-")):
            msg += f'  [language: {track_lang} (requested "{args.lang}" unavailable)]'
    print(msg)


if __name__ == "__main__":
    main()
