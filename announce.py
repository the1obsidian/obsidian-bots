"""New-video announcer: YouTube RSS -> Discord webhook.

State: seen.txt holds the newest video ID already handled.
First run (no seen.txt) only records state, never announces the back catalog.
Later runs announce every video newer than the stored ID, oldest first.

Hardened 2026-12-18: transient RSS/Discord failures retry with backoff and
never fail the workflow (the next scheduled run retries); seen.txt only
advances after every fresh video was actually announced, so a failed or
unconfigured webhook can no longer silently swallow an announcement.
"""
import json
import os
import pathlib
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

CHANNEL_ID = "UCOosg_DmKHBeBklQJJaEZVQ"
FEED = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
SHOP = "https://the1obsidian.github.io/obsidian-shop/"
UA = "Obsidian-Bots/1.0 (+https://github.com/the1obsidian/obsidian-bots)"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}


def parse_feed(data):
    root = ET.fromstring(data)
    videos = []
    for e in root.findall("a:entry", NS):
        vid = e.find("yt:videoId", NS)
        title = e.find("a:title", NS)
        published = e.find("a:published", NS)
        if vid is None or not vid.text:
            continue
        videos.append({
            "id": vid.text,
            "title": title.text if title is not None and title.text else "(untitled)",
            "published": published.text if published is not None else "",
        })
    return videos  # newest first


def new_videos(videos, seen_id):
    """Videos newer than seen_id, oldest first. Empty if seen is newest/unknown."""
    if not videos or not seen_id:
        return []
    out = []
    for v in videos:
        if v["id"] == seen_id:
            break
        out.append(v)
    else:
        # seen_id fell off the feed; only announce the newest to avoid spam
        out = videos[:1]
    return list(reversed(out))[:5]


def fetch(url, data=None, headers=None, attempts=3):
    """GET/POST with retry+backoff on transient errors. Raises last error."""
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, data=data, headers=headers or {})
            return urllib.request.urlopen(req, timeout=30).read()
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            last = exc
            # 4xx (except 429) will not fix itself by retrying
            if isinstance(exc, urllib.error.HTTPError) and 400 <= exc.code < 500 and exc.code != 429:
                raise
            if i < attempts - 1:
                time.sleep(5 * (i + 1))
    raise last


def post_discord(hook, content):
    fetch(
        hook,
        data=json.dumps({"username": "aiArtist", "content": content}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": UA},
    )


def main():
    try:
        data = fetch(FEED, headers={"User-Agent": UA})
        videos = parse_feed(data)
    except Exception as exc:  # transient feed/network trouble: retry next run
        print(f"::warning::RSS fetch failed ({exc!r}); will retry next scheduled run")
        return
    if not videos:
        print("feed empty")
        return
    seen_path = pathlib.Path("seen.txt")
    seen = seen_path.read_text().strip() if seen_path.exists() else ""
    fresh = new_videos(videos, seen)
    hook = os.environ.get("DISCORD_WEBHOOK", "")
    if fresh and not hook:
        print(f"::warning::no DISCORD_WEBHOOK secret; {len(fresh)} video(s) waiting, seen.txt NOT advanced")
        return
    for v in fresh:
        msg = f"🎬 New video: **{v['title']}**\nhttps://youtu.be/{v['id']}\nShop: {SHOP}"
        try:
            post_discord(hook, msg)
        except Exception as exc:
            print(f"::warning::Discord post failed for {v['id']} ({exc!r}); seen.txt NOT advanced, will retry next run")
            return
        print("announced", v["id"], v["title"])
    seen_path.write_text(videos[0]["id"] + "\n")
    if not fresh:
        print("no new video; latest", videos[0]["id"])


if __name__ == "__main__":
    main()
