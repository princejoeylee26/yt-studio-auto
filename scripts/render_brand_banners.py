#!/usr/bin/env python3
"""Render exact-spec YouTube banner (2560x1440) and Facebook cover (1640x624) from brand/banner_bg.png."""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRAND_DIR = ROOT / "brand"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
FONT_REG = "/System/Library/Fonts/Supplemental/Georgia.ttf"


def _esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def _run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed:\n{proc.stderr[-1200:]}")


def render_banners(title: str, subtitle: str, bg_path: Path) -> None:
    if not bg_path.is_file():
        raise FileNotFoundError(f"Missing banner background: {bg_path}")

    t_esc = _esc(title)
    s_esc = _esc(subtitle)
    font_b = _esc(FONT_BOLD)
    font_r = _esc(FONT_REG)

    # YouTube Banner: 2560x1440 (safe center zone: 1546x423 -> x=[507..2053], y=[508..931])
    # Center text slightly right of true midpoint (+110px) so it sits cleanly inside the dark starry sky away from the bookshelf.
    yt_out = BRAND_DIR / "youtube_banner.png"
    yt_vf = (
        "scale=2560:1440:flags=lanczos,"
        "drawbox=x=1250:y=724:w=280:h=3:color=0xD97A32@0.85:t=fill,"
        f"drawtext=fontfile='{font_b}':text='{t_esc}':fontsize=78:fontcolor=0xF4E8D1:"
        "shadowcolor=0x000000@0.9:shadowx=0:shadowy=4:x=(w-text_w)/2+110:y=624,"
        f"drawtext=fontfile='{font_r}':text='{s_esc}':fontsize=30:fontcolor=0xDFC9A6:"
        "shadowcolor=0x000000@0.9:shadowx=0:shadowy=3:x=(w-text_w)/2+110:y=752"
    )
    _run(["ffmpeg", "-y", "-i", str(bg_path), "-vf", yt_vf, "-frames:v", "1", str(yt_out)])

    # Facebook Page Cover: 1640x624 (2x retina 820x312; text centered in dark starry sky x~900 away from bookshelf + bottom-left avatar)
    fb_out = BRAND_DIR / "facebook_cover.png"
    fb_vf = (
        "scale=1640:922:flags=lanczos,"
        "crop=1640:624:0:230,"
        "drawbox=x=790:y=316:w=220:h=3:color=0xD97A32@0.85:t=fill,"
        f"drawtext=fontfile='{font_b}':text='{t_esc}':fontsize=54:fontcolor=0xF4E8D1:"
        "shadowcolor=0x000000@0.9:shadowx=0:shadowy=3:x=(w-text_w)/2+80:y=236,"
        f"drawtext=fontfile='{font_r}':text='{s_esc}':fontsize=21:fontcolor=0xDFC9A6:"
        "shadowcolor=0x000000@0.9:shadowx=0:shadowy=2:x=(w-text_w)/2+80:y=340"
    )
    _run(["ffmpeg", "-y", "-i", str(bg_path), "-vf", fb_vf, "-frames:v", "1", str(fb_out)])
    print(f"Rendered: {yt_out} (2560x1440) and {fb_out} (1640x624)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Render YouTube banner and Facebook cover from banner_bg.png")
    parser.add_argument("--title", default="THE MIDNIGHT LEDGER")
    parser.add_argument("--subtitle", default="Midnight Parables  ·  Behavioral Psychology  ·  2-Minute Resets")
    parser.add_argument("--bg", type=Path, default=BRAND_DIR / "banner_bg.png")
    args = parser.parse_args()
    render_banners(args.title, args.subtitle, args.bg)


if __name__ == "__main__":
    main()
