#!/usr/bin/env python3
"""Fallback scene generator via Runware API (FLUX.1 Dev/Schnell, zero extra deps).

Always check Antigravity's built-in `image-generator` ($0) first; use this script
only for remaining missing scenes when built-in quota is exhausted.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_video import load_dotenv  # noqa: E402

API_URL = "https://api.runware.ai/v1"
MODEL_ALIASES = {
    "dev": "runware:101@1",      # FLUX.1 [dev]
    "schnell": "runware:100@1",  # FLUX.1 [schnell]
}
DEFAULT_MODEL = "schnell"
WIDTH = 1344   # Multiple of 64; matches 1376x768 built-in scenes & scales cleanly to 1920x1080
HEIGHT = 768
STYLE_PREFIX = (
    "Moody atmospheric 19th-century ink-and-sepia wash painting with rich chiaroscuro "
    "lighting, intricate dark charcoal pen hatching, layered smoky shadows, weathered "
    "beige highlights, and a warm amber-gold lamplight focal glow. "
)
STYLE_SUFFIX = (
    ". Richly textured full-bleed widescreen scene, deep atmospheric depth, cinematic "
    "stillness, completely clean with zero text, zero letters, and zero borders."
)


def resolve_model(name: str) -> str:
    return MODEL_ALIASES.get(name.strip().lower(), name.strip())


def build_prompt(visual_prompt: str) -> str:
    clean = visual_prompt.strip().rstrip(".")
    return f"{STYLE_PREFIX}{clean}{STYLE_SUFFIX}"


def build_task(prompt: str, model_id: str, seed: int | None = None) -> dict:
    is_schnell = model_id == MODEL_ALIASES["schnell"] or "schnell" in model_id.lower()
    task: dict = {
        "taskType": "imageInference",
        "taskUUID": str(uuid.uuid4()),
        "model": model_id,
        "positivePrompt": prompt,
        "width": WIDTH,
        "height": HEIGHT,
        "steps": 4 if is_schnell else 28,
        "numberResults": 1,
        "outputType": "URL",
        "outputFormat": "PNG",
        "includeCost": True,
    }
    if not is_schnell:
        task["CFGScale"] = 3.5
    if seed is not None:
        task["seed"] = seed
    return task


def select_scenes(
    scenes: list[dict], episode_dir: Path, only: set[str] | None, force: bool
) -> list[dict]:
    selected = []
    for scene in scenes:
        sid = str(scene["id"])
        if only and sid not in only:
            continue
        out_path = episode_dir / scene["image"]
        if out_path.is_file() and not force:
            continue
        selected.append(scene)
    return selected


def call_runware(api_key: str, task: dict) -> tuple[str, float | None]:
    req = urllib.request.Request(
        API_URL,
        data=json.dumps([task]).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"Runware HTTP {exc.code}: {err_body}") from None

    if body.get("errors"):
        raise RuntimeError(f"Runware API error: {json.dumps(body['errors'])[:400]}")
    items = body.get("data") or []
    if not items or not items[0].get("imageURL"):
        raise RuntimeError("Runware response missing data[0].imageURL")
    cost = items[0].get("cost")
    return str(items[0]["imageURL"]), (float(cost) if cost is not None else None)


def download_as_png(image_url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(image_url, headers={"User-Agent": "yt-studio/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
        ctype = (resp.headers.get("Content-Type") or "").lower()
    if ctype.startswith("image/png") or data.startswith(b"\x89PNG"):
        dest.write_bytes(data)
        return
    with tempfile.NamedTemporaryFile(suffix=".img", delete=False) as tmp:
        tmp.write(data)
        tmp_path = Path(tmp.name)
    try:
        proc = subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp_path), str(dest)],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg png convert failed: {proc.stderr[-300:]}")
    finally:
        tmp_path.unlink(missing_ok=True)


def run_self_test() -> None:
    prompt = build_prompt("Quiet wooden desk with antique clock.")
    assert STYLE_PREFIX in prompt and "zero text" in prompt and ".." not in prompt
    assert WIDTH % 64 == 0 and HEIGHT % 64 == 0
    t_dev = build_task(prompt, resolve_model("dev"))
    assert t_dev["model"] == "runware:101@1" and t_dev["steps"] == 28 and t_dev["CFGScale"] == 3.5
    t_sch = build_task(prompt, resolve_model("schnell"))
    assert t_sch["model"] == "runware:100@1" and t_sch["steps"] == 4 and "CFGScale" not in t_sch
    with tempfile.TemporaryDirectory() as td:
        ep = Path(td)
        (ep / "scenes").mkdir()
        (ep / "scenes" / "scene_01.png").write_bytes(b"x")
        scenes = [
            {"id": "01", "image": "scenes/scene_01.png", "visual_prompt": "a"},
            {"id": "02", "image": "scenes/scene_02.png", "visual_prompt": "b"},
        ]
        assert [s["id"] for s in select_scenes(scenes, ep, None, False)] == ["02"]
        assert [s["id"] for s in select_scenes(scenes, ep, {"01"}, True)] == ["01"]
    print("self-test passed (5/5)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate missing scene PNGs via Runware API")
    parser.add_argument("episode_dir", nargs="?", help="Episode directory containing episode.json")
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help="Model alias (dev, schnell) or Runware AIR ID (default: dev -> runware:101@1)",
    )
    parser.add_argument("--only", default="", help="Comma-separated scene IDs to generate")
    parser.add_argument("--force", action="store_true", help="Overwrite existing scene PNGs")
    parser.add_argument("--self-test", action="store_true", help="Run unit self-tests and exit")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.episode_dir:
        parser.error("episode_dir is required unless --self-test is set")

    load_dotenv(ROOT / ".env")
    api_key = os.environ.get("RUNWARE_API_KEY", "").strip()
    if not api_key:
        sys.stderr.write("Missing RUNWARE_API_KEY in .env\n")
        return 1

    ep_dir = Path(args.episode_dir).resolve()
    spec = json.loads((ep_dir / "episode.json").read_text(encoding="utf-8"))
    only = {x.strip() for x in args.only.split(",") if x.strip()} or None
    targets = select_scenes(spec["scenes"], ep_dir, only, args.force)
    if not targets:
        print("All target scenes already exist.")
        return 0

    model_id = resolve_model(args.model)
    total_cost = 0.0
    print(f"Generating {len(targets)} scene(s) via Runware ({model_id}, {WIDTH}x{HEIGHT})...")
    for scene in targets:
        sid = scene["id"]
        out_path = ep_dir / scene["image"]
        task = build_task(build_prompt(scene["visual_prompt"]), model_id)
        img_url, cost = call_runware(api_key, task)
        download_as_png(img_url, out_path)
        cost_str = f", ${cost:.5f}" if cost is not None else ""
        if cost is not None:
            total_cost += cost
        print(f"  [runware] scene {sid} -> {out_path.name} ({out_path.stat().st_size // 1024} KB{cost_str})")
    print(f"Done. Total Runware cost: ${total_cost:.5f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
