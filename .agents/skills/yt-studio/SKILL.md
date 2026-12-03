---
name: yt-studio
description: >-
  End-to-end production and self-improving learning workflow for Channel #1
  (midnight calm parable + behavioral psychology + 2-minute challenge videos for
  YouTube Long-Form and Facebook Page cross-posting). Always load before drafting
  an episode, generating scenes, rendering video, or analyzing Zernio performance.
---

# YT Studio — Self-Improving Production Skill

Read `.agents/skills/yt-studio/learnings.md` **before** writing any new title, thumbnail, or script so recent audience data directly shapes the next episode.

## 1. Locked Channel #1 Identity (`The Midnight Ledger`)
- **Brand & Live Channels (Connected in Zernio Free = 2/2 slots = $0/mo):**
  - **Channel Email:** `themidnightledger26@gmail.com`
  - **YouTube (Primary):** `@TheMidnightLedger-26` (Zernio ID `6b1146aa51e035115962d94c`; `2026-12-17` gate: >=1 of 5 videos >4% CTR and >35% AVD, or 5+ unprompted 2-minute challenge comments).
  - **Facebook Page (Secondary):** `@TheMidnightLedger` (Zernio ID `6b11471351e035115962d97a`; cross-post for $3–$6 RPM upside with zero extra scripting).
- **Viewer:** Burned-out 25–40 tech/desk workers scrolling past midnight who want a calm, practical reset.
- **Format & Upload Rule:** **ONE single `16:9` (`1920x1080`, 24fps) `.mp4`** per 15–20 min episode (~2,300–2,800 words @ ~155 WPM), uploaded identically to BOTH YouTube Long-Form and Facebook Page via Zernio. Do NOT render separate `9:16` Shorts/Reels during the 5-video pilot.
- **Voice:** ElevenLabs `Warm, Grounded Storyteller` (`MFZUKuGQUsGJPQjTS4wC`, calm American narrative) on **`eleven_flash_v2_5`** (0.5 credit/char; NEVER Multilingual v2 unless explicitly requested).
- **Visual Style Anchor:** Warm vintage sepia ink-wash illustration on aged cream parchment, fine dark-brown ink linework, muted amber highlights, 16:9 full-bleed, zero text/letters/watermarks/borders. Always anchor Scenes 2..N to Scene 1.
- **Thumbnail Spec:** High-contrast sepia ink-wash focal subject + burnt-orange/cream 3–4 word serif headline readable at phone size.

## 2. High-Retention 5-Part Open-Loop Script Blueprint
Viewers leave when a question feels prematurely answered. Never summarize early.

1. **Hard Hook (0:00–0:15, ~40 words):** Drop straight into a visceral midnight scene or contrarian truth matching thumbnail + title. Zero "welcome back."
2. **Retention Bridge (0:15–0:45, ~75 words):** Validate the click and plant 1 master open loop (name the hidden trap; tease the 2-minute reset at the end without spoiling it).
3. **4–5 Micro-Loop Chapters (0:45–14:00, ~450 words each):** Cycle **Parable -> Modern Desk-Worker Mirror -> Real Behavioral Psychology** (Zeigarnik Effect, Attention Residue, Revenge Bedtime Procrastination, Default Mode Network, Cognitive Friction). Open Chapter N+1's tension before closing Chapter N.
4. **Pattern Interrupts (every 60–90s):** Mark `[PAUSE 1.5s]` or `[SCENE SHIFT]` before sharp lines; shift from macro study to a tiny sensory detail; pose 1 direct question.
5. **2-Minute Challenge + Close (final 90s):** Close every open loop, give one doable tonight action (triggers comments/saves), end calmly without begging for likes.

## 3. Production & QA Procedure
1. **Draft + Human Authorship Proof (YPP Inauthentic Content Compliance):**
   - Save `episodes/<id>/script_v1_draft.md`, then have the human do a 10-minute voice/phrasing edit pass into `episodes/<id>/script.md` (git diff proves real human authorship).
   - Never make YMYL medical, legal, or financial authority claims.
2. **Generate Visuals (Free-First + Runware Fallback, Locked Format):**
   - **Always check/use Antigravity's built-in `image-generator` ($0) first** before spending API credits, anchored to `episodes/sample-001/scenes/scene_01.png` (exact `16:9` full-bleed sepia ink-wash style, warm amber highlights, deep midnight shadows, darkened lower 18% for captions, zero text/borders).
   - **Only when `image-generator` hits `HTTP 429` quota exhaustion**, run `python3 scripts/gen_scenes_runware.py episodes/<id>` for the remaining missing scenes (`--model dev` default `runware:101@1`, or `--model schnell` `runware:100@1`). The script enforces the exact same sepia ink-wash prompt prefix/suffix, `1344x768` widescreen PNG output (scaling cleanly to `1920x1080`), and skips scenes already on disk.
   - Visually inspect generated scenes for style consistency and zero unwanted text or borders before rendering.
3. **Render via `scripts/build_video.py`:**
   - Enforces cached TTS per scene (0 extra credits on re-render), alternating 4 Ken Burns motions, `0.4s` batched cross-dissolves (RAM-safe for OVH VPS), 30ms audio boundary fades, `-16 LUFS` loudness normalization, royalty-free ambient music bed (`--music` or `"music"` in `episode.json`), dangling-word caption guard, and ASS subtitles burned **LAST**.
4. **Self-Eval (Mandatory Before Publishing):**
   - Verify stream specs via `ffprobe`.
   - Measure audio via `ffmpeg -i <final.mp4> -af ebur128=peak=true -f null -` (target `-14` to `-16.5 LUFS`, True Peak `<= -1.0 dBFS`).
   - Extract and inspect 4–6 rendered frames (start, cut boundary, midpoints, end) for subtitle legibility and visual continuity.

## 4. Weekly Self-Improvement Loop (Zernio -> Learnings)
Every Monday at 09:00 (defined in `schedules/weekly-zernio-learn.md`), run:
```bash
python3 scripts/zernio_learn.py
```
Then review `analytics/latest-report.md` and update `.agents/skills/yt-studio/learnings.md` with concrete rules:
- **Keep doing:** Hook patterns, thumbnail wordings, chapter lengths, and topics in the top quartile of CTR, AVD, and comment rate across YouTube and Facebook.
- **Stop doing:** Topics, intros, or pacing choices where retention drops >40% in the first 30 seconds or CTR sits <3%.
- **Next experiment:** Exactly 1 controlled variable to test in the next episode (e.g., hook style, thumbnail contrast, or 3-min Facebook chapter cut vs full 16:9 cross-post).
