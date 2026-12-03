#!/usr/bin/env python3
"""Phase 1 local video builder: ElevenLabs Flash v2.5 + FFmpeg Ken Burns/xfade + ASS captions."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import os
import struct
import subprocess
import sys
import urllib.error
import urllib.request
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_VOICE_ID = "MFZUKuGQUsGJPQjTS4wC"  # Warm, Grounded Storyteller (calm American narrative)
DEFAULT_MODEL_ID = "eleven_flash_v2_5"     # 0.5 credit/char
FPS = 24
WIDTH = 1920
HEIGHT = 1080
XFADE_SEC = 0.4
MOTIONS = ("zoom_in", "pan_right", "zoom_out", "pan_left")
DANGLING_WORDS = {
    "a", "an", "the", "to", "of", "in", "on", "for", "with", "by", "at", "from",
    "your", "my", "our", "his", "her", "its", "their", "you", "we", "they",
    "that", "this", "which", "who", "because", "and", "or", "but", "as", "if",
    "is", "are", "was", "were", "be", "into", "about",
}


def load_dotenv(path: Path) -> None:
    """Silently load .env into os.environ without printing any values."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, val)


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write(f"Command failed ({proc.returncode}): {' '.join(cmd[:6])}...\n")
        sys.stderr.write(proc.stderr[-1500:] + "\n")
        raise RuntimeError(f"Command failed: {cmd[0]}")
    return proc


def ffprobe_duration(path: Path) -> float:
    proc = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ])
    return float(proc.stdout.strip())


def synthesize_scene(
    api_key: str,
    voice_id: str,
    model_id: str,
    text: str,
    prev_text: str | None,
    next_text: str | None,
    audio_path: Path,
    align_path: Path,
) -> dict:
    """Call ElevenLabs Flash v2.5 /with-timestamps and cache audio + alignment by text hash."""
    text_hash = hashlib.sha256(f"{voice_id}|{model_id}|{text}".encode()).hexdigest()[:16]
    if audio_path.is_file() and align_path.is_file():
        cached = json.loads(align_path.read_text(encoding="utf-8"))
        if cached.get("hash") == text_hash:
            return cached

    url = (
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        "/with-timestamps?output_format=mp3_44100_128"
    )
    payload: dict = {
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": 0.62,
            "similarity_boost": 0.75,
            "style": 0.12,
            "speed": 0.94,
        },
    }
    if prev_text:
        payload["previous_text"] = prev_text
    if next_text:
        payload["next_text"] = next_text

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"xi-api-key": api_key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"ElevenLabs API error {exc.code}: {body}") from exc

    audio_path.parent.mkdir(parents=True, exist_ok=True)
    audio_path.write_bytes(base64.b64decode(data["audio_base64"]))
    alignment = data.get("normalized_alignment") or data.get("alignment") or {}
    meta = {"hash": text_hash, "text": text, "alignment": alignment}
    align_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def alignment_to_words(alignment: dict) -> list[dict]:
    """Group ElevenLabs character-level timestamps into word spans."""
    chars = alignment.get("characters") or []
    starts = alignment.get("character_start_times_seconds") or []
    ends = alignment.get("character_end_times_seconds") or []
    words: list[dict] = []
    buf: list[str] = []
    w_start: float | None = None
    w_end: float = 0.0

    for ch, st, en in zip(chars, starts, ends):
        if ch.isspace():
            if buf and w_start is not None:
                words.append({"word": "".join(buf), "start": w_start, "end": w_end})
                buf = []
                w_start = None
        else:
            if w_start is None:
                w_start = float(st)
            buf.append(ch)
            w_end = float(en)

    if buf and w_start is not None:
        words.append({"word": "".join(buf), "start": w_start, "end": w_end})
    return words


def _clean_token(word: str) -> str:
    return word.strip(".,?!;:—-\"'()").lower()


def chunk_words(words: list[dict], max_words: int = 4, max_chars: int = 28) -> list[dict]:
    """Pack words into 2-4 word captions, breaking on pauses/punctuation and avoiding dangling endings."""
    cues: list[dict] = []
    cur: list[dict] = []

    def emit(items: list[dict]) -> None:
        if not items:
            return
        cues.append({
            "text": " ".join(w["word"] for w in items),
            "start": items[0]["start"],
            "end": items[-1]["end"],
        })

    def flush(allow_carry: bool = False) -> None:
        nonlocal cur
        if not cur:
            return
        if allow_carry and len(cur) >= 3 and _clean_token(cur[-1]["word"]) in DANGLING_WORDS:
            carried = cur.pop()
            emit(cur)
            cur = [carried]
            return
        emit(cur)
        cur = []

    for w in words:
        if cur:
            gap = w["start"] - cur[-1]["end"]
            projected = len(" ".join(x["word"] for x in cur)) + 1 + len(w["word"])
            if gap >= 0.35:
                flush(allow_carry=False)
            elif len(cur) >= max_words or projected > max_chars:
                flush(allow_carry=True)
        cur.append(w)
        if w["word"][-1:] in ".?!;:":
            flush(allow_carry=False)
    flush(allow_carry=False)
    return cues


def fmt_ass_time(sec: float) -> str:
    cs = max(0, int(round(sec * 100)))
    h, rem = divmod(cs, 360000)
    m, rem = divmod(rem, 6000)
    s, cs = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def write_ass(cues: list[dict], out_path: Path) -> None:
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {WIDTH}\n"
        f"PlayResY: {HEIGHT}\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Default,Georgia,66,&H00FFFFFF,&H00FFFFFF,&H00120E0A,&H80000000,"
        "-1,0,0,0,100,100,0.5,0,1,3.5,2,2,120,120,72,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    lines = [header]
    for c in cues:
        start = fmt_ass_time(c["start"])
        end = fmt_ass_time(max(c["end"], c["start"] + 0.35))
        text = c["text"].replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")
        lines.append(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{text}\n")
    out_path.write_text("".join(lines), encoding="utf-8")


def generate_ambient_bed(duration_sec: float, out_wav: Path, sr: int = 44100) -> None:
    """Synthesize a calm, copyright-free evolving 4-chord warm pad + soft midnight rain texture."""
    # shortcut: pure-stdlib synthesis (Dm9 -> Bbmaj7 -> Fmaj7 -> C6); pass --music for studio piano track.
    chords = [
        (73.42, 110.00, 146.83, 174.61, 220.00, 329.63),  # Dm9
        (58.27, 116.54, 146.83, 174.61, 220.00, 293.66),  # Bbmaj7
        (87.31, 130.81, 174.61, 220.00, 261.63, 329.63),  # Fmaj7
        (65.41, 130.81, 164.81, 196.00, 220.00, 261.63),  # C6
    ]
    amps = (0.28, 0.20, 0.18, 0.14, 0.10, 0.06)
    chord_sec = 9.0
    cycle_sec = chord_sec * len(chords)
    loop_sec = min(duration_sec, cycle_sec)
    n_loop = int(math.ceil(loop_sec * sr))
    rng_state = 123456789
    rain_lp = 0.0
    loop_samples = [0.0] * n_loop
    for i in range(n_loop):
        t = i / sr
        pos = t / chord_sec
        c_idx = int(pos) % len(chords)
        n_idx = (c_idx + 1) % len(chords)
        frac = pos - math.floor(pos)
        # Smooth crossfade during the last 2.2s of each 9s chord
        blend = max(0.0, (frac - 0.75) / 0.25)
        blend = blend * blend * (3.0 - 2.0 * blend)
        swell = 0.80 + 0.20 * math.sin(2.0 * math.pi * (t / chord_sec))
        val = 0.0
        for k, a in enumerate(amps):
            f1 = chords[c_idx][k]
            f2 = chords[n_idx][k]
            s1 = math.sin(2.0 * math.pi * f1 * t)
            s2 = math.sin(2.0 * math.pi * f2 * t)
            val += a * ((1.0 - blend) * s1 + blend * s2)
        # Subtle low-passed midnight rain noise
        rng_state = (1664525 * rng_state + 1013904223) & 0xFFFFFFFF
        white = (rng_state / 2147483648.0) - 1.0
        rain_lp = 0.96 * rain_lp + 0.04 * white
        loop_samples[i] = val * swell * 0.34 + rain_lp * 0.06

    n_total = int(math.ceil(duration_sec * sr))
    fade_in = int(min(2.5, duration_sec * 0.15) * sr)
    fade_out = int(min(3.5, duration_sec * 0.2) * sr)
    buf = bytearray(n_total * 2)
    for i in range(n_total):
        env = 1.0
        if i < fade_in:
            env = i / max(1, fade_in)
        elif i > n_total - fade_out:
            env = (n_total - i) / max(1, fade_out)
        s = max(-1.0, min(1.0, loop_samples[i % n_loop] * env))
        struct.pack_into("<h", buf, i * 2, int(s * 32767))
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(buf)


def _motion_expr(motion: str, frames: int) -> tuple[str, str, str]:
    span = 0.07
    if motion == "zoom_out":
        return f"1+{span:.4f}-{span:.4f}*on/{frames}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    if motion == "pan_right":
        return "1.08", f"(iw-iw/zoom)*on/{frames}", "ih/2-(ih/zoom/2)"
    if motion == "pan_left":
        return "1.08", f"(iw-iw/zoom)*(1-on/{frames})", "ih/2-(ih/zoom/2)"
    return f"1+{span:.4f}*on/{frames}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"


def render_scene_video(
    image_path: Path,
    video_dur: float,
    motion: str,
    is_first: bool,
    is_last: bool,
    out_mp4: Path,
) -> None:
    """Render one 1080p Ken Burns video-only segment; non-final clips include XFADE_SEC overlap tail."""
    frames = max(1, int(round(video_dur * FPS)))
    z_expr, x_expr, y_expr = _motion_expr(motion, frames)
    vf_parts = [
        f"scale={WIDTH*2}:{HEIGHT*2}:force_original_aspect_ratio=increase",
        f"crop={WIDTH*2}:{HEIGHT*2}",
        f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s={WIDTH}x{HEIGHT}:fps={FPS}",
        "vignette=PI/4.8",
        "drawbox=x=0:y=0:w=iw:h=16:color=0x0d0a08:t=fill",
        "drawbox=x=0:y=ih-16:w=iw:h=16:color=0x0d0a08:t=fill",
        "drawbox=x=0:y=0:w=16:h=ih:color=0x0d0a08:t=fill",
        "drawbox=x=iw-16:y=0:w=16:h=ih:color=0x0d0a08:t=fill",
    ]
    if is_first:
        vf_parts.append("fade=t=in:st=0:d=0.45")
    if is_last:
        vf_parts.append(f"fade=t=out:st={max(0.0, video_dur - 0.65):.3f}:d=0.65")
    vf_parts.append("format=yuv420p")

    run([
        "ffmpeg", "-y", "-i", str(image_path),
        "-vf", ",".join(vf_parts),
        "-t", f"{video_dur:.3f}",
        "-an",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ])


def render_scene_audio(audio_path: Path, seg_dur: float, lead_pad: float, out_m4a: Path) -> None:
    """Pad speech to exact segment duration with 30ms fades at both boundaries (video-use Hard Rule 3)."""
    delay_ms = int(round(lead_pad * 1000))
    fade_out_st = max(0.0, seg_dur - 0.03)
    af = (
        f"adelay={delay_ms}|{delay_ms},"
        "apad,"
        f"atrim=0:{seg_dur:.3f},"
        "afade=t=in:st=0:d=0.03,"
        f"afade=t=out:st={fade_out_st:.3f}:d=0.03"
    )
    run([
        "ffmpeg", "-y", "-i", str(audio_path),
        "-af", af,
        "-t", f"{seg_dur:.3f}",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        str(out_m4a),
    ])


def compute_xfade_offsets(audio_durs: list[float]) -> list[float]:
    """Return exact xfade start offsets so cross-dissolved video matches cumulative audio timeline."""
    offsets: list[float] = []
    acc = 0.0
    for d in audio_durs[:-1]:
        acc += d
        offsets.append(round(acc, 4))
    return offsets


def xfade_batch(clips: list[tuple[Path, float]], xfade_sec: float, out_mp4: Path) -> float:
    """Join <=6 video clips with smooth cross-dissolves while keeping RAM bounded for VPS builds."""
    if len(clips) == 1:
        run(["ffmpeg", "-y", "-i", str(clips[0][0]), "-c", "copy", str(out_mp4)])
        return clips[0][1]

    cmd = ["ffmpeg", "-y"]
    for path, _ in clips:
        cmd.extend(["-i", str(path)])

    offsets = compute_xfade_offsets([d for _, d in clips])
    filters: list[str] = []
    prev = "[0:v]"
    for idx, off in enumerate(offsets, start=1):
        out_label = f"[v{idx}]" if idx < len(clips) - 1 else "[vout]"
        filters.append(f"{prev}[{idx}:v]xfade=transition=fade:duration={xfade_sec:.3f}:offset={off:.4f}{out_label}")
        prev = out_label

    cmd.extend([
        "-filter_complex", ";".join(filters),
        "-map", "[vout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ])
    run(cmd)
    return round(sum(d for _, d in clips), 4)


def xfade_tree(clips: list[tuple[Path, float]], xfade_sec: float, work_dir: Path, out_mp4: Path) -> None:
    """Recursively xfade in batches of 6 so 30+ scene episodes stay under ~500MB RAM."""
    cur = clips
    level = 0
    while len(cur) > 6:
        next_level: list[tuple[Path, float]] = []
        for b_idx in range(0, len(cur), 6):
            chunk = cur[b_idx : b_idx + 6]
            b_out = work_dir / f"xfade_l{level}_b{b_idx // 6}.mp4"
            span = xfade_batch(chunk, xfade_sec, b_out)
            next_level.append((b_out, span))
        cur = next_level
        level += 1
    xfade_batch(cur, xfade_sec, out_mp4)


def fmt_chapter_time(sec: float) -> str:
    total = max(0, int(sec))
    m, s = divmod(total, 60)
    return f"{m:02d}:{s:02d}"


def build_episode(episode_dir: Path, music_override: Path | None = None, tts_only: bool = False) -> Path:
    load_dotenv(ROOT / ".env")
    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY is missing from .env or environment.")

    manifest = json.loads((episode_dir / "episode.json").read_text(encoding="utf-8"))
    voice_id = os.environ.get("ELEVENLABS_VOICE_ID", "").strip() or manifest.get("voice_id") or DEFAULT_VOICE_ID
    model_id = manifest.get("model_id") or DEFAULT_MODEL_ID
    lead_in = float(manifest.get("lead_in_sec", 0.5))
    gap_sec = float(manifest.get("gap_sec", 0.55))
    tail_sec = float(manifest.get("tail_sec", 1.4))
    music_vol_db = float(manifest.get("music_volume_db", -26.0))
    scenes = manifest["scenes"]

    audio_dir = episode_dir / "audio"
    renders_dir = episode_dir / "renders"
    audio_dir.mkdir(parents=True, exist_ok=True)
    renders_dir.mkdir(parents=True, exist_ok=True)

    video_clips: list[tuple[Path, float]] = []
    audio_segs: list[Path] = []
    all_cues: list[dict] = []
    chapters: list[str] = []
    seen_chapters: set[str] = set()
    timeline_offset = 0.0
    total_chars = 0

    for idx, sc in enumerate(scenes):
        sid = sc["id"]
        img = episode_dir / sc["image"]
        if not tts_only and not img.is_file():
            raise FileNotFoundError(f"Missing scene image: {img}")

        prev_txt = scenes[idx - 1]["text"] if idx > 0 else None
        next_txt = scenes[idx + 1]["text"] if idx + 1 < len(scenes) else None
        mp3 = audio_dir / f"scene_{sid}.mp3"
        align_file = audio_dir / f"scene_{sid}.align.json"

        meta = synthesize_scene(api_key, voice_id, model_id, sc["text"], prev_txt, next_txt, mp3, align_file)
        total_chars += len(sc["text"])
        speech_dur = ffprobe_duration(mp3)
        pad_before = lead_in if idx == 0 else gap_sec * 0.4
        pad_after = tail_sec if idx == len(scenes) - 1 else gap_sec * 0.6
        audio_dur = round(pad_before + speech_dur + pad_after, 3)

        ch_name = sc.get("chapter")
        if ch_name and ch_name not in seen_chapters:
            seen_chapters.add(ch_name)
            chapters.append(f"{fmt_chapter_time(0.0 if idx == 0 else timeline_offset)} {ch_name}")

        seg_m4a = renders_dir / f"aud_{sid}.m4a"
        render_scene_audio(mp3, audio_dur, pad_before, seg_m4a)
        actual_audio_dur = ffprobe_duration(seg_m4a)
        audio_segs.append(seg_m4a)

        words = alignment_to_words(meta.get("alignment") or {})
        cues = chunk_words(words)
        for c in cues:
            all_cues.append({
                "text": c["text"],
                "start": timeline_offset + pad_before + c["start"],
                "end": timeline_offset + pad_before + c["end"],
            })

        if not tts_only:
            is_first = idx == 0
            is_last = idx == len(scenes) - 1
            vid_dur = round(actual_audio_dur + (0.0 if is_last else XFADE_SEC), 3)
            motion = sc.get("motion") or MOTIONS[idx % len(MOTIONS)]
            seg_mp4 = renders_dir / f"vid_{sid}.mp4"
            render_scene_video(img, vid_dur, motion, is_first, is_last, seg_mp4)
            video_clips.append((seg_mp4, actual_audio_dur))
            print(f"Scene {sid}: speech={speech_dur:.2f}s seg={actual_audio_dur:.2f}s motion={motion} cues={len(cues)}")
        else:
            print(f"Scene {sid} (TTS): speech={speech_dur:.2f}s seg={actual_audio_dur:.2f}s cues={len(cues)}")

        timeline_offset += actual_audio_dur

    if chapters:
        chapters_path = renders_dir / "chapters.txt"
        chapters_path.write_text("\n".join(chapters) + "\n", encoding="utf-8")
        print("Chapters:\n" + "\n".join(chapters))

    ass_path = renders_dir / "master.ass"
    write_ass(all_cues, ass_path)

    if tts_only:
        print(
            f"TTS cached: total={timeline_offset:.2f}s ({fmt_chapter_time(timeline_offset)}), "
            f"chars={total_chars}, est_flash_credits={math.ceil(total_chars * 0.5)}"
        )
        return ass_path

    # Lossless audio concat (video-use Hard Rule 2) + smooth batched video xfade
    aud_concat = renders_dir / "audio_concat.txt"
    aud_concat.write_text("".join(f"file '{p.resolve()}'\n" for p in audio_segs), encoding="utf-8")
    joined_aud = renders_dir / "joined_audio.m4a"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(aud_concat), "-c", "copy", str(joined_aud)])

    joined_vid = renders_dir / "joined_video.mp4"
    xfade_tree(video_clips, XFADE_SEC, renders_dir, joined_vid)
    total_dur = ffprobe_duration(joined_aud)

    # Music bed: prefer external royalty-free track if provided, else fallback ambient drone
    music_path = music_override
    if music_path is None and manifest.get("music"):
        candidate = Path(manifest["music"])
        music_path = candidate if candidate.is_absolute() else (episode_dir / candidate)
    if music_path and music_path.is_file():
        bed_input = ["-stream_loop", "-1", "-i", str(music_path)]
        bed_filter = (
            f"[2:a]atrim=0:{total_dur:.3f},afade=t=in:st=0:d=1.8,"
            f"afade=t=out:st={max(0.0, total_dur - 2.5):.3f}:d=2.5,volume={music_vol_db}dB[bed]"
        )
    else:
        bed_wav = renders_dir / "ambient_bed.wav"
        generate_ambient_bed(total_dur + 0.5, bed_wav)
        bed_input = ["-i", str(bed_wav)]
        bed_filter = f"[2:a]atrim=0:{total_dur:.3f},lowpass=f=320,volume={music_vol_db}dB[bed]"

    # Burn subtitles LAST (video-use Hard Rule 1) + normalize narration to -16 LUFS
    final_mp4 = renders_dir / f"{manifest['id']}_final.mp4"
    escaped_ass = str(ass_path.resolve()).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    filter_complex = (
        f"[0:v]ass='{escaped_ass}'[vout];"
        "[1:a]loudnorm=I=-16:TP=-1.5:LRA=11[voice];"
        f"{bed_filter};"
        "[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[aout]"
    )
    run([
        "ffmpeg", "-y",
        "-i", str(joined_vid),
        "-i", str(joined_aud),
        *bed_input,
        "-filter_complex", filter_complex,
        "-map", "[vout]", "-map", "[aout]",
        "-t", f"{total_dur:.3f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        "-movflags", "+faststart",
        str(final_mp4),
    ])

    print(
        f"Rendered: {final_mp4} "
        f"(duration={ffprobe_duration(final_mp4):.2f}s, chars={total_chars}, est_flash_credits={math.ceil(total_chars * 0.5)})"
    )
    return final_mp4


def self_test() -> None:
    text = "You told yourself you would sleep soon."
    sample = {
        "characters": list(text),
        "character_start_times_seconds": [i * 0.05 for i in range(len(text))],
        "character_end_times_seconds": [(i + 1) * 0.05 for i in range(len(text))],
    }
    words = alignment_to_words(sample)
    cues = chunk_words(words)
    assert cues[0]["text"] == "You told yourself", f"Expected dangling 'you' carried to next cue: {cues}"
    assert cues[1]["text"] == "you would sleep soon.", cues
    assert fmt_ass_time(65.234) == "0:01:05.23"
    assert compute_xfade_offsets([10.0, 12.5, 9.0]) == [10.0, 22.5]
    print("self-test passed (4/4)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Phase 1 narrated video from episode.json")
    parser.add_argument("episode_dir", nargs="?", help="Path to episode directory containing episode.json")
    parser.add_argument("--music", type=Path, help="Optional royalty-free ambient music track (.mp3/.wav)")
    parser.add_argument("--tts-only", action="store_true", help="Synthesize & cache TTS + captions + chapters without rendering video")
    parser.add_argument("--self-test", action="store_true", help="Run alignment, caption, and xfade unit checks")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.episode_dir:
        parser.error("episode_dir is required unless --self-test is set")
    build_episode(Path(args.episode_dir).resolve(), music_override=args.music, tts_only=args.tts_only)


if __name__ == "__main__":
    main()
