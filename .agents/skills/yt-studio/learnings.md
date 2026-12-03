# YT Studio — Rolling Performance Learnings

Updated weekly from Zernio cross-platform analytics (`scripts/zernio_learn.py`) and manual QA reviews. Every new script reads this file first.

## Baseline (2026-12-03 — Pre-Launch / Sample Pilot)
- **Visual craft (verified on `sample-001`):** Anchoring Scenes 2..N to Scene 1 produced cohesive sepia ink-wash storybook art across 4 scenes at $0 cost.
- **Visual style lock (`ep-001` creator feedback, 2026-12-03):** Starting Episode #2, match the **hand-drawn pen-and-ink linework + sepia ink-wash illustration** style of `ep-001` `scene_01`, `scene_04`, `scene_18`, and `scene_24` across all scenes (avoid photorealistic/3D-lit drift from `FLUX.1 [schnell]`). Maximize built-in `image-generator` anchored to `sample-001/scenes/scene_01.png`, and when falling back to Runware, use a style-referenced / hand-drawn ink-linework prompt (or FLUX Kontext/Dev) verified side-by-side against `scene_01` before batching.
- **Caption craft (verified on `sample-001`):** Raw 4-word splitting left dangling trailing words (`"You told yourself you"`). Added stop-word carry-over in `scripts/build_video.py`.
- **Audio craft (verified on `sample-001`):** Locked ElevenLabs `Warm, Grounded Storyteller` (`MFZUKuGQUsGJPQjTS4wC`, `eleven_flash_v2_5`, `speed: 0.94`) over premade `George` to avoid stock-AI voice recognition; normalized to ~`-16 LUFS` / `-1.0 dBFS`. Replace fallback sine drone with a royalty-free warm ambient piano/rain loop for 15–20 min episodes.
- **Reference benchmark (`JrjsTfI4EQA`, Presence & Path):** Replay heatmap peaked at `13:26` (1.00) and `16:28` (0.84) during modern procrastination diagnosis + brain science + concrete 2-minute rule — NOT generic ancient quotes.

## Weekly Zernio Sync Log
<!-- Automated entries appended below by scripts/zernio_learn.py and weekly agent reviews -->

### 2026-12-03 (Zernio Auto-Sync — Connection Verified)
- **Connected:** YouTube (`@TheMidnightLedger-26`) + Facebook Page (`@TheMidnightLedger`) verified live (`2/2` Zernio Free slots).
- **Status:** Pre-Episode #1 baseline (2 Facebook page setup posts synced, 0 video episodes published yet). Publish Episode #1 to seed retention data.
