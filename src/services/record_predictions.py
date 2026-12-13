
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from src.nfl_prediction import get_nfl_prediction
from src.nhl_prediction import get_nhl_prediction
from src.services.prediction_history import save_prediction
from src.services.schedule import get_nfl_games, get_nhl_games


CENTRAL = ZoneInfo("America/Chicago")

# Only record games starting within the next 12 hours.
PREDICTION_WINDOW_HOURS = 12


def record_upcoming_predictions():
    now = datetime.now(timezone.utc)
    today = now.astimezone(CENTRAL).date()

    window_end = now + timedelta(
        hours=PREDICTION_WINDOW_HOURS
    )

    leagues = [
        ("nfl", get_nfl_games, get_nfl_prediction),
        ("nhl", get_nhl_games, get_nhl_prediction),
    ]

    for league, get_games, predict in leagues:
        print(f"\nChecking {league.upper()} games...")

        for offset in range(2):
            game_date = today + timedelta(days=offset)

            try:
                games = get_games(game_date)
            except Exception as error:
                print(f"Schedule error ({league}): {error}")
                continue

            for game in games:
                game_id = str(game["id"])

                try:
                    kickoff = datetime.fromisoformat(
                        game["date"].replace("Z", "+00:00")
                    )

                    # Skip games that have already started.
                    if kickoff <= now:
                        continue

                    # Skip games more than 12 hours away.
                    if kickoff > window_end:
                        continue

                    prediction = predict(game_id)

                    save_prediction(
                        league,
                        prediction,
                    )

                except Exception as error:
                    print(
                        f"Prediction error "
                        f"({league} {game_id}): {error}"
                    )


if __name__ == "__main__":
    record_upcoming_predictions()
