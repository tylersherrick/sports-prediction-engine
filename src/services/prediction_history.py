
import json
import os
import tempfile

from datetime import datetime, timezone
from pathlib import Path


PREDICTIONS_DIR = Path("data/predictions")

SUPPORTED_LEAGUES = {"nfl", "nhl"}


def save_prediction(league, prediction):
    """
    Save the original pregame prediction for one game.

    Existing predictions are never overwritten.
    """

    league = league.lower()

    if league not in SUPPORTED_LEAGUES:
        raise ValueError(f"Unsupported league: {league}")

    game_id = str(prediction["game_id"])

    game_date = datetime.fromisoformat(
        prediction["game_date"].replace("Z", "+00:00")
    )

    if game_date.tzinfo is None:
        raise ValueError("Game date must include a timezone")

    now = datetime.now(timezone.utc)

    # Never record predictions after kickoff.
    if now >= game_date:
        print(f"Skipping {league.upper()} {game_id}: game already started")
        return False

    PREDICTIONS_DIR.mkdir(parents=True, exist_ok=True)

    file_path = PREDICTIONS_DIR / f"{league}_predictions.json"

    # Load previously saved predictions.
    if file_path.exists():
        with open(file_path, "r", encoding="utf-8") as file:
            history = json.load(file)
    else:
        history = []

    # Do not overwrite the original prediction.
    if any(
        str(record["game_id"]) == game_id
        for record in history
    ):
        print(f"Skipping {league.upper()} {game_id}: already saved")
        return False

    record = {
        "league": league.upper(),
        "game_id": game_id,
        "recorded_at": now.isoformat(),
        "game_date": prediction["game_date"],
        "home_team": prediction["home_team"],
        "away_team": prediction["away_team"],
        "prediction": prediction,
    }

    history.append(record)

    # Write safely using a temporary file.
    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=PREDICTIONS_DIR,
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)

            json.dump(
                history,
                temporary_file,
                indent=2,
                allow_nan=False,
            )

        os.replace(temporary_path, file_path)

    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    print(f"Saved {league.upper()} prediction: {game_id}")

    return True
