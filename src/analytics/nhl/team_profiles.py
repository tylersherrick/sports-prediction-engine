
import argparse
from pathlib import Path

import pandas as pd

DATA_FILE = Path("data/processed/nhl_period_stats.csv")


def load_data():
    df = pd.read_csv(DATA_FILE)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    return df.sort_values(["date", "game_id"])


def get_team_games(df, team, season):
    season_data = df[df["season"] == season].copy()

    matches = season_data[
        season_data["team"].str.contains(
            team, case=False, na=False, regex=False
        )
        | season_data["abbreviation"].str.fullmatch(
            team, case=False, na=False
        )
    ]

    teams = matches["team"].dropna().unique()

    if len(teams) == 0:
        raise ValueError(f"No games found for '{team}' in season {season}.")

    if len(teams) > 1:
        raise ValueError(f"Multiple teams matched: {', '.join(teams)}")

    team_name = teams[0]
    return season_data, matches[matches["team"] == team_name], team_name


def period_summary(games):
    rows = []

    for period in range(1, 4):
        scored = games[f"period_{period}_scored"]
        allowed = games[f"period_{period}_allowed"]

        rows.append({
            "Period": period,
            "GF/G": round(scored.mean(), 2),
            "GA/G": round(allowed.mean(), 2),
            "Differential": round((scored - allowed).mean(), 2),
            "Scored in %": round((scored > 0).mean() * 100, 1),
            "Allowed in %": round((allowed > 0).mean() * 100, 1),
            "Over 1.5 %": round(((scored + allowed) > 1.5).mean() * 100, 1),
        })

    return pd.DataFrame(rows)


def show_profile(team, season):
    df = load_data()
    league, games, team_name = get_team_games(df, team, season)

    games = games.sort_values(["date", "game_id"])
    league_games = league

    print(f"\n{'=' * 65}")
    print(f" NHL TEAM PROFILE — {team_name.upper()}")
    print(f" SEASON: {season - 1}-{str(season)[-2:]}")
    print(f"{'=' * 65}")

    print(f"\nGames analyzed: {len(games)}")

    for title, subset in [
        ("FULL SEASON", games),
        ("LAST 20 GAMES", games.tail(20)),
        ("LAST 10 GAMES", games.tail(10)),
        ("LAST 5 GAMES", games.tail(5)),
        ("HOME GAMES", games[games["home_away"] == "home"]),
        ("AWAY GAMES", games[games["home_away"] == "away"]),
    ]:
        if subset.empty:
            continue

        print(f"\n--- {title} ({len(subset)} games) ---")
        print(period_summary(subset).to_string(index=False))

    print("\n--- NHL LEAGUE AVERAGES ---")
    print(
        period_summary(league_games)[
            ["Period", "GF/G", "GA/G", "Over 1.5 %"]
        ].to_string(index=False)
    )

    print(f"\n{'=' * 65}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--team", default="Tampa Bay")
    parser.add_argument("--season", type=int, default=2027)
    args = parser.parse_args()

    show_profile(args.team, args.season)


if __name__ == "__main__":
    main()
