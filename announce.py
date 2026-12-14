import os, urllib.request, xml.etree.ElementTree as ET, pathlib
FEED="https://www.youtube.com/feeds/videos.xml?channel_id=UCOosg_DmKHBeBklQJJaEZVQ"
data=urllib.request.urlopen(FEED).read()
ns={"a":"http://www.w3.org/2005/Atom","yt":"http://www.youtube.com/xml/schemas/2015"}
root=ET.fromstring(data); e=root.find("a:entry",ns)
vid=e.find("yt:videoId",ns).text; title=e.find("a:title",ns).text
seen=pathlib.Path("seen.txt"); old=seen.read_text().strip() if seen.exists() else ""
if vid!=old:
    seen.write_text(vid)
    hook=os.environ.get("DISCORD_WEBHOOK","")
    if hook and old:
        import json
        req=urllib.request.Request(hook,data=json.dumps({"content":f"New video: {title}\nhttps://youtu.be/{vid}"}).encode(),headers={"Content-Type":"application/json"})
        urllib.request.urlopen(req)
    print("new",vid,title)
else: print("no new video")
