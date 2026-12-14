"""Weekly public analytics for aiArtist -> analytics/latest.md + Discord summary.

Public data only (RSS + channel page). Qualified watch hours are NOT public,
so this never estimates them; check YouTube Studio > Earn for that number.
State: analytics/state.json (previous snapshot for week-over-week deltas).
"""
import json
import os
import pathlib
import re
import urllib.request
from datetime import date, datetime, timezone

from announce import FEED, UA, parse_feed, post_discord

CHANNEL_URL = "https://www.youtube.com/@1aiartist"
GOAL_SUBS = 1000
GOAL_DATE = date(2027, 2, 1)  # 4,000-hour bar doubles to 8,000 after Jan 31, 2027
STATE = pathlib.Path("analytics/state.json")
REPORT = pathlib.Path("analytics/latest.md")


def parse_count(text):
    """'1.23K subscribers' / '456' / '2M' -> int, or None."""
    if not text:
        return None
    m = re.search(r"([\d][\d,\.]*)\s*([KMB])?", text.replace(",", ""))
    if not m:
        return None
    n = float(m.group(1))
    mult = {"K": 1_000, "M": 1_000_000, "B": 1_000_000_000}.get(m.group(2), 1)
    return int(n * mult)


def parse_subscribers(html):
    m = re.search(r'"subscriberCountText":\{"simpleText":"([^"]+)"', html)
    if m:
        return parse_count(m.group(1))
    m = re.search(r'([\d][\d,\.]*[KMB]?)\s+subscribers', html)
    return parse_count(m.group(1)) if m else None


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US"})
    return urllib.request.urlopen(req, timeout=30).read()


def rss_views(data):
    """videoId -> view count from RSS media:statistics."""
    text = data.decode("utf-8", "ignore")
    out = {}
    for block in re.findall(r"<entry>(.*?)</entry>", text, re.S):
        vid = re.search(r"<yt:videoId>([^<]+)</yt:videoId>", block)
        views = re.search(r'<media:statistics views="(\d+)"', block)
        if vid:
            out[vid.group(1)] = int(views.group(1)) if views else None
    return out


def build_report(now, subs, videos, views, prev):
    days_left = max((GOAL_DATE - now.date()).days, 0)
    lines = [f"# aiArtist weekly analytics — {now:%Y-%m-%d}", ""]
    if subs is not None:
        need = max(GOAL_SUBS - subs, 0)
        per_day = need / days_left if days_left else 0
        lines.append(f"- Subscribers: **{subs:,}** / {GOAL_SUBS:,} goal "
                      f"({need:,} to go, ~{per_day:.1f}/day for {days_left} days to Feb 1, 2027)")
        if prev and prev.get("subs") is not None:
            lines.append(f"- Subscriber change since last report: {subs - prev['subs']:+,}")
    else:
        lines.append("- Subscribers: could not read public count this run")
    lines.append("- Qualified watch hours: not public — check YouTube Studio > Earn "
                 "(goal 4,000 before Feb 1, 2027)")
    gained = 0
    if prev and prev.get("views"):
        for vid, v in views.items():
            old = prev["views"].get(vid)
            if v is not None and old is not None and v > old:
                gained += v - old
        lines.append(f"- Views gained on tracked videos since last report: **{gained:,}**")
    lines += ["", "## Latest videos (public view counts)", ""]
    for v in videos[:10]:
        vc = views.get(v["id"])
        lines.append(f"- [{v['title']}](https://youtu.be/{v['id']}) — "
                     f"{vc:,} views" if vc is not None else
                     f"- [{v['title']}](https://youtu.be/{v['id']})")
    return "\n".join(lines) + "\n", gained


def main():
    now = datetime.now(timezone.utc)
    feed_data = fetch(FEED)
    videos = parse_feed(feed_data)
    views = rss_views(feed_data)
    try:
        subs = parse_subscribers(fetch(CHANNEL_URL).decode("utf-8", "ignore"))
    except Exception as e:
        print("subscriber fetch failed:", e)
        subs = None
    prev = json.loads(STATE.read_text()) if STATE.exists() else None
    report, gained = build_report(now, subs, videos, views, prev)
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(report)
    STATE.write_text(json.dumps(
        {"date": now.isoformat(), "subs": subs, "views": views}, indent=1) + "\n")
    print(report)
    hook = os.environ.get("DISCORD_WEBHOOK", "")
    if hook:
        summary = report.split("## Latest videos")[0].strip()
        post_discord(hook, "📊 **aiArtist weekly analytics**\n" +
                     "\n".join(l[2:] if l.startswith("- ") else l
                               for l in summary.splitlines()[2:]))
        print("posted summary to Discord")


if __name__ == "__main__":
    main()
