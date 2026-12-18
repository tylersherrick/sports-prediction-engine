
import argparse
import json
from pathlib import Path

import pandas as pd

PERIOD_FILE = Path("data/processed/nhl_period_stats.csv")
STATE_FILE = Path("data/processed/nhl_game_states.csv")


def load_data():
    periods = pd.read_csv(PERIOD_FILE)
    states = pd.read_csv(STATE_FILE)

    for df in (periods, states):
        df["date"] = pd.to_datetime(df["date"], errors="coerce")

    return periods, states


def find_team(df, query):
    query = query.strip()

    matches = df[
        df["team"].str.contains(
            query, case=False, regex=False, na=False
        )
        | df["abbreviation"].str.fullmatch(
            query, case=False, na=False
        )
    ]

    names = matches["team"].dropna().unique()

    if len(names) == 0:
        raise ValueError(f"No team found matching '{query}'.")

    if len(names) > 1:
        raise ValueError(f"Multiple teams matched: {', '.join(names)}")

    return names[0]


def period_summary(games):
    if games.empty:
        return []

    results = []

    for period in range(1, 4):
        scored = games[f"period_{period}_scored"]
        allowed = games[f"period_{period}_allowed"]
        combined = scored + allowed

        results.append({
            "period": period,
            "games": len(games),
            "goals_scored_per_game": round(float(scored.mean()), 2),
            "goals_allowed_per_game": round(float(allowed.mean()), 2),
            "goal_differential_per_game": round(
                float((scored - allowed).mean()), 2
            ),
            "scored_in_pct": round(float((scored > 0).mean() * 100), 1),
            "allowed_in_pct": round(float((allowed > 0).mean() * 100), 1),
            "over_1_5_pct": round(float((combined >= 2).mean() * 100), 1),
        })

    return results


def game_state_summary(team_games, league_games):
    results = {}

    situations = {
        "down_2_plus": lambda x: x <= -2,
        "down_1": lambda x: x == -1,
        "tied": lambda x: x == 0,
        "up_1": lambda x: x == 1,
        "up_2_plus": lambda x: x >= 2,
    }

    for period in (1, 2):
        column = f"after_{period}_diff"
        period_results = []

        for name, condition in situations.items():
            team_subset = team_games[condition(team_games[column])]
            league_subset = league_games[condition(league_games[column])]

            team_count = len(team_subset)
            league_count = len(league_subset)

            period_results.append({
                "situation": name,
                "team_games": team_count,
                "team_wins": int(team_subset["final_win"].sum()),
                "team_win_pct": (
                    round(float(team_subset["final_win"].mean() * 100), 1)
                    if team_count else None
                ),
                "league_games": league_count,
                "league_win_pct": (
                    round(float(league_subset["final_win"].mean() * 100), 1)
                    if league_count else None
                ),
            })

        results[f"after_period_{period}"] = period_results

    return results


def get_team_profile(team, season=2027, recent=None, location="all"):
    if recent is not None and recent < 1:
        raise ValueError("Recent must be a positive number.")

    if location not in ("all", "home", "away"):
        raise ValueError("Location must be all, home, or away.")

    periods, states = load_data()

    season_periods = periods[periods["season"] == season]
    season_states = states[states["season"] == season]

    team_name = find_team(season_periods, team)

    team_periods = season_periods[
        season_periods["team"] == team_name
    ].sort_values(["date", "game_id"])

    if location != "all":
        team_periods = team_periods[
            team_periods["home_away"] == location
        ]

    if recent is not None:
        team_periods = team_periods.tail(recent)

    selected_games = team_periods["game_id"].tolist()

    team_states = season_states[
        (season_states["team"] == team_name)
        & (season_states["game_id"].isin(selected_games))
    ]

    if len(team_states) != len(team_periods):
        raise ValueError("Period and game-state datasets do not match.")

    return {
        "team": team_name,
        "season": season,
        "games": len(team_periods),
        "location": location,
        "recent": recent,
        "periods": period_summary(team_periods),
        "league_periods": period_summary(season_periods),
        "game_states": game_state_summary(
            team_states, season_states
        ),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--team", default="Washington")
    parser.add_argument("--season", type=int, default=2027)
    parser.add_argument("--recent", type=int, default=None)
    parser.add_argument(
        "--location",
        choices=["all", "home", "away"],
        default="all",
    )

    args = parser.parse_args()

    profile = get_team_profile(
        team=args.team,
        season=args.season,
        recent=args.recent,
        location=args.location,
    )

    print(json.dumps(profile, indent=2))


if __name__ == "__main__":
    main()
