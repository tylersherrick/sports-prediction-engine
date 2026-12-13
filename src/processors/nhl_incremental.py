
from pathlib import Path

import pandas as pd

from src.processors.nhl import (
    load_json,
    get_completed,
    process_game,
)


SEASON = "2027"
RAW_DIR = Path("data/raw/nhl") / SEASON
OUTPUT_FILE = Path("data/processed/nhl_games.csv")


def main():
    if not OUTPUT_FILE.exists():
        raise FileNotFoundError(
            f"Historical dataset missing: {OUTPUT_FILE}"
        )

    existing = pd.read_csv(
        OUTPUT_FILE,
        dtype={"game_id": str},
    )

    if existing.empty:
        raise RuntimeError("Historical NHL dataset is empty.")

    original_ids = set(existing["game_id"])
    rows = []

    for game_file in sorted(RAW_DIR.glob("*.json")):
        if game_file.name.endswith("_details.json"):
            continue

        game = load_json(game_file)

        if not get_completed(game):
            continue

        game_id = str(game.get("id"))

        details_file = RAW_DIR / f"{game_id}_details.json"

        if not details_file.exists():
            print(f"Missing details: {game_id}")
            continue

        details = load_json(details_file)

        row = process_game(SEASON, game, details)

        if row:
            rows.append(row)

    print(f"Existing games: {len(existing)}")
    print(f"Processed current-season games: {len(rows)}")

    if not rows:
        print("No new NHL game records to merge.")
        return

    updated = pd.DataFrame(rows)
    updated["game_id"] = updated["game_id"].astype(str)

    # Preserve every historical game.
    combined = pd.concat(
        [existing, updated],
        ignore_index=True,
    )

    combined = combined.drop_duplicates(
        subset=["game_id"],
        keep="last",
    )

    combined = combined.sort_values(
        ["date", "game_id"],
    ).reset_index(drop=True)

    final_ids = set(combined["game_id"])

    if not original_ids.issubset(final_ids):
        raise RuntimeError(
            "Historical NHL games would be lost!"
        )

    if combined["game_id"].duplicated().any():
        raise RuntimeError("Duplicate NHL game IDs detected.")

    new_games = len(final_ids - original_ids)

    combined.to_csv(OUTPUT_FILE, index=False)

    print(f"New games added: {new_games}")
    print(f"Total NHL games: {len(combined)}")
    print(f"Saved: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
