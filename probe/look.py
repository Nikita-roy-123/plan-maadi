import gzip, html, json, re, time, urllib.request, urllib.parse
AGENT = "PlanMaadi/1.0 (+https://nikita-roy-123.github.io/plan-maadi/; reads public event listings once a day)"
def get(u, pause=2.5):
    time.sleep(pause)
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": AGENT, "Accept-Encoding": "gzip"}), timeout=40) as r:
            b = r.read(); b = gzip.decompress(b) if r.headers.get("Content-Encoding") == "gzip" else b
            return r.status, b.decode("utf-8", "replace")
    except Exception as e: return getattr(e, "code", 0), str(e)
def text(h): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<(script|style)[\s\S]*?</\1>|<[^>]+>", " ", h))).strip()
print("=== explocity")
s, h = get("https://bangalore.explocity.com/things-to-do-in-bangalore/"); print(s, len(h))
links = sorted(set(re.findall(r'href="([^"]+)"', h)))
print("policy links:", [l for l in links if re.search(r"term|policy|privacy|copyright|about|disclaimer|contact", l, re.I)][:12])
ev = [l for l in links if "/events-in-bangalore/" in l]; print(len(ev), "event links"); print("\n".join(ev))
i = h.find("paduka-kiriti"); print("RAW:", re.sub(r"\s+", " ", h[max(0, i - 900):i + 1500]))
print("FOOTER:", text(h)[-700:])
if ev:
    u = [l for l in ev if "shikari" in l] or ev[:1]; u = urllib.parse.urljoin("https://bangalore.explocity.com/", u[0])
    s, d = get(u); print("EVENT", u, s, len(d)); print("JSONLD:", re.findall(r'<script type="application/ld\+json">([\s\S]*?)</script>', d)[:2]); print("TEXT:", text(d)[:1800])
for l in [l for l in links if re.search(r"term|disclaimer|copyright", l, re.I)][:2]:
    s, d = get(urllib.parse.urljoin("https://bangalore.explocity.com/", l)); t = text(d); print("TERMS", l, s, len(t)); 
    for m in re.finditer(r"[^.]*\b(scrap|robot|spider|crawl|automat|reproduc|republish|copyright|commercial)[^.]*\.", t, re.I): print(" -", m.group(0).strip()[:420])
for g in ("terms", "terms-of-use", "terms-and-conditions", "privacy-policy"):
    s, d = get("https://bangalore.explocity.com/" + g + "/"); print(g, s, text(d)[:120])
print("=== ohblr")
s, r = get("https://ohblr.in/robots.txt"); print(s, r[:900])
s, h = get("https://ohblr.in/"); L = sorted(set(re.findall(r'href="([^"]+)"', h))); print(s, [l for l in L if re.search(r"term|policy|about|disclaimer", l, re.I)][:10])
