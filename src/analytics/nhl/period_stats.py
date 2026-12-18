
import csv
import json
from pathlib import Path

RAW_DIR = Path("data/raw/nhl")
OUTPUT_FILE = Path("data/processed/nhl_period_stats.csv")

FIELDS = [
    "game_id",
    "season",
    "date",
    "team_id",
    "team",
    "abbreviation",
    "opponent",
    "home_away",
    "period_1_scored",
    "period_1_allowed",
    "period_2_scored",
    "period_2_allowed",
    "period_3_scored",
    "period_3_allowed",
    "regulation_scored",
    "regulation_allowed",
    "regulation_goal_diff",
]


def get_period_goals(team):
    linescores = team.get("linescores", [])

    if len(linescores) < 3:
        return None

    try:
        goals = [
            int(period["displayValue"])
            for period in linescores[:3]
        ]
    except (KeyError, TypeError, ValueError):
        return None

    if any(goal < 0 for goal in goals):
        return None

    return goals


def process_game(path):
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    competitions = data.get("header", {}).get("competitions", [])

    if not competitions:
        return []

    competition = competitions[0]
    competitors = competition.get("competitors", [])

    if len(competitors) != 2:
        return []

    home = next(
        (team for team in competitors if team.get("homeAway") == "home"),
        None,
    )
    away = next(
        (team for team in competitors if team.get("homeAway") == "away"),
        None,
    )

    if home is None or away is None:
        return []

    home_goals = get_period_goals(home)
    away_goals = get_period_goals(away)

    if home_goals is None or away_goals is None:
        return []

    game_id = path.stem.removesuffix("_details")
    season = int(path.parent.name)
    game_date = competition.get("date", "")[:10]

    rows = []

    for team, opponent, scored, allowed, location in [
        (home, away, home_goals, away_goals, "home"),
        (away, home, away_goals, home_goals, "away"),
    ]:
        team_info = team.get("team", {})
        opponent_info = opponent.get("team", {})

        rows.append({
            "game_id": game_id,
            "season": season,
            "date": game_date,
            "team_id": team_info.get("id"),
            "team": team_info.get("displayName"),
            "abbreviation": team_info.get("abbreviation"),
            "opponent": opponent_info.get("displayName"),
            "home_away": location,
            "period_1_scored": scored[0],
            "period_1_allowed": allowed[0],
            "period_2_scored": scored[1],
            "period_2_allowed": allowed[1],
            "period_3_scored": scored[2],
            "period_3_allowed": allowed[2],
            "regulation_scored": sum(scored),
            "regulation_allowed": sum(allowed),
            "regulation_goal_diff": sum(scored) - sum(allowed),
        })

    return rows


def main():
    files = sorted(RAW_DIR.glob("*/*_details.json"))

    print(f"Found {len(files):,} NHL game files.", flush=True)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    processed = 0
    skipped = 0

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()

        for index, path in enumerate(files, start=1):
            try:
                rows = process_game(path)
            except (OSError, ValueError, TypeError, KeyError) as error:
                print(f"Skipping {path}: {error}", flush=True)
                rows = []

            if len(rows) == 2:
                writer.writerows(rows)
                processed += 1
            else:
                skipped += 1

            if index % 1000 == 0:
                print(
                    f"Processed {index:,}/{len(files):,} files...",
                    flush=True,
                )

    print("\nNHL period dataset complete!")
    print(f"Games processed: {processed:,}")
    print(f"Games skipped: {skipped:,}")
    print(f"Team-game records: {processed * 2:,}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
