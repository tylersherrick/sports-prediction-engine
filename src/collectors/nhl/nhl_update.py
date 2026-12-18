
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone

import requests


SCOREBOARD_URL = (
    "https://site.api.espn.com/apis/site/v2/"
    "sports/hockey/nhl/scoreboard"
)

SUMMARY_URL = (
    "https://site.api.espn.com/apis/site/v2/"
    "sports/hockey/nhl/summary"
)

SEASON = 2027
SEASON_START = date(2026, 9, 29)
BATCH_SIZE = 5

SEASON_PATH = f"data/raw/nhl/{SEASON}"


def get_json(url, params):
    for attempt in range(3):
        try:
            response = requests.get(
                url,
                params=params,
                timeout=15,
            )

            response.raise_for_status()
            return response.json()

        except requests.RequestException:
            if attempt == 2:
                raise

            print("Request failed. Retrying...")
            time.sleep(2)


def get_games(game_date):
    return get_json(
        SCOREBOARD_URL,
        {
            "dates": game_date.strftime("%Y%m%d"),
            "limit": 100,
        },
    )


def get_game_details(game_id):
    return get_json(
        SUMMARY_URL,
        {"event": game_id},
    )


def is_completed(game):
    return (
        game.get("status", {})
        .get("type", {})
        .get("completed", False)
    )


def game_files_exist(game_id):
    game_path = os.path.join(
        SEASON_PATH,
        f"{game_id}.json",
    )

    details_path = os.path.join(
        SEASON_PATH,
        f"{game_id}_details.json",
    )

    return (
        os.path.exists(game_path)
        and os.path.exists(details_path)
    )


def save_game(game):
    game_id = str(game["id"])

    if game_files_exist(game_id):
        return (
            False,
            f"Already saved {game['name']}",
        )

    details = get_game_details(game_id)

    boxscore = details.get("boxscore", {})

    if not boxscore.get("players"):
        raise RuntimeError(
            f"No player boxscore for {game_id}"
        )

    game_path = os.path.join(
        SEASON_PATH,
        f"{game_id}.json",
    )

    details_path = os.path.join(
        SEASON_PATH,
        f"{game_id}_details.json",
    )

    with open(game_path, "w", encoding="utf-8") as file:
        json.dump(game, file, indent=2)

    with open(details_path, "w", encoding="utf-8") as file:
        json.dump(details, file, indent=2)

    return (
        True,
        f"Saved {game['name']}",
    )


def get_dates(start_date, end_date):
    current_date = start_date

    while current_date <= end_date:
        yield current_date
        current_date += timedelta(days=1)


def main():
    os.makedirs(
        SEASON_PATH,
        exist_ok=True,
    )

    start_time = time.time()

    # Scan the full current season.
    # This recovers games missed during previous failed updates.
    start_date = SEASON_START
    end_date = datetime.now(timezone.utc).date()

    print("NHL Current-Season Update")
    print("=========================")
    print(f"Season: {SEASON}")
    print(f"Checking {start_date} through {end_date}")

    if end_date < start_date:
        print("Season has not started.")
        return

    new_games = 0
    already_saved = 0
    failed_games = 0
    scoreboard_failures = 0

    for game_date in get_dates(start_date, end_date):
        try:
            data = get_games(game_date)

        except Exception as error:
            scoreboard_failures += 1

            print(
                f"ERROR scoreboard {game_date}: {error}",
                flush=True,
            )
            continue

        completed_games = []

        for game in data.get("events", []):
            season_type = game.get(
                "season", {}
            ).get("type")

            if season_type != 2:
                continue

            if not is_completed(game):
                continue

            completed_games.append(game)

        if not completed_games:
            continue

        missing_games = []

        for game in completed_games:
            if game_files_exist(str(game["id"])):
                already_saved += 1
            else:
                missing_games.append(game)

        if not missing_games:
            continue

        print(
            f"{game_date}: "
            f"{len(missing_games)} missing games "
            f"out of {len(completed_games)} completed",
            flush=True,
        )

        for start in range(
            0,
            len(missing_games),
            BATCH_SIZE,
        ):
            batch = missing_games[
                start:start + BATCH_SIZE
            ]

            with ThreadPoolExecutor(
                max_workers=BATCH_SIZE
            ) as executor:
                futures = [
                    executor.submit(save_game, game)
                    for game in batch
                ]

                for future in as_completed(futures):
                    try:
                        saved, message = future.result()

                        print(message, flush=True)

                        if saved:
                            new_games += 1
                        else:
                            already_saved += 1

                    except Exception as error:
                        failed_games += 1

                        print(
                            f"ERROR saving game: {error}",
                            flush=True,
                        )

    elapsed = time.time() - start_time

    print()
    print("NHL update complete.")
    print(f"New games saved: {new_games}")
    print(f"Already saved: {already_saved}")
    print(f"Failed game downloads: {failed_games}")
    print(f"Scoreboard request failures: {scoreboard_failures}")
    print(f"Time: {elapsed:.1f} seconds")

    # Don't silently pass a partially failed update.
    # GitHub Actions can retry the run later.
    if failed_games or scoreboard_failures:
        raise RuntimeError(
            "NHL update encountered download failures. "
            "Review the errors before updating analytics."
        )


if __name__ == "__main__":
    main()
