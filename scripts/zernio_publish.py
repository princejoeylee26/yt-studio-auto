#!/usr/bin/env python3
"""Publish an episode's 16:9 video + thumbnail to YouTube & Facebook via Zernio API."""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_video import load_dotenv  # noqa: E402

BASE_URL = "https://zernio.com/api/v1"


def api_json(api_key: str, method: str, path: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
        "User-Agent": "yt-studio/1.0",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{BASE_URL}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_text = exc.read().decode("utf-8", errors="replace")[:600]
        raise RuntimeError(f"Zernio {method} {path} HTTP {exc.code}: {err_text}") from None


def extract_block(markdown: str, heading_prefix: str) -> str:
    """Return text inside the first fenced ```text block following a ### heading prefix."""
    pat = re.compile(
        rf"^###\s+{re.escape(heading_prefix)}[^\n]*\n+```[^\n]*\n(.*?)\n```",
        re.MULTILINE | re.DOTALL,
    )
    match = pat.search(markdown)
    if not match:
        raise ValueError(f"Missing fenced block under '### {heading_prefix}' in publish.md")
    return match.group(1).strip()


def parse_publish_md(md_text: str) -> dict:
    tags_raw = extract_block(md_text, "YouTube Tags")
    return {
        "yt_title": extract_block(md_text, "Title"),
        "yt_description": extract_block(md_text, "Description"),
        "yt_tags": [t.strip() for t in tags_raw.split(",") if t.strip()],
        "yt_comment": extract_block(md_text, "YouTube Pinned Comment"),
        "fb_caption": extract_block(md_text, "Facebook Post Caption"),
        "fb_comment": extract_block(md_text, "Facebook First Comment"),
    }


def resolve_account_ids(api_key: str) -> tuple[str, str]:
    yt_id = os.environ.get("ZERNIO_YOUTUBE_ACCOUNT_ID", "").strip()
    fb_id = os.environ.get("ZERNIO_FACEBOOK_ACCOUNT_ID", "").strip()
    if yt_id and fb_id:
        return yt_id, fb_id
    resp = api_json(api_key, "GET", "/accounts")
    accounts = resp.get("accounts") if isinstance(resp, dict) else resp
    for acc in accounts or []:
        if not acc.get("isActive", True):
            continue
        plat = (acc.get("platform") or "").lower()
        aid = str(acc.get("_id") or acc.get("id") or "")
        if plat == "youtube" and not yt_id:
            yt_id = aid
        elif plat == "facebook" and not fb_id:
            fb_id = aid
    if not yt_id or not fb_id:
        raise RuntimeError(f"Missing active Zernio accounts (youtube={bool(yt_id)}, facebook={bool(fb_id)})")
    return yt_id, fb_id


def presign_and_upload(api_key: str, file_path: Path, content_type: str | None = None) -> str:
    ctype = content_type or mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    size = file_path.stat().st_size
    presign = api_json(
        api_key,
        "POST",
        "/media/presign",
        {"filename": file_path.name, "contentType": ctype, "size": size},
    )
    upload_url = presign.get("uploadUrl")
    public_url = presign.get("publicUrl")
    if not upload_url or not public_url:
        raise RuntimeError(f"Unexpected presign response: {list(presign.keys())}")

    # Stream file via curl to keep memory flat on 200+ MB videos
    proc = subprocess.run(
        [
            "curl", "-fsS", "--retry", "2",
            "-X", "PUT",
            "-H", f"Content-Type: {ctype}",
            "--upload-file", str(file_path),
            upload_url,
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Presigned PUT failed for {file_path.name}: {proc.stderr[-400:]}")
    return str(public_url)


def build_post_payload(
    meta: dict,
    yt_account_id: str,
    fb_account_id: str,
    video_url: str,
    thumb_url: str,
    visibility: str = "public",
    scheduled_for: str | None = None,
) -> dict:
    payload: dict = {
        "content": meta["yt_description"],
        "tags": meta["yt_tags"],
        "mediaItems": [
            {
                "type": "video",
                "url": video_url,
                "thumbnail": thumb_url,
            }
        ],
        "platforms": [
            {
                "platform": "youtube",
                "accountId": yt_account_id,
                "platformSpecificData": {
                    "title": meta["yt_title"],
                    "visibility": visibility,
                    "madeForKids": False,
                    "containsSyntheticMedia": True,
                    "firstComment": meta["yt_comment"],
                },
            },
            {
                "platform": "facebook",
                "accountId": fb_account_id,
                "customContent": meta["fb_caption"],
                "platformSpecificData": {
                    "firstComment": meta["fb_comment"],
                },
            },
        ],
    }
    if scheduled_for:
        payload["scheduledFor"] = scheduled_for
    else:
        payload["publishNow"] = True
    return payload


def run_self_test() -> None:
    sample_md = """
### Title (test)
```text
My Calm Title
```
### Description
```text
Line 1
00:00 Intro
```
### YouTube Tags
```text
tag one, tag two
```
### YouTube Pinned Comment
```text
YT comment
```
### Facebook Post Caption
```text
FB caption here
```
### Facebook First Comment
```text
FB comment
```
"""
    meta = parse_publish_md(sample_md)
    assert meta["yt_title"] == "My Calm Title"
    assert meta["yt_tags"] == ["tag one", "tag two"]
    assert meta["fb_caption"] == "FB caption here"
    payload = build_post_payload(meta, "yt1", "fb1", "https://v.mp4", "https://t.png")
    assert payload["publishNow"] is True
    assert payload["platforms"][0]["platformSpecificData"]["containsSyntheticMedia"] is True
    assert payload["platforms"][1]["customContent"] == "FB caption here"
    assert payload["mediaItems"][0]["thumbnail"] == "https://t.png"
    print("self-test passed (5/5)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish episode to YouTube & Facebook via Zernio")
    parser.add_argument("episode_dir", nargs="?", help="Episode directory (e.g., episodes/ep-001)")
    parser.add_argument("--visibility", default="public", choices=("public", "unlisted", "private"))
    parser.add_argument("--schedule", default="", help="Optional ISO-8601 timestamp instead of publishNow")
    parser.add_argument("--status", default="", help="Fetch status for an existing Zernio post ID")
    parser.add_argument("--dry-run", action="store_true", help="Parse and print payload without uploading")
    parser.add_argument("--self-test", action="store_true", help="Run unit self-tests and exit")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if args.status:
        load_dotenv(ROOT / ".env")
        api_key = os.environ.get("ZERNIO_API_KEY", "").strip()
        if not api_key:
            sys.stderr.write("Missing ZERNIO_API_KEY in .env\n")
            return 1
        resp = api_json(api_key, "GET", f"/posts/{args.status.strip()}")
        post = resp.get("post") or resp
        print(f"Post ID: {post.get('_id') or post.get('id')} | Status: {post.get('status')}")
        for plat in post.get("platforms") or []:
            print(f"  - {plat.get('platform')}: status={plat.get('status')} url={plat.get('platformPostUrl') or plat.get('errorMessage') or plat.get('error') or 'processing'}")
        if args.episode_dir:
            out = Path(args.episode_dir).resolve() / "published.json"
            out.write_text(json.dumps(resp, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return 0
    if not args.episode_dir:
        parser.error("episode_dir is required unless --self-test is set")

    ep_dir = Path(args.episode_dir).resolve()
    ep_id = ep_dir.name
    video_path = ep_dir / "renders" / f"{ep_id}_final.mp4"
    thumb_path = ep_dir / "thumbnail.png"
    pub_md = ep_dir / "publish.md"

    for req_file in (video_path, thumb_path, pub_md):
        if not req_file.is_file():
            sys.stderr.write(f"Missing required file: {req_file}\n")
            return 1

    meta = parse_publish_md(pub_md.read_text(encoding="utf-8"))
    if args.dry_run:
        payload = build_post_payload(
            meta, "<yt-id>", "<fb-id>", f"file://{video_path}", f"file://{thumb_path}",
            visibility=args.visibility, scheduled_for=args.schedule or None,
        )
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    load_dotenv(ROOT / ".env")
    api_key = os.environ.get("ZERNIO_API_KEY", "").strip()
    if not api_key:
        sys.stderr.write("Missing ZERNIO_API_KEY in .env\n")
        return 1

    yt_id, fb_id = resolve_account_ids(api_key)
    print(f"Uploading thumbnail ({thumb_path.stat().st_size // 1024} KB)...")
    thumb_url = presign_and_upload(api_key, thumb_path, "image/png")
    print(f"  thumbnail -> {thumb_url}")

    print(f"Uploading video ({video_path.stat().st_size // (1024 * 1024)} MB)...")
    video_url = presign_and_upload(api_key, video_path, "video/mp4")
    print(f"  video -> {video_url}")

    payload = build_post_payload(
        meta, yt_id, fb_id, video_url, thumb_url,
        visibility=args.visibility, scheduled_for=args.schedule or None,
    )
    print("Publishing to YouTube & Facebook via Zernio...")
    resp = api_json(api_key, "POST", "/posts", payload)
    receipt_path = ep_dir / "published.json"
    receipt_path.write_text(json.dumps(resp, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    post = resp.get("post") or resp
    print(f"Post ID: {post.get('_id') or post.get('id')} | Status: {post.get('status')}")
    for plat in post.get("platforms") or []:
        print(f"  - {plat.get('platform')}: status={plat.get('status')} url={plat.get('platformPostUrl') or plat.get('error') or 'processing'}")
    print(f"Receipt saved: {receipt_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
