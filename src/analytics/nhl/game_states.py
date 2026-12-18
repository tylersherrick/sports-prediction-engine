
from pathlib import Path

import pandas as pd

PERIOD_FILE = Path("data/processed/nhl_period_stats.csv")
GAMES_FILE = Path("data/processed/nhl_games.csv")
OUTPUT_FILE = Path("data/processed/nhl_game_states.csv")


def classify_state(goal_difference):
    if goal_difference > 0:
        return "leading"
    if goal_difference < 0:
        return "trailing"
    return "tied"


def main():
    periods = pd.read_csv(PERIOD_FILE)
    games = pd.read_csv(GAMES_FILE)

    # Use the final game score to identify the winner.
    results = games[
        ["game_id", "home_score", "away_score"]
    ].drop_duplicates(subset=["game_id"])

    df = periods.merge(
        results,
        on="game_id",
        how="left",
        validate="many_to_one",
    )

    missing = df[["home_score", "away_score"]].isna().any(axis=1)
    print(f"Records missing final scores: {missing.sum()}")

    df = df.loc[~missing].copy()

    # Final score must identify a winner.
    tied_finals = df["home_score"] == df["away_score"]
    print(f"Records with tied final scores: {tied_finals.sum()}")
    df = df.loc[~tied_finals].copy()

    # Calculate the score after each regulation period.
    df["after_1_scored"] = df["period_1_scored"]
    df["after_1_allowed"] = df["period_1_allowed"]

    df["after_2_scored"] = (
        df["period_1_scored"] + df["period_2_scored"]
    )
    df["after_2_allowed"] = (
        df["period_1_allowed"] + df["period_2_allowed"]
    )

    df["after_3_scored"] = df["regulation_scored"]
    df["after_3_allowed"] = df["regulation_allowed"]

    for period in range(1, 4):
        difference = (
            df[f"after_{period}_scored"]
            - df[f"after_{period}_allowed"]
        )

        df[f"after_{period}_diff"] = difference
        df[f"after_{period}_state"] = difference.apply(
            classify_state
        )

    # Determine the result from each team's perspective.
    is_home = df["home_away"] == "home"

    df["final_scored"] = df["home_score"].where(
        is_home, df["away_score"]
    )
    df["final_allowed"] = df["away_score"].where(
        is_home, df["home_score"]
    )

    df["final_win"] = (
        df["final_scored"] > df["final_allowed"]
    ).astype(int)

    df["final_goal_diff"] = (
        df["final_scored"] - df["final_allowed"]
    )

    # Flag games that required overtime or a shootout.
    df["went_beyond_regulation"] = (
        df["after_3_diff"] == 0
    ).astype(int)

    columns = [
        "game_id",
        "season",
        "date",
        "team_id",
        "team",
        "abbreviation",
        "opponent",
        "home_away",
    ]

    for period in range(1, 4):
        columns.extend([
            f"after_{period}_scored",
            f"after_{period}_allowed",
            f"after_{period}_diff",
            f"after_{period}_state",
        ])

    columns.extend([
        "final_scored",
        "final_allowed",
        "final_goal_diff",
        "final_win",
        "went_beyond_regulation",
    ])

    df = df[columns].sort_values(
        ["date", "game_id", "home_away"]
    )

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False)

    print("\nNHL Game-State Dataset Complete!")
    print(f"Games: {df['game_id'].nunique():,}")
    print(f"Team-game records: {len(df):,}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
