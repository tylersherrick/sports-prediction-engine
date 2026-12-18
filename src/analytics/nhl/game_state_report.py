
import argparse
from pathlib import Path

import pandas as pd

DATA_FILE = Path("data/processed/nhl_game_states.csv")


def load_data():
    df = pd.read_csv(DATA_FILE)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    return df.sort_values(["date", "game_id"])


def find_team(df, query):
    names = df[
        df["team"].str.contains(
            query, case=False, regex=False, na=False
        )
        | df["abbreviation"].str.fullmatch(
            query, case=False, na=False
        )
    ]["team"].dropna().unique()

    if len(names) == 0:
        raise ValueError(f"No team found matching '{query}'.")

    if len(names) > 1:
        raise ValueError(f"Multiple teams matched: {', '.join(names)}")

    return names[0]


def state_label(difference):
    if difference < 0:
        return f"Down {abs(difference)}"
    if difference > 0:
        return f"Up {difference}"
    return "Tied"


def make_report(team_games, league_games, period):
    column = f"after_{period}_diff"
    rows = []

    for difference in [-3, -2, -1, 0, 1, 2, 3]:
        team_subset = team_games[
            team_games[column] == difference
        ]
        league_subset = league_games[
            league_games[column] == difference
        ]

        team_count = len(team_subset)
        league_count = len(league_subset)

        rows.append({
            "Situation": state_label(difference),
            "Team games": team_count,
            "Team win %": (
                round(team_subset["final_win"].mean() * 100, 1)
                if team_count else None
            ),
            "NHL win %": (
                round(league_subset["final_win"].mean() * 100, 1)
                if league_count else None
            ),
            "NHL games": league_count,
        })

    return pd.DataFrame(rows)


def show_report(team, season, recent):
    df = load_data()
    season_data = df[df["season"] == season].copy()

    team_name = find_team(season_data, team)
    team_games = season_data[
        season_data["team"] == team_name
    ].sort_values(["date", "game_id"])

    if recent:
        team_games = team_games.tail(recent)

    print(f"\n{'=' * 75}")
    print(f" NHL GAME-STATE REPORT — {team_name.upper()}")
    print(f" SEASON: {season - 1}-{str(season)[-2:]}")
    print(f" TEAM GAMES ANALYZED: {len(team_games)}")
    print(f"{'=' * 75}")

    for period, description in [
        (1, "AFTER FIRST PERIOD"),
        (2, "AFTER SECOND PERIOD"),
    ]:
        print(f"\n--- {description} ---")
        print(
            make_report(
                team_games, season_data, period
            ).to_string(index=False, na_rep="—")
        )

    print(f"\n{'=' * 75}")
    print("Note: Scores show exact goal differences, not ranges.")
    print("NHL averages use the selected season.")
    print("Team and league sample sizes are displayed separately.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--team", default="Tampa Bay")
    parser.add_argument("--season", type=int, default=2027)
    parser.add_argument("--recent", type=int, default=None)
    args = parser.parse_args()

    show_report(args.team, args.season, args.recent)


if __name__ == "__main__":
    main()
