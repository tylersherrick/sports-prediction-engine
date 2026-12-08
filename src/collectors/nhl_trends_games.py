
"""Collect completed NHL regular-season results from ESPN's scoreboard API.

Run: python -m src.collectors.nhl_trends_games --season 2026
NHL season is the starting calendar year (2026 = 2026-27).
"""

import argparse
import csv
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

OUTPUT = Path("data/processed/nhl_trends_games.csv")
API = "https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/scoreboard"
ET = ZoneInfo("America/New_York")

FIELDS = (
    "season", "date", "game_id",
    "away_team", "home_team",
    "away_code", "home_code",
    "away_score", "home_score",
    "overtime", "shootout",
)


def collect(season: int):
    first = date(season, 10, 1)
    last = min(date(season + 1, 5, 1), date.today())

    if last < first:
        raise ValueError("Season has not started yet.")

    rows = {}

    with requests.Session() as session:
        day = first

        while day <= last:
            response = session.get(
                API,
                params={
                    "dates": day.strftime("%Y%m%d"),
                    "limit": 100,
                },
                timeout=25,
            )
            response.raise_for_status()

            for event in response.json().get("events", []):
                status = event.get("status", {})

                if not status.get("type", {}).get("completed"):
                    continue

                if event.get("season", {}).get("type") != 2:
                    continue

                competitions = event.get("competitions") or []

                if not competitions:
                    continue

                teams = {
                    competitor.get("homeAway"): competitor
                    for competitor in competitions[0].get(
                        "competitors", []
                    )
                }

                if "home" not in teams or "away" not in teams:
                    continue

                home = teams["home"]
                away = teams["away"]

                try:
                    home_score = int(float(home["score"]))
                    away_score = int(float(away["score"]))
                except (ValueError, KeyError, TypeError):
                    continue

                timestamp = event.get("date", "")

                if timestamp:
                    game_day = datetime.fromisoformat(
                        timestamp.replace("Z", "+00:00")
                    ).astimezone(ET).date()
                else:
                    game_day = day

                period = status.get("period", 3)

                state = (
                    status.get("type", {}).get("name", "")
                    + " "
                    + status.get("type", {}).get("description", "")
                ).lower()

                rows[str(event["id"])] = {
                    "season": season,
                    "date": game_day.isoformat(),
                    "game_id": event["id"],
                    "away_team": away["team"].get(
                        "displayName", ""
                    ),
                    "home_team": home["team"].get(
                        "displayName", ""
                    ),
                    "away_code": away["team"].get(
                        "abbreviation", ""
                    ),
                    "home_code": home["team"].get(
                        "abbreviation", ""
                    ),
                    "away_score": away_score,
                    "home_score": home_score,
                    "overtime": int(
                        period > 3
                        or "overtime" in state
                        or "shootout" in state
                    ),
                    "shootout": int("shootout" in state),
                }

            day += timedelta(days=1)

            if (day - first).days % 30 == 0:
                print(
                    f"Scanned through {day.isoformat()} "
                    f"— {len(rows)} completed games",
                    flush=True,
                )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    existing = []

    if OUTPUT.exists():
        with OUTPUT.open(
            newline="", encoding="utf-8"
        ) as handle:
            existing = [
                row
                for row in csv.DictReader(handle)
                if int(row["season"]) != season
            ]

    merged = sorted(
        existing + list(rows.values()),
        key=lambda row: (row["date"], row["game_id"]),
    )

    with OUTPUT.open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(
            handle, fieldnames=FIELDS
        )
        writer.writeheader()
        writer.writerows(merged)

    print(
        f"Saved {len(rows)} regular-season games "
        f"({season}-{str(season + 1)[-2:]}) "
        f"→ {OUTPUT}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--season",
        type=int,
        default=(
            date.today().year
            if date.today().month >= 10
            else date.today().year - 1
        ),
    )

    args = parser.parse_args()
    collect(args.season)
