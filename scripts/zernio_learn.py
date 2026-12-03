#!/usr/bin/env python3
"""Pull cross-platform analytics from Zernio API, rank winners/losers, and append learnings."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANALYTICS_DIR = ROOT / "analytics"
SNAPSHOTS_DIR = ANALYTICS_DIR / "snapshots"
REPORT_PATH = ANALYTICS_DIR / "latest-report.md"
LEARNINGS_PATH = ROOT / ".agents/skills/yt-studio/learnings.md"
BASE_URL = "https://zernio.com/api/v1"


def load_dotenv(path: Path) -> None:
    """Silently load .env without ever printing secret values."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k:
            os.environ.setdefault(k, v)


def zernio_get(api_key: str, endpoint: str, params: dict | None = None) -> tuple[int, dict | list | str]:
    qs = f"?{urllib.parse.urlencode(params)}" if params else ""
    url = f"{BASE_URL}{endpoint}{qs}"
    req = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:300]
        return exc.code, body
    except Exception as exc:
        return 0, str(exc)


def _extract_list(payload: dict | list | str, *keys: str) -> list[dict]:
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if isinstance(payload, dict):
        for k in keys:
            val = payload.get(k)
            if isinstance(val, list):
                return [x for x in val if isinstance(x, dict)]
    return []


def normalize_post(raw: dict) -> list[dict]:
    """Normalize a Zernio post (expanding per-platform entries when cross-posted) into comparable rows."""
    base_title = (raw.get("title") or raw.get("content") or raw.get("caption") or "Untitled").strip()
    base_title = (base_title.splitlines()[0] if base_title else "Untitled")[:80]
    pub = str(raw.get("publishedAt") or raw.get("createdAt") or "")
    post_id = str(raw.get("_id") or raw.get("id") or raw.get("postId") or "")

    entries = raw.get("platforms") if isinstance(raw.get("platforms"), list) and raw.get("platforms") else [raw]
    rows: list[dict] = []
    for entry in entries:
        metrics = entry.get("analytics") or raw.get("analytics") or entry.get("metrics") or entry.get("stats") or entry
        views = int(metrics.get("views") or metrics.get("totalViews") or metrics.get("impressions") or metrics.get("reach") or 0)
        likes = int(metrics.get("likes") or metrics.get("totalLikes") or metrics.get("reactions") or 0)
        comments = int(metrics.get("comments") or metrics.get("totalComments") or 0)
        shares = int(metrics.get("shares") or metrics.get("reposts") or 0)
        ctr = float(metrics.get("ctr") or metrics.get("clickThroughRate") or 0.0)
        avd = float(metrics.get("averageViewPercentage") or metrics.get("completionRate") or metrics.get("avd") or 0.0)
        eng_rate = (
            float(metrics.get("engagementRate"))
            if metrics.get("engagementRate")
            else (round(((likes + comments * 3 + shares * 4) / views) * 100.0, 2) if views > 0 else 0.0)
        )
        rows.append({
            "id": str(entry.get("platformPostId") or post_id),
            "platform": str(entry.get("platform") or raw.get("platform") or raw.get("network") or "unknown").lower(),
            "title": base_title,
            "published_at": pub,
            "views": views,
            "likes": likes,
            "comments": comments,
            "shares": shares,
            "ctr": ctr,
            "avd": avd,
            "engagement_score": round(eng_rate, 2),
        })
    return rows


def analyze_posts(posts: list[dict]) -> dict:
    """Group metrics by platform and rank top performers vs underperformers."""
    by_platform: dict[str, list[dict]] = {}
    for p in posts:
        by_platform.setdefault(p["platform"], []).append(p)

    platform_summary: dict[str, dict] = {}
    for plat, items in sorted(by_platform.items()):
        total_views = sum(i["views"] for i in items)
        total_comments = sum(i["comments"] for i in items)
        avg_views = round(total_views / len(items), 1) if items else 0.0
        avg_eng = round(sum(i["engagement_score"] for i in items) / len(items), 2) if items else 0.0
        platform_summary[plat] = {
            "posts": len(items),
            "total_views": total_views,
            "avg_views": avg_views,
            "total_comments": total_comments,
            "avg_engagement_score": avg_eng,
        }

    ranked = sorted(posts, key=lambda x: (x["views"], x["engagement_score"], x["comments"]), reverse=True)
    winners = ranked[:3]
    losers = list(reversed(ranked[-3:])) if len(ranked) > 3 else []
    gate_hits = [
        p for p in posts
        if p["platform"] == "youtube" and ((p["ctr"] > 4.0 and p["avd"] > 35.0) or p["comments"] >= 5)
    ]
    return {
        "total_posts": len(posts),
        "platforms": platform_summary,
        "winners": winners,
        "underperformers": losers,
        "youtube_gate_hits": gate_hits,
    }


def render_report(run_date: str, window_days: int, accounts: list[dict], analysis: dict, notes: list[str]) -> str:
    lines = [
        f"# Zernio Cross-Platform Weekly Analysis ({run_date})",
        "",
        f"- **Lookback window:** Last {window_days} days",
        f"- **Connected accounts:** {len(accounts)}",
        f"- **Posts analyzed:** {analysis['total_posts']}",
        f"- **YouTube Pilot Gate hits (>4% CTR & >35% AVD, or >=5 comments):** {len(analysis['youtube_gate_hits'])}",
        "",
        "## Platform Breakdown",
        "| Platform | Posts | Total Views | Avg Views | Comments | Avg Engagement Score |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    if analysis["platforms"]:
        for plat, s in analysis["platforms"].items():
            lines.append(
                f"| {plat} | {s['posts']} | {s['total_views']} | {s['avg_views']} | "
                f"{s['total_comments']} | {s['avg_engagement_score']}% |"
            )
    else:
        lines.append("| (none yet) | 0 | 0 | 0 | 0 | 0% |")

    lines.extend(["", "## Top Performers (Double Down)"])
    if analysis["winners"]:
        for p in analysis["winners"]:
            lines.append(
                f"- **[{p['platform']}] {p['title']}** — {p['views']} views, {p['comments']} comments, "
                f"CTR {p['ctr']}%, AVD {p['avd']}%, Eng {p['engagement_score']}%"
            )
    else:
        lines.append("- No published posts in this window yet.")

    lines.extend(["", "## Underperformers (Diagnose & Cut/Rewrite)"])
    if analysis["underperformers"]:
        for p in analysis["underperformers"]:
            lines.append(
                f"- **[{p['platform']}] {p['title']}** — {p['views']} views, {p['comments']} comments, "
                f"CTR {p['ctr']}%, AVD {p['avd']}%, Eng {p['engagement_score']}%"
            )
    else:
        lines.append("- Need >3 published posts to compare bottom performers.")

    if notes:
        lines.extend(["", "## API & Sync Notes"])
        for n in notes:
            lines.append(f"- {n}")

    lines.extend([
        "",
        "## Action Items for Next Episode",
        "- Reuse the hook/title framing from top performers; cut patterns from bottom performers.",
        "- Check retention drops on YouTube (`video-retention`) and compare comment depth on Facebook.",
    ])
    return "\n".join(lines) + "\n"


def append_learning(run_date: str, analysis: dict) -> None:
    if not LEARNINGS_PATH.is_file():
        return
    existing = LEARNINGS_PATH.read_text(encoding="utf-8")
    marker = f"### {run_date} (Zernio Auto-Sync)"
    if marker in existing:
        return  # Idempotent per day

    top = analysis["winners"][0] if analysis["winners"] else None
    low = analysis["underperformers"][0] if analysis["underperformers"] else None
    block = [f"\n{marker}"]
    block.append(
        f"- **Volume:** {analysis['total_posts']} posts across {len(analysis['platforms'])} platform(s); "
        f"YouTube gate hits: {len(analysis['youtube_gate_hits'])}."
    )
    if top:
        block.append(
            f"- **Worked best:** [{top['platform']}] \"{top['title']}\" "
            f"({top['views']} views, {top['comments']} comments, CTR {top['ctr']}%, AVD {top['avd']}%)."
        )
    if low:
        block.append(
            f"- **Weakest:** [{low['platform']}] \"{low['title']}\" "
            f"({low['views']} views, CTR {low['ctr']}%, AVD {low['avd']}%)."
        )
    if not top:
        block.append("- **Status:** No published posts yet; publish Episode #1 to seed retention data.")
    LEARNINGS_PATH.write_text(existing.rstrip() + "\n" + "\n".join(block) + "\n", encoding="utf-8")


def run_sync(days: int = 30) -> int:
    load_dotenv(ROOT / ".env")
    api_key = os.environ.get("ZERNIO_API_KEY", "").strip()
    run_date = dt.date.today().isoformat()
    SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)

    if not api_key:
        msg = "ZERNIO_API_KEY not set in .env — skipping live pull. Add ZERNIO_API_KEY after connecting YouTube/Facebook."
        print(msg)
        report = render_report(run_date, days, [], analyze_posts([]), [msg])
        REPORT_PATH.write_text(report, encoding="utf-8")
        return 0

    from_date = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    to_date = run_date
    notes: list[str] = []

    acc_code, acc_data = zernio_get(api_key, "/accounts")
    accounts = _extract_list(acc_data, "accounts", "data", "items") if acc_code == 200 else []
    if acc_code != 200:
        notes.append(f"GET /accounts returned HTTP {acc_code}")

    posts_code, posts_data = zernio_get(api_key, "/analytics", {"fromDate": from_date, "toDate": to_date})
    raw_posts = _extract_list(posts_data, "posts", "data", "items") if posts_code == 200 else []
    if posts_code != 200:
        notes.append(f"GET /analytics returned HTTP {posts_code}")

    # Optional platform-level insight snapshots using connected accountIds
    platform_insights: dict[str, dict | list | str] = {}
    for acc in accounts:
        plat = str(acc.get("platform") or "").lower()
        aid = str(acc.get("_id") or acc.get("id") or "")
        if plat == "facebook" and aid:
            code, data = zernio_get(api_key, "/analytics/facebook/page-insights", {"accountId": aid, "since": from_date, "until": to_date})
            if code == 200:
                platform_insights["facebook_page"] = data
            else:
                notes.append(f"/analytics/facebook/page-insights unavailable (HTTP {code})")

    normalized = [row for p in raw_posts for row in normalize_post(p)]
    analysis = analyze_posts(normalized)

    snapshot = {
        "date": run_date,
        "window_days": days,
        "accounts_count": len(accounts),
        "posts": normalized,
        "analysis": analysis,
        "platform_insights": platform_insights,
        "notes": notes,
    }
    snap_path = SNAPSHOTS_DIR / f"{run_date}.json"
    snap_path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")

    report = render_report(run_date, days, accounts, analysis, notes)
    REPORT_PATH.write_text(report, encoding="utf-8")
    append_learning(run_date, analysis)
    print(f"Zernio sync complete: {len(normalized)} posts analyzed -> {REPORT_PATH}")
    return 0


def self_test() -> None:
    raw_samples = [
        {
            "_id": "p1", "content": "Why You Scroll Until 2 AM",
            "platforms": [
                {"platform": "youtube", "platformPostId": "1", "analytics": {"views": 1800, "likes": 120, "comments": 14, "shares": 22, "ctr": 5.6, "averageViewPercentage": 42.1}},
                {"platform": "facebook", "platformPostId": "2", "analytics": {"views": 3200, "likes": 210, "comments": 35, "shares": 88}},
            ],
        },
        {
            "_id": "3", "platform": "youtube", "title": "Generic Morning Routine",
            "analytics": {"views": 110, "likes": 4, "comments": 0, "ctr": 2.1, "avd": 18.0},
        },
        {
            "_id": "4", "platform": "tiktok", "title": "The 2-Minute Paper Trick",
            "analytics": {"views": 950, "likes": 70, "comments": 6, "shares": 12},
        },
    ]
    sample_posts = [row for r in raw_samples for row in normalize_post(r)]
    res = analyze_posts(sample_posts)
    assert res["total_posts"] == 4
    assert set(res["platforms"].keys()) == {"facebook", "tiktok", "youtube"}
    assert res["winners"][0]["platform"] == "facebook"
    assert res["underperformers"][0]["id"] == "3"
    assert len(res["youtube_gate_hits"]) == 1
    rep = render_report("2026-12-10", 30, [{"id": "yt1"}, {"id": "fb1"}], res, [])
    assert "Top Performers" in rep and "Why You Scroll Until 2 AM" in rep
    print("self-test passed (5/5)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Pull Zernio multi-platform analytics and update learnings")
    parser.add_argument("--days", type=int, default=30, help="Lookback window in days (default: 30)")
    parser.add_argument("--self-test", action="store_true", help="Run offline normalization & ranking checks")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    sys.exit(run_sync(days=args.days))


if __name__ == "__main__":
    main()
