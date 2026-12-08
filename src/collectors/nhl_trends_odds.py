
"""Collect historical NHL puck lines and totals from ESPN.

Run a small test:
    python3 -m src.collectors.nhl_trends_odds --limit 10

Collect all remaining games:
    python3 -m src.collectors.nhl_trends_odds
"""

import argparse
import csv
import time
from pathlib import Path

import requests


GAMES_FILE = Path("data/processed/nhl_trends_games.csv")
ODDS_FILE = Path("data/betting/nhl_trends_odds.csv")

API = (
    "https://sports.core.api.espn.com/v2/sports/hockey/"
    "leagues/nhl/events/{game_id}/competitions/{game_id}/odds"
)

FIELDS = [
    "game_id",
    "home_puck_line",
    "total_line",
    "home_moneyline",
    "away_moneyline",
]

TIMEOUT = 15


def number(value):
    if value is None or isinstance(value, bool):
        return None

    try:
        return float(str(value).replace(",", "").strip())
    except (ValueError, TypeError):
        return None


def read_csv(path):
    if not path.exists():
        return []

    with path.open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def save_csv(rows):
    ODDS_FILE.parent.mkdir(parents=True, exist_ok=True)

    with ODDS_FILE.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()

        for row in rows:
            writer.writerow({
                field: row.get(field, "")
                for field in FIELDS
            })


def get_odds(session, game_id):
    url = API.format(game_id=game_id)

    for attempt in range(3):
        try:
            response = session.get(url, timeout=TIMEOUT)

            if response.status_code == 404:
                return None

            if response.status_code == 429:
                time.sleep(3 * (attempt + 1))
                continue

            response.raise_for_status()
            return response.json()

        except (requests.RequestException, ValueError) as error:
            if attempt == 2:
                print(f"  Request failed: {error}")
                return None

            time.sleep(attempt + 1)

    return None


def parse_odds(data, game_id):
    items = data.get("items", [])

    if not isinstance(items, list):
        return None

    # Prefer the provider with the most complete lines.
    candidates = []

    for item in items:
        if not isinstance(item, dict):
            continue

        total = number(item.get("overUnder"))

        home = item.get("homeTeamOdds") or {}
        away = item.get("awayTeamOdds") or {}

        if not isinstance(home, dict):
            home = {}

        if not isinstance(away, dict):
            away = {}

        home_line = number(home.get("spread"))

        if home_line is None:
            away_line = number(away.get("spread"))

            if away_line is not None:
                home_line = -away_line

        if home_line is None:
            spread = number(item.get("spread"))

            # ESPN's top-level spread may be unsigned.
            # Only assign a sign when the favorite is known.
            if spread is not None:
                magnitude = abs(spread)

                if home.get("favorite") is True:
                    home_line = -magnitude
                elif away.get("favorite") is True:
                    home_line = magnitude

        home_ml = number(home.get("moneyLine"))
        away_ml = number(away.get("moneyLine"))

        completeness = sum(
            value is not None
            for value in [
                home_line,
                total,
                home_ml,
                away_ml,
            ]
        )

        if home_line is None and total is None:
            continue

        provider = item.get("provider") or {}
        priority = number(provider.get("priority"))

        candidates.append((
            completeness,
            -(priority if priority is not None else 999),
            {
                "game_id": game_id,
                "home_puck_line": (
                    home_line if home_line is not None else ""
                ),
                "total_line": (
                    total if total is not None else ""
                ),
                "home_moneyline": (
                    home_ml if home_ml is not None else ""
                ),
                "away_moneyline": (
                    away_ml if away_ml is not None else ""
                ),
            },
        ))

    if not candidates:
        return None

    candidates.sort(
        key=lambda candidate: (
            candidate[0],
            candidate[1],
        ),
        reverse=True,
    )

    return candidates[0][2]


def collect(limit=None, delay=0.3):
    games = read_csv(GAMES_FILE)

    if not games:
        print(f"No games found at {GAMES_FILE}")
        return

    existing = {
        row["game_id"]: row
        for row in read_csv(ODDS_FILE)
        if row.get("game_id")
    }

    pending = [
        game for game in games
        if game.get("game_id")
        and game["game_id"] not in existing
    ]

    if limit is not None:
        pending = pending[:limit]

    print("=" * 65)
    print("NHL HISTORICAL SPORTSBOOK ODDS")
    print("=" * 65)
    print(f"Completed games: {len(games)}")
    print(f"Previously saved: {len(existing)}")
    print(f"Games to request: {len(pending)}")
    print()

    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
    })

    found = 0
    missing = 0

    try:
        for index, game in enumerate(pending, start=1):
            game_id = str(game["game_id"]).strip()

            data = get_odds(session, game_id)

            result = (
                parse_odds(data, game_id)
                if data is not None
                else None
            )

            if result:
                existing[game_id] = result
                found += 1

                status = (
                    f"PL {result['home_puck_line']} | "
                    f"Total {result['total_line']}"
                )
            else:
                missing += 1
                status = "No usable historical odds"

            print(
                f"[{index}/{len(pending)}] "
                f"{game_id} | {status}",
                flush=True,
            )

            # Save as we go so interrupted runs retain progress.
            if result:
                save_csv(list(existing.values()))

            if delay > 0:
                time.sleep(delay)

    finally:
        session.close()

    print()
    print("=" * 65)
    print("COLLECTION COMPLETE")
    print("=" * 65)
    print(f"New games with odds: {found}")
    print(f"Games without odds: {missing}")
    print(f"Total saved games: {len(existing)}")
    print(f"Output: {ODDS_FILE}")


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of new games to request",
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=0.3,
        help="Seconds between requests",
    )

    args = parser.parse_args()

    collect(
        limit=args.limit,
        delay=args.delay,
    )


if __name__ == "__main__":
    main()
