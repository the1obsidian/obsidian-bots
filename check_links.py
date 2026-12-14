"""Weekly link check: every URL in links.txt must answer.

200-399 = OK. 403/405/429 = warning (site blocks bots, link may still be fine).
Anything else / network error = failure (exit 1 so the workflow goes red).
"""
import pathlib
import sys
import urllib.error
import urllib.request

UA = "Obsidian-Bots/1.0 (+https://github.com/the1obsidian/obsidian-bots)"
WARN = {403, 405, 429}


def check(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        print(f"ERROR {url} ({e})")
        return None


def main():
    urls = [l.strip() for l in pathlib.Path("links.txt").read_text().splitlines()
            if l.strip() and not l.startswith("#")]
    bad = 0
    for url in urls:
        code = check(url)
        if code is None or (code >= 400 and code not in WARN):
            print(f"BAD  {code} {url}")
            bad += 1
        elif code in WARN:
            print(f"WARN {code} {url} (bot-blocked, verify by hand)")
        else:
            print(f"OK   {code} {url}")
    print(f"{len(urls)} links, {bad} bad")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
