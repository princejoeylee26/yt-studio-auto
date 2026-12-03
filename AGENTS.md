# Project Operating Manual (Portable Laptop <-> OVH VPS)

Read this file first in any session (Antigravity, Hermes Agent, Claude Code, or Codex).

## 1. Current Plan & Decisions
- **Approved Memo & Cost Analysis:** [docs/memos/youtube-automation-overview.md](docs/memos/youtube-automation-overview.md)
- **Active Decision (2026-12-03):** Run a **$0 incremental-spend 5-video local pilot** on Mac first (Channel #1: **The Midnight Ledger** — burned-out 25-40 tech/desk workers scrolling at midnight; 15-20 min narrative parable + behavioral psychology + 2-minute challenge).
- **Channel #1 Live Identity (Connected in Zernio Free — 2/2 slots = $0/mo):**
  - **Brand Name:** The Midnight Ledger (`brand/logo.png`, `brand/youtube_banner.png`, `brand/facebook_cover.png`)
  - **YouTube:** `@TheMidnightLedger-26` (Zernio account ID: `6b1146aa51e035115962d94c`)
  - **Facebook Page:** `@TheMidnightLedger` (Zernio account ID: `6b11471351e035115962d97a`)
  - **Channel Email:** `themidnightledger26@gmail.com`
  - **Zernio Profile:** `Default` (`6b114691603e650864cba8b4`)
  - **Multi-Platform Video Format Rule:** Render and upload **ONE `16:9` (`1920x1080`, 24fps, H.264/AAC) `.mp4`** to BOTH YouTube Long-Form and Facebook Page (native horizontal long-form video). Do NOT render separate aspect ratios during the 5-video pilot; optional `9:16` teaser Shorts/Reels wait until post-gate.
- **KILL / CONTINUE Gate (2026-12-17):** At least 1 of 5 videos hits **>4% CTR and >35% AVD** (or **5+ unprompted 2-minute challenge comments**). Only after passing do we provision the OVH VPS and Hermes automation.
- **Ruled Out Permanently:** Full AI video (MiniMax Hailuo ~$96/video), MoneyPrinterTurbo stock-clip loops (YouTube Inauthentic Content rejection risk), Kids/COPPA niche, monthly image subscriptions (Midjourney/Leonardo).
- **Deferred to Phase 2 (Post-Gate):** OVHcloud VPS-2 Singapore ($10/mo, 4 vCPU, 8 GB RAM, 75 GB NVMe), Nous Hermes Agent (Telegram gateway), MiniMax M3/Speech Turbo, multi-profile `profiles/<slug>.yaml`, and optional self-hosted n8n.

## 2. Skills & Tools Inventory
| Phase | Role | Tool / Skill | Notes |
| :--- | :--- | :--- | :--- |
| **Phase 1 (Mac)** | Scripts & orchestration | Antigravity | Interactive local producer ($0 extra). |
| **Phase 1 (Mac)** | Illustrations & thumbnail | Antigravity `image-generator` -> Runware fallback | Always try built-in `image-generator` ($0) first; on 429 quota hit, fall back to `scripts/gen_scenes_runware.py` (FLUX.1 Dev/Schnell, same 16:9 sepia ink-wash format). |
| **Phase 1 & 2** | Narration (TTS) | ElevenLabs (existing plan) | **Always call Flash/Turbo API (0.5 credit/char)**, not Multilingual v2 (1 credit/char). |
| **Phase 1 & 2** | Upload, analytics, comments | Zernio API | First 2 connected accounts are **$0/mo** (includes thumbnails, AI disclosure flag, retention analytics, comments inbox). |
| **Phase 1 & 2** | Video assembly & QA | Python + FFmpeg + `video-use` rules | Do NOT run `video-use`'s talking-head take cutter. Enforce its hard rules: subtitles LAST, 30ms audio fades, EBU R128 loudness check, visual boundary verification. |
| **Phase 2 (VPS)** | Unattended agent + personal AI | Nous Hermes Agent (MIT) | `curl -fsSL https://hermes-agent.nousresearch.com/install.sh \| bash` + Telegram gateway. |
| **Phase 2 (VPS)** | Unattended LLM / overflow TTS | MiniMax M3 / Speech Turbo | Pay-as-you-go API; Speech Turbo ~$60/1M chars. |
| **Phase 2 (VPS)** | Unattended scene images | Runware API (`runware:101@1` Dev / `runware:100@1` Schnell) | Pay-as-you-go (`~$0.001-$0.013`/img). Zero monthly subscription. |

## 3. Portable Machine Setup (macOS Laptop or Ubuntu 26.04 OVH VPS)
1. **Install system prerequisites:**
   - **macOS:** `brew install ffmpeg git` and `curl -LsSf https://astral.sh/uv/install.sh | sh`
   - **Ubuntu (OVH VPS):** `sudo apt update && sudo apt install -y ffmpeg git curl python3` and `curl -LsSf https://astral.sh/uv/install.sh | sh`
2. **Clone repo, enable secret-guard hooks, & create secrets file (never commit `.env`):**
   ```bash
   git config --local core.hooksPath .githooks
   cp .env.example .env
   chmod 600 .env
   ```
   - **Secret protection:** `.agents/hooks.json` (`guard-env-secrets`) blocks Antigravity from reading or printing `.env` values while allowing scripts to load `.env` at runtime; `.githooks/pre-commit` blocks committing `.env` or API keys.
3. **Required environment variables:** Fill only what the active phase needs (see `.env.example`).
   - Phase 1 (Mac): `ELEVENLABS_API_KEY`, `ZERNIO_API_KEY`, `ZERNIO_YOUTUBE_ACCOUNT_ID`, `ZERNIO_FACEBOOK_ACCOUNT_ID` (2 free Zernio slots = $0/mo), optional `RUNWARE_API_KEY` (fallback when built-in `image-generator` hits 429)
   - Phase 2 (VPS): add `MINIMAX_API_KEY`, `TELEGRAM_BOT_TOKEN` (reuses `RUNWARE_API_KEY`)
4. **Weekly Zernio analytics schedule (repo-only reminder — do NOT install host cron automatically):**
   - Spec & prompt live in `schedules/weekly-zernio-learn.md` (`0 9 * * 1`, Mondays 09:00: run `python3 scripts/zernio_learn.py --days 30` and update `.agents/skills/yt-studio/learnings.md`).
   - Any session on a new laptop or OVH VPS reads this reminder here; only activate a live cron/scheduler when explicitly requested.
5. **Install skills (optional on new laptop):**
   - `gstack`: install via gstack checkout (`./setup --host agy`) for `/gstack-office-hours`, `/gstack-review`, `/gstack-ship`.
   - `video-use`: reference skill at `~/.gemini/config/skills/video-use/SKILL.md` (used for FFmpeg QA/loudness/subtitle conventions).
6. **Phase 2 OVH VPS guardrails (8 GB RAM / 75 GB NVMe):**
   - Never run >1 FFmpeg job concurrently (`-threads 2`, `nice -n 15`).
   - Delete temp PNGs and rendered `.mp4` automatically after Zernio confirms upload; keep only scripts, prompts, thumbnails, and analytics JSON.

## 4. Repo Layout Convention
- `AGENTS.md` — this portable operating manual & decision ledger
- `.agents/skills/yt-studio/` — self-improving Channel #1 production skill (`SKILL.md` + rolling `learnings.md`)
- `.agents/hooks/` — `guard-env.py` secret-protection hook (never exposes `.env`)
- `scripts/` — `build_video.py` (ElevenLabs Flash v2.5 + FFmpeg Ken Burns/xfade/ASS), `gen_scenes_runware.py` (Runware FLUX fallback for missing scenes), and `zernio_learn.py` (cross-platform analytics learner)
- `schedules/` — repo-only schedule reminder (`weekly-zernio-learn.md`; no host cron installed automatically)
- `analytics/` — Zernio weekly snapshots (`snapshots/*.json`) and latest cross-platform report (`latest-report.md`)
- `brand/` — ready-to-upload logo (`logo.png`), YouTube banner (`youtube_banner.png`), Facebook cover (`facebook_cover.png`), and text-free background (`banner_bg.png`)
- `docs/brand-and-channel-setup.md` — live YouTube + Facebook Page identity, copy-paste metadata, and Zernio setup guide
- `docs/memos/` — discovery memos and profitability analyses (not design specs)
- `docs/designs/` — approved build specs once Phase 2 starts
- `profiles/` — per-channel configs (`profiles/<slug>/config.yaml`, Phase 2+)
- `episodes/` — lightweight versioned scripts, edit diffs, prompts, and manifests (git-ignored heavy `.mp4`/`.wav`/`.mp3` renders)
