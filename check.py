import os, sys, json, requests
from dotenv import load_dotenv

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

ORG_ID = "0ab00001-0000-0000-0000-000000000001"
SHOWS_URL = "https://api.kichole.com/inventory/api/shows"
MOVIES_URL = f"https://api.kichole.com/catalog/api/movies?listing=active&orgId={ORG_ID}"
STATE_FILE = "state.json"
HEADERS = {"User-Agent": "Mozilla/5.0 (movie-alert-bot)"}
DRY_RUN = "--dry" in sys.argv


def get_json(url):
    r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return r.json()


def send(text):
    if DRY_RUN:
        print("[DRY RUN]\n" + text + "\n")
        return True
    r = requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        data={"chat_id": CHAT_ID, "text": text},
        timeout=20,
    )
    return r.status_code == 200


def build_message(movie_id, mshows, movies):
    title = movies.get(movie_id, {}).get("title", {}).get("en", "A new movie")
    first = min(mshows, key=lambda s: (s["date"], s["time"]))
    prices = [p["price"] for s in mshows for p in s.get("pricing", [])]
    branches = len({s["venueId"] for s in mshows})
    lines = [
        f"🎟 Tickets are LIVE: {title}",
        f"First show: {first['date']} {first['time']}",
        f"{len(mshows)} shows across {branches} branches",
    ]
    if prices:
        lines.append(f"Prices from {min(prices) / 100:.0f} BDT")
    lines.append("Book now: https://starcineplex.com/showtimes")
    return "\n".join(lines)


def write_status(movies, live):
    items = []
    for mid, m in movies.items():
        if mid in live:
            st = "live"
        elif m.get("isUpcoming"):
            st = "coming-soon"
        else:
            st = "not-on-sale"
        items.append({
            "title": m["title"]["en"],
            "slug": m["slug"],
            "date": m.get("localReleaseDate"),
            "poster": m.get("posterUrl"),
            "status": st,
        })
    order = {"live": 0, "coming-soon": 1, "not-on-sale": 2}
    items.sort(key=lambda x: (order[x["status"]], x["date"] or ""))
    json.dump(items, open("status.json", "w"), ensure_ascii=False, indent=1)
    
def main():
    movies = {m["id"]: m for m in get_json(MOVIES_URL)}
    shows = get_json(SHOWS_URL)

    live = {}
    for s in shows:
        if s.get("status") == "Selling":
            live.setdefault(s["movieId"], []).append(s)

    first_run = not os.path.exists(STATE_FILE)
    known = set() if first_run else set(json.load(open(STATE_FILE)))

    if first_run:
        print(f"First run: saved {len(live)} movies silently, no alerts sent.")
        known = set(live)
    else:
        for mid in live:
            if mid in known:
                continue
            if send(build_message(mid, live[mid], movies)):
                known.add(mid)
                print("Alert sent:", movies.get(mid, {}).get("title", {}).get("en", mid))
            else:
                print("Telegram send failed, will retry next run:", mid)

    if not DRY_RUN:
        json.dump(sorted(known), open(STATE_FILE, "w"))
        write_status(movies, live)
    print(f"Done. {len(live)} movies currently on sale.")


if __name__ == "__main__":
    main()