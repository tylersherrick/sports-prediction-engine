
import argparse
from pathlib import Path

import pandas as pd


URL = (
    "https://raw.githubusercontent.com/nflverse/"
    "nfldata/master/data/games.csv"
)

OUTPUT_DIR = Path("data/betting")

COLUMNS = [
    "game_id",
    "week",
    "away_team",
    "home_team",
    "away_moneyline",
    "home_moneyline",
    "spread_line",
    "away_spread_odds",
    "home_spread_odds",
    "total_line",
]


def download_nfl_odds(season):
    print(f"\nDownloading NFL {season} odds...")

    data = pd.read_csv(URL)

    games = data.loc[
        (data["season"] == season)
        & (data["game_type"] == "REG")
    ].copy()

    if games.empty:
        print(f"No games found for {season}.")
        return

    missing = [
        column
        for column in COLUMNS
        if column not in games.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    games = games[COLUMNS]

    games = games.sort_values(
        ["week", "game_id"]
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output = (
        OUTPUT_DIR
        / f"nfl_{season}_odds.csv"
    )

    games.to_csv(
        output,
        index=False,
    )

    valid_spreads = games[
        "spread_line"
    ].notna().sum()

    print(f"Season: {season}")
    print(f"Games saved: {len(games)}")
    print(f"Games with spreads: {valid_spreads}")
    print(f"File: {output}")


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--season",
        type=int,
        default=2026,
    )

    args = parser.parse_args()

    download_nfl_odds(
        args.season
    )


if __name__ == "__main__":
    main()
