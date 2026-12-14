"""New-video announcer: YouTube RSS -> Discord webhook.

State: seen.txt holds the newest video ID already handled.
First run (no seen.txt) only records state, never announces the back catalog.
Later runs announce every video newer than the stored ID, oldest first.
"""
import json
import os
import pathlib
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
        videos.append({
            "id": e.find("yt:videoId", NS).text,
            "title": e.find("a:title", NS).text,
            "published": e.find("a:published", NS).text,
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


def post_discord(hook, content):
    req = urllib.request.Request(
        hook,
        data=json.dumps({"username": "aiArtist", "content": content}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": UA},
    )
    urllib.request.urlopen(req, timeout=30)


def main():
    req = urllib.request.Request(FEED, headers={"User-Agent": UA})
    videos = parse_feed(urllib.request.urlopen(req, timeout=30).read())
    if not videos:
        print("feed empty")
        return
    seen_path = pathlib.Path("seen.txt")
    seen = seen_path.read_text().strip() if seen_path.exists() else ""
    fresh = new_videos(videos, seen)
    hook = os.environ.get("DISCORD_WEBHOOK", "")
    for v in fresh:
        msg = f"🎬 New video: **{v['title']}**\nhttps://youtu.be/{v['id']}\nShop: {SHOP}"
        if hook:
            post_discord(hook, msg)
            print("announced", v["id"], v["title"])
        else:
            print("no DISCORD_WEBHOOK secret; would announce", v["id"], v["title"])
    seen_path.write_text(videos[0]["id"] + "\n")
    if not fresh:
        print("no new video; latest", videos[0]["id"])


if __name__ == "__main__":
    main()
