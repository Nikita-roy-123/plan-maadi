# Plan Maadi: a day out in Bengaluru, planned for you

<a href="https://nikita-roy-123.github.io/plan-maadi/"><img src="og-image.png" width="600" alt="Plan Maadi: your day out, planned around what's actually on in the city"></a>

**Live site:** https://nikita-roy-123.github.io/plan-maadi/

Say who's coming, what you feel like, when you're free and what you want to spend. Plan Maadi builds a timed plan for the day around events that are really on in Bengaluru, with meals, travel times and a map. *Plan maadi* is everyday Kannada for "make a plan".

## What you get

- **Up to ten plans for your answers**, each built around a different event, with times, prices and the nearest metro station when one is close
- **Meals that fit**, placed where a mealtime falls and within what's left of your budget
- **Realistic travel**, using road distances and Bengaluru's usual traffic at that hour
- **A plan you can use:** share it on WhatsApp, add it to your calendar or open the whole route in Google Maps
- **No sign-up.** Your answers are remembered on your own device

### An example

Four answers: friends, next weekend, a full day, ₹1,500–4,000 each. This was the first plan on 1 January 2027, for Saturday 9 January:

| Time | Stop | Per person |
| --- | --- | --- |
| 9:15 am | Breakfast at Sri Udupi Park, Indiranagar | ₹300 |
| 11:00 am | **Main event:** Still Moving, at the Bangalore International Centre | Free |
| 12:45 pm | Lunch at Bob's Bar, Indiranagar | ₹800 |
| 2:15 pm | A walk by Ulsoor Lake | Free |
| 3:30 pm | Coffee at Magnolia Bakery, Indiranagar | ₹250–450 |
| 6:00 pm | Dinner at Lucky Chan, Indiranagar | ₹750 |

That comes to ₹2,100–2,300 each, with a round trip of about 11 km.

## How it stays up to date

Every morning, GitHub Actions runs two Python scripts and republishes the site:

1. `updater/collect.py` reads HighApe's Bengaluru page and the Bangalore International Centre's events feed.
2. `updater/build.py` sorts each listing by kind, who it suits, time of day and area. It drops repeats, online classes, trips out of the city and dates that have passed, then writes `events.json`.

Plan Maadi launched in October 2026 with 666 listings. The number moves with the season, and the bottom of the site shows today's count.

## Three choices that matter

1. **It only reads what it's allowed to.** HighApe and the Bangalore International Centre are read automatically. Events on District, BookMyShow and other sites are added by hand, with a link to each listing.
2. **It would rather show yesterday's listings than broken ones.** If HighApe can't be read, its last good copy stays in use. If the new list looks broken, or has barely a third of the events that should still be on, nothing is published.
3. **It says what it doesn't know.** If you need step-free access and a venue doesn't confirm it, the plan tells you to call ahead. Every event links to its own page, so you can check the time and price before you go.

## What's in here

| File | What it does |
| --- | --- |
| `index.html` | The whole site: the questions, the planner and the map. Plain JavaScript, no build step |
| `events.json` | What's on over the next five weeks, rebuilt every morning, plus the metro stations and road distances the planner uses |
| `food.json` | More than 350 restaurants, cafés and eateries for meal stops |
| `festivals.json` | Festivals for the year ahead, with places, timings and sources |
| `updater/` | The two scripts, the events added by hand and what's known about each venue |
| [`DATA.md`](DATA.md) | How each data file works, and the rules for keeping it right |

## Run it yourself

You need Python and nothing else. On a Mac, type `python3` instead of `python`.

```bash
git clone https://github.com/Nikita-roy-123/plan-maadi.git
cd plan-maadi
python -m http.server 8000
```

Then open http://localhost:8000. To see what the updater would publish without saving anything, run `python updater/build.py --check`.

## Credits

Road distances are worked out from road data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) and TomTom, via [Overture Maps](https://overturemaps.org/), under the [ODbL](https://opendatacommons.org/licenses/odbl/). Map tiles © OpenStreetMap contributors. Routes are drawn with [OSRM](https://project-osrm.org/) and maps with [Leaflet](https://leafletjs.com/). Rush hours come from TomTom's 2025 Traffic Index.

Built with Claude.
