
import pandas as pd

from src.analytics.nhl.game_states import OUTPUT_FILE


def get_game_state_outcomes(
    team="Washington",
    season=2027,
    period=2,
    difference=-1,
    recent=None,
    location="all",
):
    if period not in (1, 2):
        raise ValueError("Period must be 1 or 2.")

    if recent is not None and recent < 1:
        raise ValueError("Recent must be positive.")

    if location not in ("all", "home", "away"):
        raise ValueError("Invalid location.")

    df = pd.read_csv(OUTPUT_FILE)
    df["date"] = pd.to_datetime(df["date"])

    season_df = df[df["season"] == season].copy()

    matches = season_df[
        season_df["team"].str.contains(
            team, case=False, regex=False, na=False
        )
        | season_df["abbreviation"].str.fullmatch(
            team, case=False, na=False
        )
    ]

    names = matches["team"].dropna().unique()

    if len(names) != 1:
        raise ValueError(
            f"Expected one team matching '{team}', "
            f"found {len(names)}."
        )

    team_name = names[0]

    team_games = season_df[
        season_df["team"] == team_name
    ].sort_values(["date", "game_id"])

    if location != "all":
        team_games = team_games[
            team_games["home_away"] == location
        ]

    if recent is not None:
        team_games = team_games.tail(recent)

    state_column = f"after_{period}_diff"

    selected = team_games[
        team_games[state_column] == difference
    ]

    league = season_df[
        season_df[state_column] == difference
    ]

    def summarize(games):
        count = len(games)

        outcomes = {
            "win": (games["final_goal_diff"] > 0).sum(),
            "lose_by_1": (games["final_goal_diff"] == -1).sum(),
            "lose_by_2": (games["final_goal_diff"] == -2).sum(),
            "lose_by_3_plus": (
                games["final_goal_diff"] <= -3
            ).sum(),
        }

        return {
            "games": count,
            "outcomes": {
                name: {
                    "count": int(value),
                    "pct": round(value / count * 100, 1)
                    if count else None,
                }
                for name, value in outcomes.items()
            },
            "average_final_goal_diff": (
                round(float(games["final_goal_diff"].mean()), 2)
                if count else None
            ),
            "average_remaining_goal_diff": (
                round(
                    float(
                        (
                            games["after_3_diff"]
                            - games[state_column]
                        ).mean()
                    ),
                    2,
                )
                if count else None
            ),
        }

    return {
        "team": team_name,
        "season": season,
        "after_period": period,
        "starting_goal_difference": difference,
        "recent": recent,
        "location": location,
        "team_results": summarize(selected),
        "league_results": summarize(league),
    }


if __name__ == "__main__":
    import json

    result = get_game_state_outcomes(
        team="Washington",
        season=2027,
        period=2,
        difference=-1,
    )

    print(json.dumps(result, indent=2))
