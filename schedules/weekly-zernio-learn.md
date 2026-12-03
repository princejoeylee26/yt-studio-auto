# Weekly Zernio Cross-Platform Analytics & Learning Schedule (Repo Ledger)

Kept in-repo as the source of truth so any machine or agent session (Laptop or OVH VPS) remembers the schedule without mutating host crontab until you explicitly enable it.

- **Cadence:** Weekly — Mondays at `09:00` (`0 9 * * 1`)
- **Command:** `python3 scripts/zernio_learn.py --days 30`
- **Outputs:**
  - `analytics/snapshots/YYYY-MM-DD.json` — raw multi-platform snapshot (YouTube, Facebook Page, future TikTok/IG)
  - `analytics/latest-report.md` — ranked top performers vs underperformers + YouTube Pilot Gate status
  - `.agents/skills/yt-studio/learnings.md` — rolling lessons read before every new episode

## Agent Review Prompt (Run Weekly or on `/schedule`)
> Load `.agents/skills/yt-studio/SKILL.md`. Run `python3 scripts/zernio_learn.py --days 30`, read `analytics/latest-report.md`, diagnose what hooks, titles, thumbnails, and platforms (YouTube vs Facebook vs others) outperformed or underperformed, append up to 3 concrete next-episode rules to `.agents/skills/yt-studio/learnings.md`, and summarize concisely.
