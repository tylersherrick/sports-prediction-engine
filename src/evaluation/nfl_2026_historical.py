
from pathlib import Path

import joblib
import numpy as np
import pandas as pd


PROCESSED = Path("data/processed")
OUTPUT = PROCESSED / "nfl_historical_markets.csv"

TEAM_ABBR = {
    "Arizona Cardinals": "ARI",
    "Atlanta Falcons": "ATL",
    "Baltimore Ravens": "BAL",
    "Buffalo Bills": "BUF",
    "Carolina Panthers": "CAR",
    "Chicago Bears": "CHI",
    "Cincinnati Bengals": "CIN",
    "Cleveland Browns": "CLE",
    "Dallas Cowboys": "DAL",
    "Denver Broncos": "DEN",
    "Detroit Lions": "DET",
    "Green Bay Packers": "GB",
    "Houston Texans": "HOU",
    "Indianapolis Colts": "IND",
    "Jacksonville Jaguars": "JAX",
    "Kansas City Chiefs": "KC",
    "Las Vegas Raiders": "LV",
    "Los Angeles Chargers": "LAC",
    "Los Angeles Rams": "LA",
    "Miami Dolphins": "MIA",
    "Minnesota Vikings": "MIN",
    "New England Patriots": "NE",
    "New Orleans Saints": "NO",
    "New York Giants": "NYG",
    "New York Jets": "NYJ",
    "Philadelphia Eagles": "PHI",
    "Pittsburgh Steelers": "PIT",
    "San Francisco 49ers": "SF",
    "Seattle Seahawks": "SEA",
    "Tampa Bay Buccaneers": "TB",
    "Tennessee Titans": "TEN",
    "Washington Commanders": "WAS",
}


def generate_predictions(df, model_name, output):
    saved = joblib.load(f"models/{model_name}.joblib")
    features = saved["features"]
    model = saved["model"]

    missing = [f for f in features if f not in df.columns]
    if missing:
        raise ValueError(f"{model_name}: missing {missing}")

    df[output] = np.nan
    valid = df[features].notna().all(axis=1)

    if valid.any():
        df.loc[valid, output] = model.predict(
            df.loc[valid, features]
        )

    print(f"{model_name}: {valid.sum()} predictions")


def grade_pick(pick, actual, push=False):
    if pd.isna(pick):
        return "N/A"
    if push:
        return "PUSH"
    return "WIN" if pick == actual else "LOSS"


def main():
    games = pd.read_csv(
        PROCESSED / "nfl_season_predictions.csv"
    )

    features = pd.read_csv(
        PROCESSED / "nfl_features.csv"
    )

    odds = pd.read_csv(
        "data/betting/nfl_2026_odds.csv"
    )

    for frame in (games, features):
        frame["game_id"] = frame["game_id"].astype(str)

    features = features[
        features["season"] == 2026
    ].drop_duplicates("game_id").copy()

    # The saved models expect these derived matchup features.
    features["home_yards_matchup"] = (
        features["home_avg_yards_last_5"]
        - features["away_avg_yards_allowed_last_5"]
    )

    features["away_yards_matchup"] = (
        features["away_avg_yards_last_5"]
        - features["home_avg_yards_allowed_last_5"]
    )

    features["home_points_matchup"] = (
        features["home_avg_points_last_5"]
        - features["away_avg_points_allowed_last_5"]
    )

    features["away_points_matchup"] = (
        features["away_avg_points_last_5"]
        - features["home_avg_points_allowed_last_5"]
    )

    overlapping = [
        c for c in features.columns
        if c != "game_id" and c in games.columns
    ]

    df = games.merge(
        features.drop(columns=overlapping),
        on="game_id",
        how="left",
        validate="one_to_one"
    )

    generate_predictions(
        df, "nfl_2026_spread", "model_home_margin"
    )
    generate_predictions(
        df, "nfl_2026_total", "model_total"
    )

    df["home_abbr"] = df["home_team"].map(TEAM_ABBR)
    df["away_abbr"] = df["away_team"].map(TEAM_ABBR)

    if df[["home_abbr", "away_abbr"]].isna().any().any():
        missing = set(
            df.loc[
                df["home_abbr"].isna(), "home_team"
            ]
        ) | set(
            df.loc[
                df["away_abbr"].isna(), "away_team"
            ]
        )
        raise ValueError(f"Unknown team abbreviations: {missing}")

    odds = odds.rename(columns={
        "home_team": "odds_home",
        "away_team": "odds_away",
        "game_id": "odds_game_id"
    })

    df = df.merge(
        odds,
        left_on=["week", "home_abbr", "away_abbr"],
        right_on=["week", "odds_home", "odds_away"],
        how="left",
        validate="many_to_one"
    )

    print(
        "Games with sportsbook lines:",
        df["total_line"].notna().sum(),
        "/", len(df)
    )

    # Reuse already recorded historical winner predictions.
    df["moneyline_pick"] = df["predicted_winner"]
    df["model_confidence"] = df["prediction_probability"]

    df["moneyline_result"] = df.apply(
        lambda r: grade_pick(
            r["moneyline_pick"], r["actual_winner"]
        ),
        axis=1
    )

    # Odds CSV spread_line represents the home team's
    # required winning margin, not its signed handicap.
    # Example: home favorite -6.5 -> spread_line = 6.5.
    df["actual_home_margin"] = (
        df["home_score"] - df["away_score"]
    )

    df["market_home_spread"] = -df["spread_line"]

    df["spread_edge"] = (
        df["model_home_margin"] - df["spread_line"]
    )

    def grade_spread(r):
        if pd.isna(r["spread_edge"]):
            return pd.Series([None, "N/A"])

        if r["spread_edge"] == 0:
            return pd.Series([None, "N/A"])

        pick_home = r["spread_edge"] > 0

        pick = r["home_team"] if pick_home else r["away_team"]

        cover = r["actual_home_margin"] - r["spread_line"]

        if abs(cover) < 1e-9:
            result = "PUSH"
        elif (cover > 0) == pick_home:
            result = "WIN"
        else:
            result = "LOSS"

        return pd.Series([pick, result])

    df[["spread_pick", "spread_result"]] = df.apply(
        grade_spread, axis=1
    )

    df["total_edge"] = (
        df["model_total"] - df["total_line"]
    )

    def grade_total(r):
        edge = r["total_edge"]

        if pd.isna(edge) or edge == 0:
            return pd.Series([None, "N/A"])

        pick = "OVER" if edge > 0 else "UNDER"
        actual = r["home_score"] + r["away_score"]
        line = r["total_line"]

        if actual == line:
            result = "PUSH"
        elif (actual > line) == (pick == "OVER"):
            result = "WIN"
        else:
            result = "LOSS"

        return pd.Series([pick, result])

    df[["total_pick", "total_result"]] = df.apply(
        grade_total, axis=1
    )

    columns = [
        "game_id", "week",
        "away_team", "home_team",
        "away_score", "home_score",
        "moneyline_pick", "model_confidence",
        "moneyline_result",
        "away_moneyline", "home_moneyline",
        "model_home_margin", "market_home_spread",
        "spread_edge", "spread_pick", "spread_result",
        "model_total", "total_line",
        "total_edge", "total_pick", "total_result"
    ]

    df[columns].to_csv(OUTPUT, index=False)

    print(f"\nSaved {len(df)} games to {OUTPUT}")

    for market in ("moneyline", "spread", "total"):
        counts = df[f"{market}_result"].value_counts()
        wins = int(counts.get("WIN", 0))
        losses = int(counts.get("LOSS", 0))
        pushes = int(counts.get("PUSH", 0))
        rate = 100 * wins / (wins + losses) if wins + losses else 0

        print(
            f"{market}: {wins}-{losses}, "
            f"{pushes} pushes, {rate:.1f}%"
        )


if __name__ == "__main__":
    main()
