import unittest

from announce import new_videos, parse_feed
from analytics import parse_count, parse_subscribers, rss_views

FEED = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015"
      xmlns:media="http://search.yahoo.com/mrss/"
      xmlns="http://www.w3.org/2005/Atom">
 <entry><yt:videoId>bbb</yt:videoId><title>Newest</title>
  <published>2026-12-14T00:00:00+00:00</published>
  <media:group><media:statistics views="1234"/></media:group></entry>
 <entry><yt:videoId>aaa</yt:videoId><title>Older</title>
  <published>2026-12-13T00:00:00+00:00</published>
  <media:group><media:statistics views="99"/></media:group></entry>
</feed>"""


class TestBots(unittest.TestCase):
    def test_parse_feed(self):
        v = parse_feed(FEED)
        self.assertEqual([x["id"] for x in v], ["bbb", "aaa"])

    def test_new_videos(self):
        v = parse_feed(FEED)
        self.assertEqual(new_videos(v, ""), [])            # first run: silent
        self.assertEqual(new_videos(v, "bbb"), [])         # nothing new
        self.assertEqual([x["id"] for x in new_videos(v, "aaa")], ["bbb"])
        self.assertEqual([x["id"] for x in new_videos(v, "gone")], ["bbb"])

    def test_rss_views(self):
        self.assertEqual(rss_views(FEED), {"bbb": 1234, "aaa": 99})

    def test_parse_count(self):
        self.assertEqual(parse_count("456 subscribers"), 456)
        self.assertEqual(parse_count("1.23K subscribers"), 1230)
        self.assertEqual(parse_count("2M"), 2_000_000)
        self.assertIsNone(parse_count(""))

    def test_parse_subscribers(self):
        html = '{"subscriberCountText":{"simpleText":"1.05K subscribers"}}'
        self.assertEqual(parse_subscribers(html), 1050)


if __name__ == "__main__":
    unittest.main()
