# Brand Identity & Channel Setup Guide (YouTube + Facebook Page)

Complete copy-paste setup manual for **Channel #1** (midnight calm parables + behavioral psychology + 2-minute resets for burned-out 25–40 tech and desk workers).

---

## 1. Live Brand Identity (Active as of 2026-12-03)

- **Brand Name:** **The Midnight Ledger**
- **YouTube Handle:** `@TheMidnightLedger-26` (`https://www.youtube.com/@TheMidnightLedger-26`, Zernio ID `6b1146aa51e035115962d94c`)
- **Facebook Page:** `@TheMidnightLedger` (`https://www.facebook.com/TheMidnightLedger`, Zernio ID `6b11471351e035115962d97a`)
- **Dedicated Gmail:** `themidnightledger26@gmail.com`
- **Zernio Connection:** Both YouTube + Facebook Page connected on Zernio Free (`2/2` free slots = `$0/mo`, Profile `Default` `6b114691603e650864cba8b4`).
- **Multi-Platform Size Rule:** Upload **ONE `16:9` (`1920x1080`) `.mp4`** to both YouTube and Facebook Page. Both platforms natively play and monetize `16:9` long-form video (`3–20 min`). Optional `9:16` teaser Reels/Shorts wait until after the 5-video pilot gate.

*(Backup brand names kept for future Channel #2+ expansion: `Stillness & Signal`, `The Quiet Reset`, `After Hours Mind`, `Lantern & Loop`.)*

### Ready-to-Upload Visual Assets (`brand/`)
All assets match the locked sepia ink-wash visual style of `episodes/sample-001/scenes/scene_01.png`:

| Asset | File | Dimensions | Notes |
| :--- | :--- | :--- | :--- |
| **Profile Avatar / Logo** | `brand/logo.png` | `800 x 800` | High-contrast lantern + ledger + crescent moon on `#14100C`; no text, clean circular crop on YouTube & Facebook. |
| **YouTube Channel Banner** | `brand/youtube_banner.png` | `2560 x 1440` | Title & tagline locked inside YouTube's `1546 x 423` mobile/desktop safe center zone. |
| **Facebook Page Cover** | `brand/facebook_cover.png` | `1640 x 624` | 2x retina (`820 x 312` ratio); centered typography avoids bottom-left avatar overlap. |
| **Text-Free Banner Source** | `brand/banner_bg.png` | `2560 x 1440` | Clean artwork if you swap to a backup channel name later. |

**Brand Palette & Typography:**
- Background charcoal-sepia: `#14100C`
- Warm parchment cream: `#F2E6CE`
- Lantern amber / thumbnail accent: `#D97A32`
- Primary serif font: `Georgia Bold`

> **Need a different name on the banners?** Run `python3 scripts/render_brand_banners.py --title "STILLNESS & SIGNAL" --subtitle "Quiet Stories · Practical Psychology · 2-Minute Resets"` to regenerate both banners from `brand/banner_bg.png` in 2 seconds.

---

## 2. YouTube Channel Setup (Primary — Zernio Slot #1)

### Step A: Create as a Brand Account (Not Your Personal Profile)
1. Sign in to Google with your dedicated personal email (keep completely separate from any company account).
2. Go to [youtube.com/channel_switcher](https://www.youtube.com/channel_switcher) → **Create a channel**.
3. Enter **The Midnight Ledger** and claim `@TheMidnightLedger-26`.
4. Open **YouTube Studio** → **Settings → Channel → Feature eligibility**:
   - **Verify your phone number immediately** (unlocks **videos longer than 15 minutes** and **custom thumbnails** — both are mandatory for Episode #1).
   - Start **Advanced features** verification early (channel history or ID/video verification) so pinned comments and external links unlock quickly.

### Step B: Branding & Channel Info (Studio → Customization)
- **Picture:** Upload `brand/logo.png` (`800 x 800`).
- **Banner image:** Upload `brand/youtube_banner.png` (`2560 x 1440`). Verify the preview keeps `THE MIDNIGHT LEDGER` fully inside "Viewable on all devices."
- **Video watermark:** Upload `brand/logo.png`, set display time to **Entire video** (or **Custom start time: 0:15**).
- **Description (copy-paste):**
  ```text
  Quiet parables, real behavioral psychology, and practical 2-minute resets for tired, overworked minds scrolling past midnight.

  If you close your laptop exhausted yet still cannot shut your brain off at 1 AM, these 15-minute audio-visual essays are built for you—no hype, no hustle lectures, just calm stories grounded in cognitive science and one small habit you can try tonight.

  New episodes weekly.
  Note: Stories and original scripts are written and edited by a human creator, paired with AI-assisted illustrations and narration for calm storytelling. Educational reflections only—not medical or clinical therapy advice.
  ```
- **Channel Keywords (Settings → Channel → Basic info):**
  ```text
  revenge bedtime procrastination, midnight overthinking, burnout recovery, behavioral psychology stories, zeigarnik effect, calm evening essay, how to stop scrolling at night, desk worker burnout, stoic parables, sleep psychology
  ```
- **Audience (Settings → Channel → Advanced settings):**
  - Select **"No, set this channel as not made for kids."** (Prevents COPPA restrictions and keeps comments/notifications active.)

### Step C: Upload Defaults (Settings → Upload defaults)
- **Category:** `Education`
- **Language:** `English`
- **Default Description Template (copy-paste):**
  ```text
  [1-2 sentence hook matching the video's core question]

  Try tonight's 2-minute reset and leave a comment below when you do—I read every one.

  Chapters:
  00:00 Midnight Hook
  00:45 The Parable
  04:00 The Psychology Behind It
  07:30 Why Stillness Feels Loud
  10:45 The Mental Loophole
  13:30 The 2-Minute Reset Challenge

  ---
  About The Midnight Ledger:
  Calm parables and behavioral psychology essays for overworked minds scrolling past midnight.
  Disclosure: Original script written and human-edited; visuals and narration created with AI-assisted tools. Educational reflections only—not medical or mental health treatment.
  ```
- **Per-Video Upload Checklist (YouTube Policy Compliance):**
  - Check **Altered or synthetic content = Yes** whenever photorealistic/AI-generated visuals or synthetic narration could appear realistic (honest disclosure protects YPP eligibility).
  - Never claim medical diagnosis, psychiatric cure, or financial/legal authority.
  - Keep `episodes/<id>/script_v1_draft.md` → human-edited `episodes/<id>/script.md` in git as proof of human creative authorship.

---

## 3. Facebook Page Setup (Secondary — Zernio Slot #2, $0/mo)

Facebook's 25–54 demographic shares calm psychology stories heavily and pays `$3–$6` RPM once eligible for Facebook Content Monetization (CMP).

### Step A: Create the Page
1. Open [facebook.com/pages/create](https://www.facebook.com/pages/create) from your personal Facebook account (your personal profile stays hidden as admin).
2. **Page Name:** `The Midnight Ledger` (must match YouTube exactly).
3. **Category:** `Education` (add secondary: `Digital creator` or `Media`).
4. **Bio (101 characters max — copy-paste):**
   ```text
   Calm parables, behavioral psychology & 2-minute resets for tired minds scrolling past midnight.
   ```

### Step B: Visuals, Username & Page Info
1. **Profile Picture:** Upload `brand/logo.png` (`800 x 800`).
2. **Cover Photo:** Upload `brand/facebook_cover.png` (`1640 x 624`). Reposition only if needed; text is already centered away from the bottom-left avatar.
3. **Page Username (Settings → Page setup → Name / Username):** Set `@TheMidnightLedger` so your clean URL becomes `facebook.com/TheMidnightLedger`.
4. **About / Intro Description (copy-paste):**
   ```text
   Quiet stories, behavioral psychology, and practical 2-minute resets for overworked desk and tech workers who stay up scrolling past midnight. Watch full 15-minute calm essays here and on YouTube (@TheMidnightLedger-26). Educational storytelling only—not medical advice.
   ```
5. **Action Button:** Set to **Watch Now** → paste your YouTube channel URL (`https://www.youtube.com/@TheMidnightLedger-26`).
6. **Meta Business Suite:** Open [business.facebook.com](https://business.facebook.com) and confirm the Page appears cleanly under your account (required for Zernio OAuth + later CMP analytics/monetization).

### Step C: Facebook Cross-Posting & Copyright Guardrails
- **Zero extra scripting:** Cross-post the exact same `16:9` `.mp4` (or a crisp `3–4 min` Chapter 1–2 cut) natively to Facebook via Zernio.
- **Audio copyright rule:** Only use 100% cleared royalty-free / copyright-free ambient beds (Facebook Rights Manager aggressively flags unverified lo-fi tracks and strips monetization).
- **First Comment Hook:** Immediately post a 1-sentence question in the comments (*"What time do you usually catch yourself still scrolling?"*) to trigger Facebook's comment-driven distribution.

---

## 4. Connect Both Channels to Zernio ($0/mo Free Tier)

Zernio Free includes **2 connected accounts = $0/mo** — perfect for YouTube + Facebook Page.

1. Create a Zernio account at [zernio.com](https://zernio.com).
2. Connect **Account #1:** YouTube (`The Midnight Ledger` Brand Account).
3. Connect **Account #2:** Facebook Page (`The Midnight Ledger` via Meta Business Suite OAuth).
4. Generate a Zernio API key and retrieve both Account IDs (`GET /v1/accounts` or from Zernio dashboard).
5. Add these 3 lines to your local `.env` (never commit `.env` — protected by `.githooks/pre-commit` and `.agents/hooks/guard-env.py`):
   ```env
   ZERNIO_API_KEY=<key>
   ZERNIO_YOUTUBE_ACCOUNT_ID=6b1146aa51e035115962d94c
   ZERNIO_FACEBOOK_ACCOUNT_ID=6b11471351e035115962d97a
   ```
6. Verify connection without exposing secrets:
   ```bash
   python3 scripts/zernio_learn.py --days 30
   ```
   Confirm `analytics/latest-report.md` lists `Connected accounts: 2`.

---

## 5. Pilot Launch Checklist (Gate Date: `2026-12-17`)
- [x] YouTube channel created (`@TheMidnightLedger-26`, `themidnightledger26@gmail.com`)
- [ ] YouTube phone verification confirmed (>15 min uploads + custom thumbnails unlocked)
- [ ] `brand/logo.png` and `brand/youtube_banner.png` uploaded to YouTube
- [x] Facebook Page created (`@TheMidnightLedger`)
- [ ] `brand/logo.png` and `brand/facebook_cover.png` uploaded to Facebook Page
- [x] Both accounts connected to Zernio Free (`$0/mo`, verified 2/2 connected via `scripts/zernio_learn.py`)
- [ ] Human 10-minute edit pass completed on `episodes/ep-001/script_v1_draft.md` → `episodes/ep-001/script.md`
- [ ] Publish Episodes #1–#5 (single `16:9` `1920x1080` upload to YouTube + Facebook) and check **2026-12-17 KILL/CONTINUE gate**: >=1 video hits **>4% CTR & >35% AVD** (or **5+ unprompted 2-minute challenge comments**) before provisioning OVH VPS
