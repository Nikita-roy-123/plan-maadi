import gzip, html, json, re, time, urllib.request, urllib.parse
AGENT = "PlanMaadi/1.0 (+https://nikita-roy-123.github.io/plan-maadi/; checks listings before linking to them)"
def get(u, pause=1.5):
    time.sleep(pause)
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": AGENT, "Accept-Encoding": "gzip"}), timeout=40) as r:
            b = r.read(); b = gzip.decompress(b) if r.headers.get("Content-Encoding") == "gzip" else b
            return r.status, b.decode("utf-8", "replace")
    except Exception as e: return getattr(e, "code", 0), str(e)
def text(h): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<(script|style)[\s\S]*?</\1>|<[^>]+>", " ", h))).strip()
PICK = """abijit-ganguly-live-dec12-2026 arvind-sunder-live-oct11-2026 the-silliest-show-tonight-by-improv-lore masoom-vichar-feb14-2026 akshay-srivastava-live-standup-comedy-bengaluru-dec26-2026 the-narcissist-nov21-2026 vivek-samtani-live-sep7-2025 the-boibhob-show-dec27-2026 powerpoint-roulette-by-improv-lore-may1-2026 underrated-by-sumit-anand-dec19-2026 whimsical-wednesday-with-improv-lore let-your-stories-meet-mine-by-nishant-tanwar-aug29-2026 rupali-tyagi-live-jan9-2027 pratyush-chaubey-live-bengaluru-jan9-2027 rajat-chauhan-live-aug22-2025 the-nation-wants-to-know-by-anuvab-pal-bengaluru-jan16-2027 akaash-singh-generational-triumph-tour-bengaluru-2027 harry-styles-live-experience-ft-the-decembers-dec26-2026 music-and-poetry-open-mic-dec26-2026 naam-sujal-india-tour-bangalore-jan2-2027 saturday-sufi-qawwali-night-ft-mehfil-e-nayab-jan2-2027 bhajan-clubbing-by-the-band-sumiran-bengaluru-edition-jan9-2027 yohani-live-in-concert-jan16-2027 gorillaz-the-mountain-tour-bengaluru-2027 scc-skycinema-crazy-rich-asians-dec26-2026 scc-skycinema-the-hangover-part-1-dec27-2026 ghar-an-open-mic-for-words-by-tape-a-tale-bengaluru-dec27-2026 baa-karavalige-jan1-2027 chess-connect-rapid-feb23-2025 brunch-ka-scene-the-grand-north-indian-food-gathering-jollygunj-whitefield-aug9-2026 beegara-oota-brunch-flavors-of-karnataka-on-banana-leaf-oct25-2026 pardesi-collective-street-food-that-came-a-long-way-nov25-2026 karigar-bazaar-bengaluru-4th-edtion-jan8-2027 japan-habba-2027-jan2-2027 kids-art-party-bengaluru-dec5-2026 pottery-with-kids-bengaluru-dec5-2026 christmas-exclusive-fabelle-chocolate-masterclass-itc-windsor-dec26-2026 dance-fitness-marathon-jan10-2027 magic-sh""".split()
s, h = get("https://ohblr.in/events-in-bengaluru/"); print("=== picks", s, len(h))
for p in PICK:
    i = h.find("district.in/events/" + p)
    if i < 0: print("MISSING", p); continue
    a = h.rfind("<li", 0, i); b = h.rfind("<article", 0, i); a = max(a, b, i - 2500); m = re.search(r'district\.in/events/([^"?&]+)', h[i:i + 300])
    print("OK", m.group(1), "|", text(h[a:i + 40])[-330:])
s, h = get("https://ohblr.in/events-in-bengaluru/") if False else (0, "")
print("=== feeds")
for n, base in (("Shoonya", "https://shoonyaspace.com"), ("Sabha", "https://www.sabhablr.com"), ("Sabha2", "https://sabhablr.in"), ("Atta Galatta", "https://attagalatta.com"), ("Underline", "https://underline.center"), ("Science Gallery", "https://bengaluru.sciencegallery.com"), ("Goethe", "https://www.goethe.de/ins/in/en/sta/ban/ver.html"), ("Japan Habba", "https://www.japanhabba.org"), ("Jagriti", "https://www.jagrititheatre.com"), ("Indian Cartoon Gallery", "https://www.cartoongallery.org"), ("Swissnex", "https://swissnex.org/india/events/")):
    s, r = get(base.split("/ins/")[0].split("/india/")[0] + "/robots.txt", .5); s2, f = get(base + "/wp-json/tribe/events/v1/events?per_page=5", .5) if base.count("/") == 2 else (0, ""); s3, hp = get(base, .5)
    print(n, "| robots", s, re.sub(r"\s+", " ", r)[:230], "| tribe", s2, f[:80].replace("\n", " "), "| home", s3, len(hp), text(hp)[:160])
print("=== map")
for q in ("Bunts Sangha, Vijayanagar, Bengaluru", "St Joseph's Indian High School ground, Vittal Mallya Road, Bengaluru", "National Gallery of Modern Art, Bengaluru", "Suchitra Cinema and Cultural Academy, Banashankari, Bengaluru", "Circular Square, Kanakapura Road, Bengaluru", "The Market Place, Marathahalli, Bengaluru", "Jollygunj, Whitefield, Bengaluru", "Chifa, Marathahalli, Bengaluru", "Four Seasons Hotel, Bellary Road, Bengaluru", "Chamara Vajra, Palace Grounds, Bengaluru", "Tripura Vasini, Palace Grounds, Bengaluru", "Freedom Park, Bengaluru", "Airtel Arena, Bengaluru", "St Francis Xavier's Cathedral, Bengaluru", "Chowdiah Memorial Hall, Bengaluru", "Good Shepherd Auditorium, Bengaluru"):
    s, r = get("https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=in&q=" + urllib.parse.quote(q), 1.6)
    try: j = json.loads(r); print(q, "->", (j[0]["lat"][:8], j[0]["lon"][:8], j[0]["display_name"][:90]) if j else None)
    except Exception as e: print(q, s, r[:80])
