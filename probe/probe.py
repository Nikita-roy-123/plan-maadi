import json, re, time, urllib.request, urllib.error, gzip, collections
UA = "PlanMaadi/1.0 (+https://nikita-roy-123.github.io/plan-maadi/; reads public event listings once a day)"
def get(u):
    r = urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Encoding": "gzip", "Accept": "text/html,application/xml,application/json"})
    try:
        with urllib.request.urlopen(r, timeout=40) as f:
            b = f.read(); b = gzip.decompress(b) if f.headers.get("Content-Encoding") == "gzip" else b
            return f.status, b.decode("utf-8", "replace")
    except urllib.error.HTTPError as e: return e.code, ""
    except Exception as e: return 0, repr(e)
def rsc(t):
    out = ""
    for m in re.finditer(r'self\.__next_f\.push\((\[.*?\])\)</script>', t, re.S):
        try: a = json.loads(m.group(1)); out += a[1] if len(a) > 1 and isinstance(a[1], str) else ""
        except Exception as e: print("push err", e)
    return out
s, t = get("https://highape.com/bangalore"); x = rsc(t); print("HIGHAPE rsc", len(x))
i = x.find("panache-2027"); print("AROUND", x[max(0, i - 1500):i + 2500].replace("\n", " "))
print("KEYS", collections.Counter(re.findall(r'"([A-Za-z_]+)":', x)).most_common(70))
time.sleep(2)
urls = re.findall(r'https://highape\.com/bangalore/events/[a-z0-9-]+', t); urls = list(dict.fromkeys(urls)); print("URLS", len(urls), urls[:3])
for u in [urls[4], urls[7]]:
    s, d = get(u); print("\nDETAIL", u, s, len(d))
    for l in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', d, re.S): print("  LD", l[:1800].replace("\n", " "))
    y = rsc(d); print("  KEYS", collections.Counter(re.findall(r'"([A-Za-z_]+)":', y)).most_common(80)); time.sleep(3)
s, t = get("https://bangaloreinternationalcentre.org/wp-json/tribe/events/v1/events?per_page=2")
for e in json.loads(t)["events"]: e["description"] = (e.get("description") or "")[:200]; e.pop("image", None); print("BIC", json.dumps(e)[:1800])
print("BIC total", {k: v for k, v in json.loads(t).items() if k != "events"})
for u in ["https://luma.com/robots.txt", "https://www.jagrititheatre.com/robots.txt", "https://www.rangashankara.org/robots.txt", "https://map-india.org/robots.txt", "https://www.skillboxes.com/robots.txt", "https://indianmusicexperience.org/robots.txt", "https://bengaluru.sciencegallery.com/robots.txt", "https://www.townscript.com/robots.txt"]:
    s, r = get(u); print("\nROBOTS", u, s, r[:700].replace("\n", " | ")); time.sleep(1)
s, t = get("https://luma.com/bengaluru")
for l in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', t, re.S):
    j = json.loads(l); print("LUMA", json.dumps(j.get("itemListElement", [])[:2])[:2500])
