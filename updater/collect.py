"""Collect current Bengaluru listings into updater/cache/. Standard library only.

    python3 updater/collect.py

Reads only what each site allows a reader like this to read:
  HighApe   its Bengaluru page, once a day, plus the page of any listing that is new or due a re-check
  BIC       the Bangalore International Centre's own events feed, once a day
If a site refuses, we don't try again until the next day, and the last good copy stays in use.
"""
import gzip
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

CACHE = Path(__file__).parent / "cache"
IST = timezone(timedelta(hours=5, minutes=30))
TODAY = datetime.now(IST).date()
AGENT = "PlanMaadi/1.0 (+https://nikita-roy-123.github.io/plan-maadi/; reads public event listings once a day)"
PAUSE = 2.5            # seconds between requests to one site
RECHECK_DAYS = 6       # look at a listing's own page again after this long
MAX_PAGES = 330        # listing pages per run
MAX_MINUTES = 25


def get(url):
    """The page's text, or None if the site refuses or doesn't answer."""
    request = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(request, timeout=40) as reply:
            body = reply.read()
            if reply.headers.get("Content-Encoding") == "gzip":
                body = gzip.decompress(body)
            return body.decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError, OSError) as problem:
        print("  no answer:", url, getattr(problem, "code", problem))
        return None


def page_data(html):
    """The data a HighApe page carries for its own scripts, as one long string."""
    parts = []
    for chunk in re.finditer(r"self\.__next_f\.push\((\[.*?\])\)</script>", html, re.S):
        try:
            value = json.loads(chunk.group(1))
        except ValueError:
            continue
        if len(value) > 1 and isinstance(value[1], str):
            parts.append(value[1])
    return "".join(parts)


def value_after(text, key, start=0):
    """The JSON value that follows "key": in the text, or None."""
    at = text.find(f'"{key}":', start)
    if at < 0:
        return None
    try:
        return json.JSONDecoder().raw_decode(text, at + len(key) + 3)[0]
    except ValueError:
        return None


def known(value):
    return None if value in ("$undefined", "", None) else value


def highape():
    path = CACHE / "highape.json"
    cache = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"events": {}}
    html = get("https://highape.com/bangalore")
    if not html:
        return False
    text = page_data(html)
    listing = value_after(text, "initialListing") or {}
    items = listing.get("events") or []
    print("HighApe lists", len(items), "events")
    if len(items) < 60:
        print("  that's too few to trust, so the last good copy stays")
        return False
    old, new, pages, began = cache["events"], {}, 0, time.time()
    for item in items:
        slug = item["href"].rsplit("/", 1)[-1]
        fresh = {
            "title": item["title"], "url": "https://highape.com" + item["href"], "venue": known(item.get("venue")),
            "locality": known(item.get("locality")), "price": known(item.get("priceLabel")), "start": item.get("start"),
            "days": item.get("noDays"), "times": item.get("noTs"), "views": item.get("views") or 0,
            "lat": item.get("lat"), "lng": item.get("lng"),
        }
        before = old.get(slug, {})
        due = (not before.get("checked") or (TODAY - date.fromisoformat(before["checked"])).days >= RECHECK_DAYS
               or any(before.get(k) != fresh[k] for k in ("price", "venue"))
               or (before.get("days") or 0) < (fresh["days"] or 0)
               or not any(s[:10] >= str(TODAY) for s, _ in before.get("slots", [])))
        entry = {**{k: before[k] for k in ("slots", "tags", "min_price", "checked") if k in before}, **fresh}
        if due and pages < MAX_PAGES and time.time() - began < MAX_MINUTES * 60:
            time.sleep(PAUSE)
            pages += 1
            own = get(fresh["url"])
            if own:
                detail = page_data(own)
                slots = (value_after(detail, "timeslots") or {}).get("slots") or []
                entry["slots"] = sorted([s["start_time"][:16], s["end_time"][:16]] for s in slots)
                at = detail.find('"timeslots":')
                entry["tags"] = [t["name"] for t in (value_after(detail, "tags", max(at, 0)) or []) if isinstance(t, dict)]
                price = value_after(detail, "min_price")
                entry["min_price"] = price if isinstance(price, (int, float)) else None
                entry["checked"] = str(TODAY)
        new[slug] = entry
    print("  read", pages, "listing pages;", sum(1 for e in new.values() if e.get("slots")), "of", len(new), "have their dates")
    path.write_text(json.dumps({"collected": str(TODAY), "events": new}, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    return True


def bic():
    path = CACHE / "bic.json"
    body = get(f"https://bangaloreinternationalcentre.org/wp-json/tribe/events/v1/events?per_page=50&start_date={TODAY}")
    try:
        found = json.loads(body)["events"]
    except (TypeError, ValueError, KeyError):
        print("BIC's feed didn't answer, so the last good copy stays")
        return False
    events = [{"title": e["title"], "url": e["url"], "start": e["start_date"][:16], "end": e["end_date"][:16],
               "cost": e.get("cost") or "", "kinds": [c["name"] for c in e.get("categories") or []],
               "venue": (e.get("venue") or {}).get("venue") if isinstance(e.get("venue"), dict) else None} for e in found]
    print("BIC lists", len(events), "events")
    path.write_text(json.dumps({"collected": str(TODAY), "events": events}, ensure_ascii=False, indent=0), encoding="utf-8")
    return True


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True)
    read_today = highape()
    bic()
    if not read_today:
        sys.exit("HighApe couldn't be read today, so its last good copy is still in use.")
