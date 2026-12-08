
"""Read NHL results and optional historical sportsbook lines.

Optional odds file: data/betting/nhl_trends_odds.csv

Columns:
game_id,home_puck_line,total_line,home_moneyline,away_moneyline
"""

import csv
from pathlib import Path

RESULTS = Path("data/processed/nhl_trends_games.csv")
ODDS = Path("data/betting/nhl_trends_odds.csv")


def read_csv(path):
    if not path.exists():
        return []

    with path.open(
        newline="", encoding="utf-8"
    ) as handle:
        return list(csv.DictReader(handle))


def num(value):
    if value is None or str(value).strip() == "":
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def load_games():
    odds = {
        str(row["game_id"]): row
        for row in read_csv(ODDS)
        if row.get("game_id")
    }

    games = []

    for row in read_csv(RESULTS):
        try:
            home_score = int(row["home_score"])
            away_score = int(row["away_score"])
            season = int(row["season"])
        except (ValueError, KeyError, TypeError):
            continue

        market = odds.get(str(row["game_id"]), {})

        games.append({
            "id": str(row["game_id"]),
            "season": season,
            "date": row["date"],
            "home": row["home_team"],
            "away": row["away_team"],
            "hc": row.get("home_code", ""),
            "ac": row.get("away_code", ""),
            "hs": home_score,
            "as": away_score,
            "ot": str(
                row.get("overtime", "0")
            ) == "1",
            "so": str(
                row.get("shootout", "0")
            ) == "1",
            "homeLine": num(
                market.get("home_puck_line")
            ),
            "totalLine": num(
                market.get("total_line")
            ),
            "homeML": num(
                market.get("home_moneyline")
            ),
            "awayML": num(
                market.get("away_moneyline")
            ),
        })

    return sorted(
        games,
        key=lambda game: (
            game["date"],
            game["id"],
        ),
        reverse=True,
    )


def available_seasons():
    return sorted(
        {
            game["season"]
            for game in load_games()
        },
        reverse=True,
    )
