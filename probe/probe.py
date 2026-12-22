import json, re, time, urllib.request, urllib.error, gzip
UA = "PlanMaadi/1.0 (+https://nikita-roy-123.github.io/plan-maadi/; reads public event listings once a day)"
def get(u):
    r = urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Encoding": "gzip", "Accept": "text/html,application/xml,application/json"})
    try:
        with urllib.request.urlopen(r, timeout=40) as f:
            b = f.read(); b = gzip.decompress(b) if f.headers.get("Content-Encoding") == "gzip" else b
            return f.status, f.headers.get("Content-Type"), b.decode("utf-8", "replace")
    except urllib.error.HTTPError as e: return e.code, "", e.read(300).decode("utf-8", "replace")
    except Exception as e: return 0, "", repr(e)
def shape(o, d=0):
    if isinstance(o, dict): return {k: (shape(v, d + 1) if d < 3 else type(v).__name__) for k, v in list(o.items())[:25]}
    if isinstance(o, list): return [len(o), shape(o[0], d + 1) if o and d < 4 else None]
    return type(o).__name__
for u in ["https://highape.com/bangalore", "https://www.district.in/sitemap.xml", "https://www.district.in/events/", "https://bangaloreinternationalcentre.org/events/", "https://bangaloreinternationalcentre.org/wp-json/tribe/events/v1/events?per_page=3", "https://bangaloreinternationalcentre.org/wp-json/", "https://map-india.org/exhibitions-events/", "https://www.jagrititheatre.com/", "https://www.rangashankara.org/", "https://luma.com/bengaluru", "https://highape.com/sitemap.xml"]:
    s, ct, t = get(u)
    ld = re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', t, re.S)
    nd = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
    print("\n###", u, s, ct, len(t), "ld", len(ld), "next", bool(nd), "rsc", t.count("self.__next_f.push"), "links/event", len(set(re.findall(r'href="([^"]*(?:/event/|/events/)[^"]+)"', t))))
    for x in ld[:3]:
        try: print("  LD", json.dumps(shape(json.loads(x)))[:700])
        except Exception as e: print("  LD err", e, x[:150])
    if nd:
        try: print("  ND", json.dumps(shape(json.loads(nd.group(1))))[:1500])
        except Exception as e: print("  ND err", e)
    if s != 200 or len(t) < 3000 or "xml" in (ct or ""): print("  BODY", t[:900].replace("\n", " "))
    time.sleep(2)
