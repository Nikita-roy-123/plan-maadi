"""Turn the collected listings into events.json, the file the site reads.

    python3 updater/build.py            # writes events.json
    python3 updater/build.py --check    # shows what would change, writes nothing

It reads updater/cache/ (made by collect.py), updater/extra.json (listings added by hand) and updater/venues.json
(what we already know about each venue). Everything else in events.json (metro, food spots, the road table, highlights)
is carried over untouched. The labelling rules are the word lists below; the format is explained in DATA.md.
"""
import html
import json
import math
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).parent
SITE = HERE.parent
IST = timezone(timedelta(hours=5, minutes=30))
TODAY = datetime.now(IST).date()
DAYS_AHEAD = 35                    # how far ahead visitors can plan
CENTRE = (12.9757, 77.6055)
CITY_KM = 30                       # further out than this is a trip, not a plan for the day
TOO_DEAR = 15000                   # rupees: helicopter rides and conference passes, not a day out
SAFE_SHARE = 0.35                  # refuse to publish if the listings shrink below this share of yesterday's

# ---------- Reading a listing: what kind of thing it is. The first rule that matches the title wins, then the tags.
KIND_BY_TITLE = [
    ("games", r"werewolf|\bbotc\b|clocktower|\bmafia\b|board ?game|game evening|trivia|quiz|play arena|escape room"),
    ("workshop", r"workshop|masterclass|pottery|kintsugi|painting|sip & |\bDIY\b|carving|lamp making|stitch|crochet|healing|sound bath|meditation|\byoga\b"),
    ("comedy", r"stand[- ]?up|comedy|\bimprov\b"),
    ("social", r"strangers|founders|women unplugged|\b(zindagi|sharing|talking|book) circle|get ?together|gathering|mixer|speed dating|singles"),
    ("food", r"brunch|\bbeer.? festival|decem.beer|tasting|supper|\bthali\b|high tea|dinner|\bfeast\b|cake"),
    ("music", r"live band|jamming|unplugged|karaoke|\bsufi\b|qawwali|live music|drummer live|acoustic|in concert|akashavani"),
    ("adventure", r"paramotor|para motor|helicopter|horse ride|zipline|skydiv|hot air balloon"),
    ("theatre", r"\bplay\b(?! arena)|theatre|drama\b"),
    ("market", r"flea|bazaar|market\b|exhibition|\bexpo\b"),
    ("sports", r"marathon|\brun\b|tournament|cricket|football|badminton|pickleball|cyclothon"),
    ("party", r"\bparty\b|\bbash\b|\bDJ\b|\bNYE\b|new year'?s? eve"),
]
KIND_BY_TAG = [
    ("party", {"dj night", "dance floor", "commercial", "bollywood night", "ladies night", "edm", "new years eve 2027", "club"}),
    ("workshop", {"workshops & classes", "workshop"}),
    ("games", {"games", "game zones", "arcades"}),
    ("music", {"live jamming", "live performance", "band performance", "karaoke night"}),
    ("adventure", {"adventure", "outdoor adventure"}),
    ("social", {"social wellness", "leadership"}),
    ("food", {"food & drinks"}),
]
# Who each kind of outing suits, and how long it usually takes (hours) when the listing doesn't say.
SUITS = {
    "party": ["friends", "night", "alc"], "music": ["friends", "date"], "comedy": ["friends", "date", "solo"],
    "workshop": ["friends", "date", "solo"], "food": ["friends", "date", "family"], "games": ["friends", "solo", "social"],
    "social": ["solo", "social"], "adventure": ["friends", "date", "outdoor"], "theatre": ["date", "friends", "family", "elders"],
    "performance": ["date", "family", "elders", "solo"], "culture": ["solo", "friends", "elders", "family"],
    "film": ["date", "friends", "solo"], "market": ["family", "friends", "elders"], "sports": ["friends", "solo"],
}
USUAL_HOURS = defaultdict(lambda: 2, party=4, music=3, adventure=3, comedy=1.5, culture=1.5)
BAR = re.compile(r"\b(pub|bar|brew\w*|bier\w*|beer|taproom|nightclub|cocktail|lounge)\b", re.I)

# How a source is named in the footer.
SOURCES = {"BIC": "Bangalore International Centre", "MAP": "the Museum of Art & Photography", "the organiser": "organisers’ own sites"}

# ---------- What to leave out.
TRIP_TAGS = {"tour", "travel", "trek", "trek & camping", "experiential stay", "room stay", "day outing"}
TRIP_TITLE = re.compile(r"\btrek\b|day trip|tour package|road trip|\bcamp\b(?! ?fire)", re.I)
ONLINE = re.compile(r"\bonline\b|webinar|zoom", re.I)

# ---------- Tidying names.
TYPOS = {"Celebartion": "Celebration", "Kormangala": "Koramangala", "Kormangla": "Koramangala", "Indranagar": "Indiranagar",
         "Seaon": "Season", "Para motor": "Paramotor", "Decem’Beer’": "Decem’beer", "BOTC": "Blood on the Clocktower"}
VENUES = {
    "HOD - House Of Dopamine Brewery LLP": "House of Dopamine (HOD)", "Cubora - A luxury nightclub experience": "Cubora",
    "Mushroom Studio - Learn, Connect & Grow": "Mushroom Studio", "HYP3 - Nightclub": "HYP3", "PLaY Arena": "Play Arena",
    "GULP - Pub | Bar | Restaurant": "Gulp Pub & Bar", "RISM THE LUXURY CLUB": "RISM", "MONK'S BLR": "Monk's BLR",
    "ICB INDIAN CRAFT BREWERY": "ICB – Indian Craft Brewery", "BLAH BLA X": "Blah Bla X, Phoenix Mall of Asia",
    "GToxe (The Premium Rooftop Vibe)": "GToxe rooftop", "Pallet By ABV  - Artisnal Bier Village": "Pallet by ABV",
    "Lemon Tree Suites ,Whitefield, Bengaluru": "Lemon Tree Suites, Whitefield", "BLURRED": "Blurred", "GNOME": "Gnome",
    "House Of Commons": "House of Commons", "Nativity - Bar and Native Plates": "Nativity", "PAPI The Cocktail Club": "Papi Cocktail Club",
    "URU (Kaavu) - Whitefield": "URU, Whitefield", "URU - Whitefield": "URU, Whitefield", "URU - JP Nagar": "URU, JP Nagar",
    "The Templ Park – Restaurant & Pub, Nagarbhavi": "The Templ Park", "Night Volt Pub & Resto Bar - Koramangala": "Night Volt Pub",
    "Hotel Leroy Grand, Yeshwanthpur, Bengaluru": "Hotel Leroy Grand", "Finn - The Luxury Club": "Finn", "Queen - The Club": "Queen",
    "Happy Brew - Bar & Kitchen": "Happy Brew", "Deck of Brews- Brewery & Kitchen": "Deck of Brews", "FlyKanto": "FlyKanto",
}
AREAS = {
    "hsr layout": "HSR Layout", "j p nagar": "JP Nagar", "indira nagar": "Indiranagar", "yeswanthpur": "Yeshwantpur",
    "yeshwanthpur": "Yeshwantpur", "nagavara": "Nagawara", "shanthala nagar": "Church Street", "ashok nagar": "Ashok Nagar",
    "vittal mallya rd": "Vittal Mallya Road", "rajaji nagar": "Rajajinagar", "sarjapur main rd": "Sarjapur Road",
    "sarjapur outer ring road": "Sarjapur Road", "sarjapur": "Sarjapur Road", "sarjapura": "Sarjapur", "doddakannelli": "Sarjapur Road",
    "valliyamma layout": "Sarjapur Road", "glass factory layout": "Electronic City", "kaverappa layout": "Kadubeesanahalli",
    "hobli": "Kadubeesanahalli", "bilekahalli": "Bannerghatta Road", "c v raman nagar": "CV Raman Nagar", "bennigana halli": "KR Puram",
    "near international airport": "Airport Road", "yelahanka new town": "Yelahanka", "yelahanka post": "Jakkur", "mg road": "MG Road",
    "hennur gardens": "Hennur", "btm layout": "BTM Layout", "rt nagar": "RT Nagar", "ub city": "UB City", "brookefield": "Brookefield",
}


def key(text):
    """A name reduced to its letters and digits, for comparing."""
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower().replace("&", " and ")
    return " ".join(w for w in re.findall(r"[a-z0-9]+", text) if w not in ("the", "bengaluru", "bangalore", "and"))


def slug(text):
    return "-".join(re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()))[:80]


def km(a, b):
    x = math.radians(b[1] - a[1]) * math.cos(math.radians((a[0] + b[0]) / 2))
    return 6371 * math.hypot(x, math.radians(b[0] - a[0]))


def side(ll):
    """Which side of the city a point is on, as in the rest of the data: C, N, E, SE, S or W."""
    if not ll:
        return "X"
    if km(CENTRE, ll) < 3.5:
        return "C"
    angle = math.degrees(math.atan2(ll[0] - CENTRE[0], ll[1] - CENTRE[1])) % 360   # 0 = east, 90 = north
    return "E" if angle < 40 or angle >= 335 else "N" if angle < 135 else "W" if angle < 225 else "S" if angle < 290 else "SE"


def clock(moment):
    return moment.strftime("%I:%M %p").lstrip("0")


def span(start, end):
    """7:00 – 9:30 PM, or 8:00 PM – 1:00 AM."""
    a, b = clock(start), clock(end)
    return f"{a[:-3]} – {b}" if a[-2:] == b[-2:] and end - start < timedelta(hours=12) else f"{a} – {b}"


def slot(hour):
    return "early" if hour < 9 else "day" if hour < 17 else "eve" if hour < 21 else "night"


class Venues:
    """What we know about each venue: area, position, and facts such as parking or step-free access."""

    def __init__(self, known, road_points):
        self.known = {key(name): facts for name, facts in known.items()}
        self.road_points = road_points
        sides = defaultdict(Counter)
        for facts in known.values():
            sides[facts["area"]][facts["z"]] += 1
        self.sides = {area: count.most_common(1)[0][0] for area, count in sides.items()}

    def side(self, area, ll):
        known = self.sides.get(area, "X")
        return known if known != "X" else side(ll)

    def find(self, name, ll):
        facts = self.known.get(key(name))
        return facts if facts and (not ll or not facts.get("ll") or km(ll, facts["ll"]) < 3) else None

    def place(self, ll):
        """The same spot as a point in the road table if there's one within 120 m, so real road distances apply."""
        near = min(self.road_points, key=lambda p: km(p, ll), default=None)
        return near if near and km(near, ll) <= 0.12 else [round(ll[0], 5), round(ll[1], 5)]


def tidy_title(title, venue, area):
    title = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d]", "", html.unescape(title))
    for wrong, right in TYPOS.items():
        title = title.replace(wrong, right)
    title = re.sub(r"\s+", " ", title).strip(" |,-–")
    parts, shown = [p.strip(" ,") for p in title.split(" | ")], set(key(f"{venue} {area}").split())
    # "Tempo Tuesday at HOD Club | Koramangala": the venue and area are shown separately.
    while len(parts) > 1 and set(key(parts[-1]).split()) <= shown:
        parts.pop()
    title = " | ".join(parts)
    letters = [c for c in title if c.isalpha()]
    if len(letters) > 8 and sum(c.isupper() for c in letters) > 0.7 * len(letters):
        title = re.sub(r"[A-Za-z’']+", lambda m: m.group(0) if len(m.group(0)) < 4 else m.group(0).capitalize(), title)
    return title


def tidy_area(locality, venue):
    if key(locality) == "marathahalli between royal oak shell petrol bunk":
        return "Marathahalli"
    plain = re.sub(r"[-.\s]+", " ", locality or "").strip(" ,")
    return AREAS.get(plain.lower(), plain[:1].upper() + plain[1:]) or venue


def kind_of(title, tags):
    for kind, words in KIND_BY_TITLE:
        if re.search(words, title, re.I):
            return kind
    tags = {t.strip().lower() for t in tags}
    return next((kind for kind, wanted in KIND_BY_TAG if tags & wanted), "social")


def when(slots, kind, title):
    """Group a listing's dates by their time of day. Yields (dates, time text, hours, slots of the day, warning)."""
    by_day = defaultdict(list)
    for start, end in slots:
        by_day[start[:10]].append((datetime.fromisoformat(start), datetime.fromisoformat(end)))
    groups = defaultdict(list)
    for day, shows in by_day.items():
        groups[tuple((s.time(), e - s) for s, e in sorted(shows))].append(day)
    usual, at_night = USUAL_HOURS[kind], re.search(r"\bnights?\b|midnight|\bparty\b|jashn", title, re.I)
    for days in groups.values():
        shows = sorted(by_day[days[0]])
        (start, end), last = shows[-1] if len(shows) == 2 else shows[0], max(e for _, e in shows)
        hours, begin = (end - start).total_seconds() / 3600, start.hour + start.minute / 60
        if hours > 14 and begin >= 14:
            continue                                                  # check-in to check-out: a stay, not an outing
        if at_night and begin < 15 and (hours >= 10 or begin < 11 or kind == "party"):
            # A club night at 8 am: the organiser has mixed up am and pm. Don't pass it on, and don't guess an hour.
            midnight = "midnight" in title.lower()
            yield days, "Late night" if midnight else "Evening", usual, ["night"] if midnight else ["eve", "night"], \
                "The time on the listing looks like a slip, so check it before you go"
        elif len(shows) > 2:
            order = ["early", "day", "eve", "night"]
            yield days, f"{span(start, last)}, several slots", round(min(hours, usual), 2), sorted({slot(s.hour) for s, _ in shows}, key=order.index), ""
        else:
            # Drop-in nights run for hours, and nobody stays for all of it. New Year's Eve has to reach midnight.
            stay = min(hours, 4.5) if days[0].endswith("12-31") else min(hours, usual) if hours > 4 or kind == "party" else hours
            also = f", also {clock(shows[0][0])}" if len(shows) == 2 else ""
            yield days, span(start, end) + also, round(max(stay, 0.75), 2), [slot(start.hour)], ""


def from_highape(cache, venues, first, last):
    skipped, out = Counter(), []
    for name, item in cache["events"].items():
        tags = {t.strip().lower() for t in item.get("tags", [])}
        ll = [float(item["lat"]), float(item["lng"])] if item.get("lat") and item.get("lng") else None
        venue = VENUES.get(item["venue"], html.unescape(item["venue"] or "").strip())
        known = venues.find(venue, ll)
        ll = ll or (known or {}).get("ll")
        if ONLINE.search(f"{item['locality']} {item['venue']}"):
            skipped["online"] += 1
            continue
        if not ll or km(CENTRE, ll) > CITY_KM or tags & TRIP_TAGS and not tags & {"new years eve 2027"} and "adventure" not in tags \
                or TRIP_TITLE.search(item["title"]):
            skipped["out of town"] += 1
            continue
        price, label = item.get("min_price"), (item.get("price") or "").lower()
        if price is None:
            # "Free" with no guest list only means the organiser hasn't put a price on the listing.
            price = (0 if "guestlist" in tags else None) if label == "free" else int(re.sub(r"\D", "", label) or 0) if label else None
        if price and price > TOO_DEAR:
            skipped["far too dear"] += 1
            continue
        area = known["area"] if known else tidy_area(item["locality"], venue)
        title = tidy_title(item["title"], venue, area)
        kind = kind_of(title, tags)
        nightlife = tags & {"dj night", "dance floor", "ladies night", "club"}
        if nightlife and kind == "social" or kind == "food" and "guestlist" in tags:
            kind = "party"
        slots = [s for s in item.get("slots", []) if first <= s[0][:10] <= last]
        if not slots:
            skipped["no date in range"] += 1
            continue

        facts = {**{k: "u" for k in ("sm", "pe", "ki", "wc", "lo", "pk")}, **(known or {}).get("x", {})}
        if "parking available" in tags:
            facts["pk"] = "y"
        if "kids allowed" in tags:
            facts["ki"] = "y"
        suits = list(SUITS[kind])
        if tags & {"open air venue", "rooftop"} or re.search(r"open.?(air|sky)|rooftop|poolside", title, re.I):
            suits.append("outdoor")
        if kind in ("music", "food") and (nightlife or BAR.search(f"{item['venue']} {title}")):
            suits.append("alc")
            if facts["ki"] != "y" and "family" in suits:
                suits.remove("family")
        if "kids allowed" in tags and kind != "party":
            suits += ["family", "kids"]
        note = []
        if kind == "workshop" and not re.search(r"workshop|class|healing", title, re.I):
            note.append("Hands-on workshop")
        if "unlimited food & drinks" in tags and price:
            note.append("Food and drinks packages")
        if price == 0:
            note.append("Free entry on the guest list" if "guestlist" in tags else "Some tickets are free")

        groups = list(when(slots, kind, title))
        if not groups:
            skipped["overnight stay"] += 1
        for number, (days, time, hours, parts, warning) in enumerate(groups):
            late = kind in ("party", "music", "games") and (parts[-1] == "night" or kind != "games" and "eve" in parts)
            weekly = re.search(r"\b(mon|tues|wednes|thurs|fri|satur|sun)day\b", title, re.I) and len(days) > 1
            out.append({
                "t": title, "dates": sorted(days), "time": time, "venue": venue, "area": area, "z": venues.side(area, ll), "cat": kind,
                "p": price, "tags": list(dict.fromkeys(suits + ["night"] * late)), "src": "HighApe", "u": item["url"],
                "note": ". ".join(note + [warning] * bool(warning)), "rec": bool(weekly) or len({s[0][:10] for s in item["slots"]}) >= 4,
                "ll": venues.place(ll), "id": name + (f"-{number + 1}" if number else ""), "s": parts, "h": hours, "d": 0, "x": facts,
                "pop": round(item["views"] / 10) if isinstance(item.get("views"), int) else 0, **festival(tags, title, days),
            })
    return out, skipped


def festival(tags, title, days):
    """Christmas and New Year's Eve listings join that festival's section on the site."""
    year = int(min(days)[:4])
    if ("christmas" in tags or re.search(r"christmas|x-?mas\b|santa", title, re.I)) and any(d[5:] in ("12-24", "12-25") for d in days):
        return {"festival": f"christmas-{year}"}
    if any(d[5:] == "12-31" for d in days) and (any(t.startswith("new years eve") for t in tags) or re.search(r"new ?year|\bnye\b|20\d\d|countdown", title, re.I)):
        return {"festival": f"new-years-eve-{year}"}
    return {}


BIC_KINDS = [("film", "film"), ("music", "music"), ("dance", "performance"), ("theatre", "theatre"), ("performing arts", "performance")]


def from_bic(cache, venues, first, last):
    out, name = [], "Bangalore International Centre"
    known = venues.find(name, None)
    for item in cache["events"]:
        start, end = datetime.fromisoformat(item["start"]), datetime.fromisoformat(item["end"])
        days = [str(start.date() + timedelta(n)) for n in range((end.date() - start.date()).days + 1)]
        days = [d for d in days if first <= d <= last]
        if not days or item.get("venue") and "international centre" not in item["venue"].lower():
            continue
        kinds = " ".join(item["kinds"]).lower()
        kind = next((k for word, k in BIC_KINDS if word in kinds), "culture")
        open_all_day = len(days) > 1 or (end - start) > timedelta(hours=5)
        closing = end if not open_all_day else datetime.combine(start.date(), end.time())
        what = ", ".join(html.unescape(k) for k in item["kinds"][:3]).capitalize()
        out.append({
            "t": tidy_title(item["title"], name, known["area"]), "dates": days, "time": span(start, closing), "venue": name,
            "area": known["area"], "z": known["z"], "cat": kind, "p": int(re.sub(r"\D", "", item["cost"]) or 0),
            "tags": ["date", "friends", "family", "elders", "solo"], "src": "BIC", "u": item["url"], "note": what, "rec": False,
            "ll": known["ll"], "id": "bic-" + slug(item["title"]), "h": 1.5 if open_all_day else round((end - start).total_seconds() / 3600, 2),
            "s": ["day", "eve"] if open_all_day else [slot(start.hour)], "d": 0, "x": known["x"],
        })
    return out


def from_hand(extra, venues, first, last):
    """Listings added by hand in extra.json. Only the basics are needed there; the rest is worked out here."""
    out = []
    for item in extra["events"]:
        days = item.get("dates") or [str(date.fromisoformat(item["from"]) + timedelta(n)) for n in
                                     range((date.fromisoformat(item["to"]) - date.fromisoformat(item["from"])).days + 1)]
        days = [d for d in days if first <= d <= last and date.fromisoformat(d).isoweekday() % 7 not in item.get("closed", [])]
        if not days:
            continue
        known = venues.find(item["venue"], item.get("ll")) or {}
        ll = venues.place(item.get("ll") or known["ll"])
        times = [datetime.strptime(t.strip(), "%I:%M %p") for t in re.findall(r"\d{1,2}:\d\d [AP]M", item["time"])]
        hours = item.get("h") or USUAL_HOURS[item["cat"]]
        open_all_day = len(times) > 1 and (times[1] - times[0]) > timedelta(hours=4)
        out.append({
            "t": item["t"], "dates": days, "time": item["time"], "venue": item["venue"], "area": item.get("area") or known.get("area", ""),
            "z": venues.side(item.get("area") or known.get("area", ""), ll), "cat": item["cat"], "p": item.get("p"), "tags": item.get("tags") or list(SUITS[item["cat"]]), "src": item["src"],
            "u": item["u"], "note": item.get("note", ""), "rec": len(days) > 6 if "rec" not in item else item["rec"], "ll": ll,
            "id": slug(item["t"]), "h": hours, "s": ["day", "eve"] if open_all_day else [slot(times[0].hour)] if times else ["day", "eve"],
            "d": 0, "x": {**{k: "u" for k in ("sm", "pe", "ki", "wc", "lo", "pk")}, **known.get("x", {}), **item.get("x", {})},
            **({"pop": item["pop"]} if "pop" in item else {}), **({"festival": item["festival"]} if "festival" in item else {}),
        })
    return out


def without_repeats(events):
    """The same thing listed twice (same venue, same day, nearly the same name) is shown once."""
    kept, seen = [], {}
    for e in sorted(events, key=lambda e: -e.get("pop", 0)):
        words = frozenset(key(e["t"]).split())
        twins = seen.setdefault((key(e["venue"]), e["area"], e["time"], e["dates"][0]), [])
        if any(len(words & w) >= 0.8 * max(1, min(len(words), len(w))) and len(words ^ w) <= 2 for w in twins):
            continue
        twins.append(words)
        kept.append(e)
    ids = Counter()
    for e in kept:
        ids[e["id"]] += 1
        if ids[e["id"]] > 1:
            e["id"] += f"-{ids[e['id']]}"
    return sorted(kept, key=lambda e: (e["dates"][0], e["cat"], e["t"]))


def check(events, first, last):
    """Stop rather than publish something broken."""
    problems = []
    for e in events:
        if not (e["t"] and e["u"].startswith("https://") and e["dates"] and e["s"] and e["h"] > 0):
            problems.append(f"incomplete: {e['t']}")
        if e["dates"] != sorted(set(e["dates"])) or e["dates"][0] < first or e["dates"][-1] > last:
            problems.append(f"dates out of range: {e['t']}")
        if e["cat"] not in SUITS or e["ll"] and km(CENTRE, e["ll"]) > CITY_KM + 5:
            problems.append(f"wrong kind or place: {e['t']}")
    if len({e["id"] for e in events}) != len(events):
        problems.append("two listings share an id")
    return problems


def write(data, path):
    """One listing per line, so each day's changes are easy to read on GitHub."""
    def compact(value):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    lines = [f'"{k}":{compact(v)}' for k, v in data.items() if k != "events"]
    lines.insert(3, '"events":[\n' + ",\n".join(compact(e) for e in data["events"]) + "\n]")
    path.write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf-8")


def main():
    site = json.loads((SITE / "events.json").read_text(encoding="utf-8"))
    read = lambda name: json.loads((HERE / name).read_text(encoding="utf-8"))
    venues = Venues(read("venues.json"), site["roads"]["pts"])
    first, last = str(TODAY), str(TODAY + timedelta(days=DAYS_AHEAD - 1))
    highape, skipped = from_highape(read("cache/highape.json"), venues, first, last)
    bic = from_bic(read("cache/bic.json"), venues, first, last)
    hand = from_hand(read("extra.json"), venues, first, last)
    events = without_repeats(highape + bic + hand)

    before = [e for e in site["events"] if e["dates"][-1] >= first]
    print(f"HighApe {len(highape)}, BIC {len(bic)}, added by hand {len(hand)}: {len(events)} listings from {first} to {last}")
    print("Left out:", dict(skipped))
    if len(hand) < 10:
        print("::notice::Few hand-added listings are left. Top up updater/extra.json.")
    print("By kind:", dict(Counter(e["cat"] for e in events).most_common()))
    problems = check(events, first, last)
    if len(events) < SAFE_SHARE * len(before):
        problems.append(f"only {len(events)} listings, down from {len(before)}")
    if problems:
        sys.exit("Not published:\n  " + "\n  ".join(problems[:20]))

    named = [SOURCES.get(s, s) for s, _ in Counter(e["src"] for e in events).most_common()]
    named.sort(key=lambda s: s not in ("HighApe", SOURCES["BIC"]))       # the two read every day come first
    site.update(updated=first, window=[first, last], sources=named, events=events)
    head = {k: site[k] for k in ("updated", "window", "sources", "events")}
    if "--check" not in sys.argv:
        write({**head, **{k: v for k, v in site.items() if k not in head}}, SITE / "events.json")
        print("events.json is up to date.")


if __name__ == "__main__":
    main()
