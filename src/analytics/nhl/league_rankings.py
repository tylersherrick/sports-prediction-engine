
import argparse
from pathlib import Path

import pandas as pd


PERIOD_FILE = Path("data/processed/nhl_period_stats.csv")


def get_league_rankings(
    season=2027,
    recent=None,
    location="all",
    period=0,
    metric="goals_scored",
):
    if recent is not None and recent < 1:
        raise ValueError("Recent must be a positive number.")

    if location not in ("all", "home", "away"):
        raise ValueError("Location must be all, home, or away.")

    if period not in (0, 1, 2, 3):
        raise ValueError("Period must be 0, 1, 2, or 3.")

    valid_metrics = (
        "goals_scored",
        "goals_allowed",
        "goal_differential",
        "scoring_pct",
        "allowing_pct",
        "over_1_5_pct",
    )

    if metric not in valid_metrics:
        raise ValueError(f"Invalid metric: {metric}")

    df = pd.read_csv(PERIOD_FILE)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    df = df[df["season"] == season].copy()

    if location != "all":
        df = df[df["home_away"] == location]

    df = df.sort_values(["date", "game_id"])

    if recent is not None:
        df = (
            df.groupby("team", group_keys=False)
            .tail(recent)
        )

    if period == 0:
        scored = df[
            [
                "period_1_scored",
                "period_2_scored",
                "period_3_scored",
            ]
        ].sum(axis=1)

        allowed = df[
            [
                "period_1_allowed",
                "period_2_allowed",
                "period_3_allowed",
            ]
        ].sum(axis=1)
    else:
        scored = df[f"period_{period}_scored"]
        allowed = df[f"period_{period}_allowed"]

    df["selected_scored"] = scored
    df["selected_allowed"] = allowed
    df["selected_total"] = scored + allowed

    grouped = df.groupby(
        ["team", "abbreviation"],
        as_index=False,
    ).agg(
        games=("game_id", "size"),
        goals_scored=("selected_scored", "mean"),
        goals_allowed=("selected_allowed", "mean"),
        scoring_pct=(
            "selected_scored",
            lambda values: (values > 0).mean() * 100,
        ),
        allowing_pct=(
            "selected_allowed",
            lambda values: (values > 0).mean() * 100,
        ),
        over_1_5_pct=(
            "selected_total",
            lambda values: (values >= 2).mean() * 100,
        ),
    )

    grouped["goal_differential"] = (
        grouped["goals_scored"] - grouped["goals_allowed"]
    )

    # Goals allowed: lower is better.
    # Allowing percentage: lower is better.
    ascending = metric in (
        "goals_allowed",
        "allowing_pct",
    )

    grouped = grouped.sort_values(
        [metric, "team"],
        ascending=[ascending, True],
    ).reset_index(drop=True)

    grouped.insert(
        0,
        "rank",
        range(1, len(grouped) + 1),
    )

    numeric_columns = [
        "goals_scored",
        "goals_allowed",
        "goal_differential",
        "scoring_pct",
        "allowing_pct",
        "over_1_5_pct",
    ]

    grouped[numeric_columns] = grouped[
        numeric_columns
    ].round(2)

    return {
        "season": season,
        "recent": recent,
        "location": location,
        "period": period,
        "metric": metric,
        "teams": grouped.to_dict(orient="records"),
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--season", type=int, default=2027)
    parser.add_argument("--recent", type=int, default=None)

    parser.add_argument(
        "--location",
        choices=["all", "home", "away"],
        default="all",
    )

    parser.add_argument(
        "--period",
        type=int,
        choices=[0, 1, 2, 3],
        default=2,
    )

    parser.add_argument(
        "--metric",
        choices=[
            "goals_scored",
            "goals_allowed",
            "goal_differential",
            "scoring_pct",
            "allowing_pct",
            "over_1_5_pct",
        ],
        default="goals_scored",
    )

    args = parser.parse_args()

    result = get_league_rankings(
        season=args.season,
        recent=args.recent,
        location=args.location,
        period=args.period,
        metric=args.metric,
    )

    print(
        f"\nNHL LEAGUE RANKINGS — {args.season - 1}-{args.season}"
    )
    print(f"Period: {args.period or 'Full Game'}")
    print(f"Metric: {args.metric}")
    print(f"Location: {args.location}")
    print(f"Recent: {args.recent or 'Full Season'}\n")

    table = pd.DataFrame(result["teams"])

    print(
        table[
            [
                "rank",
                "team",
                "games",
                args.metric,
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
