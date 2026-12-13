
import json
import os
import tempfile

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


PREDICTIONS_DIR = Path("data/predictions")

DATASETS = {
    "nfl": Path("data/processed/nfl_games.csv"),
    "nhl": Path("data/processed/nhl_trends_games.csv"),
}


def win_loss_push(value):
    if abs(value) < 0.000001:
        return "PUSH"
    return "WIN" if value > 0 else "LOSS"


def grade_moneyline(prediction, home_team, away_team, home_score, away_score):
    pick = prediction.get("winner", {}).get("pick")

    if pick not in (home_team, away_team):
        return None

    if home_score == away_score:
        result = "PUSH"
    else:
        actual_winner = home_team if home_score > away_score else away_team
        result = "WIN" if pick == actual_winner else "LOSS"

    return {
        "pick": pick,
        "result": result,
        "probability": prediction["winner"].get("probability"),
        "market_odds": prediction["winner"].get("market_odds"),
    }


def grade_nfl_spread(prediction, home_team, away_team, home_score, away_score):
    spread = prediction.get("spread", {})

    pick = spread.get("edge_team")
    market_team = spread.get("market_team")
    market_line = spread.get("market_line")

    if (
        pick not in (home_team, away_team)
        or market_team not in (home_team, away_team)
        or market_line is None
    ):
        return None

    # market_line belongs to market_team.
    # The opposing team's line has the opposite sign.
    pick_line = (
        float(market_line)
        if pick == market_team
        else -float(market_line)
    )

    pick_margin = (
        home_score - away_score
        if pick == home_team
        else away_score - home_score
    )

    return {
        "pick": pick,
        "line": pick_line,
        "result": win_loss_push(pick_margin + pick_line),
        "model_team": spread.get("model_team"),
        "model_line": spread.get("model_line"),
        "edge": spread.get("edge"),
    }


def grade_nfl_total(prediction, actual_total):
    total = prediction.get("total", {})

    lean = total.get("lean")
    market_total = total.get("market_total")

    if lean not in ("over", "under") or market_total is None:
        return None

    difference = actual_total - float(market_total)

    if lean == "under":
        difference = -difference

    return {
        "pick": lean.upper(),
        "line": float(market_total),
        "model_total": total.get("model_total"),
        "result": win_loss_push(difference),
        "edge": total.get("edge"),
    }


def grade_nhl_margin(prediction, home_score, away_score):
    puck_line = prediction.get("puck_line", {})
    predicted_margin = puck_line.get("predicted_home_margin")

    if predicted_margin is None:
        return None

    actual_margin = home_score - away_score

    return {
        "predicted_home_margin": float(predicted_margin),
        "actual_home_margin": actual_margin,
        "absolute_error": round(
            abs(float(predicted_margin) - actual_margin), 3
        ),
    }


def grade_nhl_total(prediction, actual_total):
    total = prediction.get("total", {})
    predicted_total = total.get("predicted_total")

    if predicted_total is None:
        return None

    return {
        "predicted_total": float(predicted_total),
        "actual_total": actual_total,
        "absolute_error": round(
            abs(float(predicted_total) - actual_total), 3
        ),
    }


def grade_game(league, record, game):
    prediction = record["prediction"]

    home_team = str(game["home_team"])
    away_team = str(game["away_team"])

    home_score = int(game["home_score"])
    away_score = int(game["away_score"])

    actual_total = home_score + away_score

    grades = {
        "moneyline": grade_moneyline(
            prediction,
            home_team,
            away_team,
            home_score,
            away_score,
        ),
    }

    if league == "nfl":
        grades["spread"] = grade_nfl_spread(
            prediction,
            home_team,
            away_team,
            home_score,
            away_score,
        )

        grades["total"] = grade_nfl_total(
            prediction,
            actual_total,
        )

    elif league == "nhl":
        grades["puck_line_model"] = grade_nhl_margin(
            prediction,
            home_score,
            away_score,
        )

        grades["total_model"] = grade_nhl_total(
            prediction,
            actual_total,
        )

    return {
        "league": league.upper(),
        "game_id": str(record["game_id"]),
        "recorded_at": record["recorded_at"],
        "game_date": record["game_date"],
        "home_team": home_team,
        "away_team": away_team,
        "home_score": home_score,
        "away_score": away_score,
        "actual_total": actual_total,
        "grades": grades,
    }


def save_json(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)

            json.dump(
                records,
                temporary_file,
                indent=2,
                allow_nan=False,
            )

        os.replace(temporary_path, path)

    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def grade_predictions(league):
    predictions_path = (
        PREDICTIONS_DIR / f"{league}_predictions.json"
    )

    grades_path = (
        PREDICTIONS_DIR / f"{league}_grades.json"
    )

    if not predictions_path.exists():
        print(f"No {league.upper()} predictions found.")
        return

    with predictions_path.open(encoding="utf-8") as file:
        predictions = json.load(file)

    games = pd.read_csv(
        DATASETS[league],
        dtype={"game_id": str},
    )

    # Only use rows with final scores available.
    games = games.dropna(
        subset=["home_score", "away_score"]
    )

    # Keep one result per game ID.
    games = games.drop_duplicates(
        subset=["game_id"],
        keep="last",
    )

    games_by_id = games.set_index("game_id")

    results = []

    for record in predictions:
        game_id = str(record["game_id"])

        if game_id not in games_by_id.index:
            continue

        game = games_by_id.loc[game_id]

        # Guard against snapshots created after kickoff.
        kickoff = datetime.fromisoformat(
            record["game_date"].replace("Z", "+00:00")
        )

        recorded_at = datetime.fromisoformat(
            record["recorded_at"].replace("Z", "+00:00")
        )

        if (
            kickoff.tzinfo is None
            or recorded_at.tzinfo is None
            or recorded_at >= kickoff
        ):
            print(f"Skipping invalid pregame snapshot: {game_id}")
            continue

        results.append(
            grade_game(league, record, game)
        )

    save_json(grades_path, results)

    print(
        f"{league.upper()}: "
        f"{len(results)} graded / "
        f"{len(predictions)} saved predictions"
    )


def main():
    for league in DATASETS:
        grade_predictions(league)


if __name__ == "__main__":
    main()
