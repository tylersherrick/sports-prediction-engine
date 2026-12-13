
from pathlib import Path

import joblib
import numpy as np
import pandas as pd


DATA_DIR = Path("data/processed")
ODDS_FILE = Path("data/betting/nhl_trends_odds.csv")
OUTPUT_FILE = DATA_DIR / "nhl_historical_markets.csv"

SEASON = 2027


def predict_available(data, model_name, output_name, probability=False):
    saved = joblib.load(f"models/{model_name}.joblib")
    features = saved["features"]
    model = saved["model"]

    missing = [col for col in features if col not in data.columns]
    if missing:
        raise ValueError(f"{model_name} missing features: {missing}")

    valid = data[features].notna().all(axis=1)
    data[output_name] = np.nan

    if valid.any():
        X = data.loc[valid, features]

        if probability:
            values = model.predict_proba(X)[:, 1]
        else:
            values = model.predict(X)

        data.loc[valid, output_name] = values

    print(f"{model_name}: {valid.sum()} predictions")
    return data


def main():
    games = pd.read_csv(DATA_DIR / "nhl_season_predictions.csv")
    features = pd.read_csv(DATA_DIR / "nhl_features.csv")
    odds = pd.read_csv(ODDS_FILE)

    for frame in (games, features, odds):
        frame["game_id"] = frame["game_id"].astype(str)

    features = features[features["season"] == SEASON].copy()
    features = features.drop_duplicates("game_id")

    data = games.merge(
        features.drop(
            columns=[
                col for col in [
                    "away_team", "home_team",
                    "away_score", "home_score"
                ]
                if col in features.columns
            ]
        ),
        on="game_id",
        how="left",
        suffixes=("", "_feature"),
        validate="one_to_one"
    )

    data = data.merge(
        odds.drop_duplicates("game_id"),
        on="game_id",
        how="left",
        validate="one_to_one"
    )

    data = predict_available(
        data, "nhl_winner", "model_home_probability",
        probability=True
    )
    data = predict_available(
        data, "nhl_puck_line", "model_home_margin"
    )
    data = predict_available(
        data, "nhl_total", "model_total"
    )

    data["model_confidence"] = data[
        "model_home_probability"
    ].apply(
        lambda p: max(p, 1 - p) if pd.notna(p) else np.nan
    )

    data["moneyline_pick"] = np.where(
        data["model_home_probability"].isna(),
        None,
        np.where(
            data["model_home_probability"] >= 0.5,
            data["home_team"],
            data["away_team"]
        )
    )

    data["moneyline_result"] = np.where(
        data["moneyline_pick"].isna(),
        "N/A",
        np.where(
            data["moneyline_pick"] == data["actual_winner"],
            "WIN", "LOSS"
        )
    )

    data["actual_home_margin"] = (
        data["home_score"] - data["away_score"]
    )

    valid_puck = (
        data["model_home_margin"].notna()
        & data["home_puck_line"].notna()
    )

    # Home puck line is signed: -1.5 or +1.5.
    data["puck_line_pick"] = np.where(
        valid_puck,
        np.where(
            data["model_home_margin"] + data["home_puck_line"] > 0,
            data["home_team"],
            data["away_team"]
        ),
        None
    )

    actual_cover = (
        data["actual_home_margin"] + data["home_puck_line"]
    )

    data["puck_line_result"] = np.where(
        ~valid_puck,
        "N/A",
        np.where(
            actual_cover == 0,
            "PUSH",
            np.where(
                ((data["puck_line_pick"] == data["home_team"])
                 & (actual_cover > 0))
                | ((data["puck_line_pick"] == data["away_team"])
                   & (actual_cover < 0)),
                "WIN", "LOSS"
            )
        )
    )

    valid_total = (
        data["model_total"].notna()
        & data["total_line"].notna()
    )

    data["total_pick"] = np.where(
        valid_total,
        np.where(
            data["model_total"] > data["total_line"],
            "OVER",
            np.where(
                data["model_total"] < data["total_line"],
                "UNDER", "NO EDGE"
            )
        ),
        None
    )

    actual_total = data["home_score"] + data["away_score"]

    data["total_result"] = np.where(
        ~valid_total | (data["total_pick"] == "NO EDGE"),
        "N/A",
        np.where(
            actual_total == data["total_line"],
            "PUSH",
            np.where(
                ((data["total_pick"] == "OVER")
                 & (actual_total > data["total_line"]))
                | ((data["total_pick"] == "UNDER")
                   & (actual_total < data["total_line"])),
                "WIN", "LOSS"
            )
        )
    )

    columns = [
        "game_id", "away_team", "home_team",
        "away_score", "home_score",
        "moneyline_pick", "model_confidence",
        "moneyline_result",
        "model_home_margin", "home_puck_line",
        "puck_line_pick", "puck_line_result",
        "model_total", "total_line",
        "total_pick", "total_result",
        "home_moneyline", "away_moneyline"
    ]

    data[columns].to_csv(OUTPUT_FILE, index=False)

    print(f"\nSaved {len(data)} games to {OUTPUT_FILE}")

    for market in ["moneyline", "puck_line", "total"]:
        counts = data[f"{market}_result"].value_counts()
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
