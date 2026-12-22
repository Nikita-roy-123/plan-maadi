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

def show(label, x, n=1500): print(label, x[:n].replace("\n", " "))
s, t = get("https://highape.com/bangalore"); x = rsc(t)
k = [m.start() for m in re.finditer(r'"venue_permalink"', x)]; print("ITEMS", len(k))
for i in (k[0], k[7], k[60]): show("ITEM", x[max(0, i - 900):i + 700], 1700)
time.sleep(2)
s, d = get("https://highape.com/bangalore/events/goan-carnival-celebrate-good-times-at-papi-ts6he44wzx"); y = rsc(d)
i = y.find('"start_time"'); show("SLOTS", y[max(0, i - 600):i + 1500], 2200)
i = y.find('"categories"'); show("CATS", y[max(0, i - 300):i + 900], 1300)
i = y.find('"min_price"'); show("PRICE", y[max(0, i - 300):i + 500], 900)
for u in ["https://bangaloreinternationalcentre.org/wp-json/tribe/events/v1/events?per_page=2", "https://bangaloreinternationalcentre.org/wp-json/tribe/events/v1/events?per_page=50&start_date=2026-12-22"]:
    time.sleep(3); s, t = get(u); print("BIC", s, len(t)); show("  ", t, 200)
    try:
        j = json.loads(t); print("  total", j.get("total"), "pages", j.get("total_pages"))
        for e in j["events"][:2]: print("  EV", json.dumps({a: e.get(a) for a in ("title", "url", "start_date", "end_date", "cost", "categories", "venue", "excerpt", "all_day", "tags")})[:1500])
        print("  dates", [(e["title"][:30], e["start_date"][:16]) for e in j["events"]][:20])
    except Exception as e: print("  err", repr(e)[:100])
for u in ["https://luma.com/robots.txt", "https://www.jagrititheatre.com/robots.txt", "https://www.rangashankara.org/robots.txt", "https://map-india.org/robots.txt", "https://www.skillboxes.com/robots.txt", "https://indianmusicexperience.org/robots.txt", "https://bengaluru.sciencegallery.com/robots.txt", "https://www.townscript.com/robots.txt", "https://bangalore.afindia.org/robots.txt", "https://prestigecentreforperformingarts.com/robots.txt"]:
    s, r = get(u); show("ROBOTS " + u + " " + str(s), r, 600); time.sleep(1)
for h in ["indianmusicexperience.org", "map-india.org", "www.jagrititheatre.com", "www.rangashankara.org", "bengaluru.sciencegallery.com", "bangalore.afindia.org", "www.lahelahe.in", "www.attagalatta.com", "sublime.in", "www.prestigecentreforperformingarts.com"]:
    s, r = get("https://" + h + "/wp-json/tribe/events/v1/events?per_page=3"); print("FEED", h, s, len(r), r[:120].replace("\n", " ")); time.sleep(1)
s, t = get("https://luma.com/bengaluru")
for l in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', t, re.S):
    j = json.loads(l); print("LUMA", json.dumps(j.get("itemListElement", [])[:2])[:2200])
