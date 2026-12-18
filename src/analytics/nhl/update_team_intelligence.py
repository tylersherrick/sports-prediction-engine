
import csv
from pathlib import Path

from src.analytics.nhl.period_stats import (
    FIELDS,
    OUTPUT_FILE,
    RAW_DIR,
    process_game,
)


def load_existing_rows():
    if not OUTPUT_FILE.exists():
        raise FileNotFoundError(
            f"Missing historical dataset: {OUTPUT_FILE}. "
            "The incremental updater requires the existing CSV."
        )

    with OUTPUT_FILE.open(
        "r",
        newline="",
        encoding="utf-8",
    ) as file:
        reader = csv.DictReader(file)

        if reader.fieldnames != FIELDS:
            raise ValueError(
                "Existing period dataset has an unexpected schema."
            )

        rows = list(reader)

    counts = {}

    for row in rows:
        key = (str(row["season"]), str(row["game_id"]))
        counts[key] = counts.get(key, 0) + 1

    incomplete = [
        key for key, count in counts.items()
        if count != 2
    ]

    if incomplete:
        raise ValueError(
            f"Found {len(incomplete)} games without exactly "
            "two team records. Stopping to protect historical data."
        )

    return rows, set(counts)


def main():
    print("NHL Team Intelligence Incremental Update")
    print("=" * 45)

    existing_rows, known_games = load_existing_rows()

    print(f"Existing games: {len(known_games):,}")

    detail_files = sorted(
        RAW_DIR.glob("*/*_details.json")
    )

    print(f"Available detail files: {len(detail_files):,}")

    new_rows = []
    new_games = set()
    skipped = 0

    for path in detail_files:
        game_id = path.stem.removesuffix("_details")
        season = path.parent.name
        key = (season, game_id)

        if key in known_games or key in new_games:
            continue

        try:
            rows = process_game(path)
        except (
            OSError,
            ValueError,
            TypeError,
            KeyError,
        ) as error:
            print(f"Skipping {path.name}: {error}")
            skipped += 1
            continue

        if len(rows) != 2:
            print(f"Skipping incomplete game: {path.name}")
            skipped += 1
            continue

        if (
            {row["home_away"] for row in rows}
            != {"home", "away"}
        ):
            print(f"Skipping invalid game: {path.name}")
            skipped += 1
            continue

        new_rows.extend(rows)
        new_games.add(key)

        print(
            f"Added game {game_id} "
            f"({season})"
        )

    if new_rows:
        all_rows = existing_rows + new_rows

        all_rows.sort(
            key=lambda row: (
                str(row["date"]),
                str(row["game_id"]),
                str(row["home_away"]),
            )
        )

        temp_file = OUTPUT_FILE.with_suffix(".csv.tmp")

        with temp_file.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=FIELDS,
            )
            writer.writeheader()
            writer.writerows(all_rows)

        temp_file.replace(OUTPUT_FILE)

    print()
    print("Incremental update complete!")
    print(f"New games added: {len(new_games):,}")
    print(f"New team records: {len(new_rows):,}")
    print(f"Incomplete/skipped games: {skipped:,}")
    print(f"Total games: {len(known_games) + len(new_games):,}")
    print(f"Dataset: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
