# Перевіряє канал «Життєворот» і додає нові відео в додаток.
#   python update_channel.py          — перевірити й, якщо є нові, перезібрати app/
# Працює без ключів: читає публічну RSS-стрічку каналу (15 останніх відео).
import json, os, re, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data", "kanal.json")
CHANNEL_ID = "UCR0o2qgg6ZlyHj1tvbPzZhQ"
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130 Safari/537.36",
     "Accept-Language": "uk,en;q=0.8", "Cookie": "SOCS=CAI; CONSENT=YES+"}

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=30).read().decode("utf-8", "replace")

def details(vid):
    h = get(f"https://www.youtube.com/watch?v={vid}&hl=uk")
    m = re.search(r"ytInitialPlayerResponse\s*=\s*(\{.+?\});(?:var|</script>)", h, re.S)
    j = json.loads(m.group(1))
    v = j.get("videoDetails", {})
    mf = j.get("microformat", {}).get("playerMicroformatRenderer", {})
    sec = int(v.get("lengthSeconds") or 0)
    return {"id": vid, "kind": "short" if sec <= 180 else "video", "title": v.get("title", ""), "sec": sec,
            "date": (mf.get("publishDate") or "")[:10], "desc": v.get("shortDescription", "")}

def unxml(s):
    return (s.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'").replace("&amp;", "&"))

def is_short(vid):
    """YouTube відповідає 200 на /shorts/ID лише для Shorts."""
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k): return None
    try:
        r = urllib.request.build_opener(NoRedirect).open(urllib.request.Request("https://www.youtube.com/shorts/" + vid, headers=H, method="HEAD"), timeout=20)
        return r.status == 200
    except Exception:
        return None

def main():
    data = json.load(open(DATA, encoding="utf-8"))
    by_id = {x["id"]: x for x in data["items"]}
    feed = get(f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}")
    changed = []
    for e in re.findall(r"<entry>(.*?)</entry>", feed, re.S):
        vid = re.search(r"<yt:videoId>([\w-]{11})</yt:videoId>", e).group(1)
        old = by_id.get(vid)
        if old and old.get("sec"):
            continue                      # уже відомо повністю
        item = old or {
            "id": vid,
            "title": unxml(re.search(r"<title>(.*?)</title>", e, re.S).group(1)),
            "date": re.search(r"<published>(\d{4}-\d\d-\d\d)", e).group(1),
            "desc": unxml((re.search(r"<media:description>(.*?)</media:description>", e, re.S) or [None, ""])[1]),
            "sec": 0, "kind": "video",
        }
        try:                              # тривалість — зі сторінки відео
            d = details(vid)
            if d["sec"] == 0:
                continue                  # прем'єра ще не відбулась
            item.update(d)
        except Exception:
            s = is_short(vid)             # сторінка недоступна — хоч би тип
            if s is not None:
                item["kind"] = "short" if s else "video"
                item["sec"] = item.get("sec") or 0
        if not old:
            data["items"].append(item); by_id[vid] = item
        changed.append(item)
    if not changed:
        print("Нових відео немає.")
        return 0
    json.dump(data, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for d in changed:
        print(f"+ {d['date']} {d['kind']:5} {d['sec']:>4}s {d['title']}")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "build_app.py")], check=True)
    return 1

if __name__ == "__main__":
    sys.exit(0 if main() >= 0 else 1)
