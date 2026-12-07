
from datetime import date
from pathlib import Path

import pandas as pd


GAMES_PATH = Path("data/processed/nfl_games.csv")
ODDS_DIR = Path("data/betting")
CURRENT_SEASON = 2026

TEAM_CODES = {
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

LOGO_CODES = {
    "LA": "lar",
    "WAS": "wsh",
}

CODE_ALIASES = {
    "JAC": "JAX",
    "WSH": "WAS",
    "LAR": "LA",
    "STL": "LA",
    "SD": "LAC",
    "OAK": "LV",
}

TEAM_NAMES = {
    code: name
    for name, code in TEAM_CODES.items()
}


def normalize_code(code):
    if pd.isna(code):
        return ""

    code = str(code).strip().upper()

    return CODE_ALIASES.get(
        code,
        code,
    )


def available_seasons():
    seasons = []

    if not GAMES_PATH.exists():
        return seasons

    games = pd.read_csv(
        GAMES_PATH,
        usecols=["season"],
    )

    game_seasons = set(
        games["season"]
        .dropna()
        .astype(int)
    )

    for path in ODDS_DIR.glob(
        "nfl_*_odds.csv"
    ):
        try:
            season = int(
                path.stem.split("_")[1]
            )
        except (ValueError, IndexError):
            continue

        if season in game_seasons:
            seasons.append(season)

    return sorted(
        set(seasons),
        reverse=True,
    )


def load_team_games(season=CURRENT_SEASON):
    season = int(season)

    odds_path = (
        ODDS_DIR
        / f"nfl_{season}_odds.csv"
    )

    if not GAMES_PATH.exists():
        raise FileNotFoundError(
            f"Missing {GAMES_PATH}. "
            "Process your NFL game data first."
        )

    if not odds_path.exists():
        raise FileNotFoundError(
            f"Missing {odds_path}. "
            "Download that season's odds first."
        )

    games = pd.read_csv(
        GAMES_PATH
    )

    odds = pd.read_csv(
        odds_path
    )

    games = games.loc[
        games["season"] == season
    ].copy()

    if games.empty:
        return pd.DataFrame()

    games["home_code"] = (
        games["home_team"]
        .map(TEAM_CODES)
    )

    games["away_code"] = (
        games["away_team"]
        .map(TEAM_CODES)
    )

    if (
        games["home_code"].isna().any()
        or games["away_code"].isna().any()
    ):
        missing = set(
            games.loc[
                games["home_code"].isna(),
                "home_team",
            ]
        ) | set(
            games.loc[
                games["away_code"].isna(),
                "away_team",
            ]
        )

        raise ValueError(
            "Unrecognized teams: "
            + ", ".join(sorted(missing))
        )

    games["home_code"] = (
        games["home_code"]
        .map(normalize_code)
    )

    games["away_code"] = (
        games["away_code"]
        .map(normalize_code)
    )

    games["match_key"] = (
        games["season"]
        .astype(int)
        .astype(str)
        + "_"
        + games["week"]
        .astype(int)
        .astype(str)
        .str.zfill(2)
        + "_"
        + games["away_code"]
        + "_"
        + games["home_code"]
    )

    odds = odds.copy()

    odds["away_code"] = (
        odds["away_team"]
        .map(normalize_code)
    )

    odds["home_code"] = (
        odds["home_team"]
        .map(normalize_code)
    )

    odds["match_key"] = (
        str(season)
        + "_"
        + odds["week"]
        .astype(int)
        .astype(str)
        .str.zfill(2)
        + "_"
        + odds["away_code"]
        + "_"
        + odds["home_code"]
    )

    odds["spread_line"] = (
        pd.to_numeric(
            odds["spread_line"],
            errors="coerce",
        )
    )

    merged = games.merge(
        odds[
            [
                "match_key",
                "spread_line",
            ]
        ],
        on="match_key",
        how="left",
        validate="one_to_one",
    )

    merged = merged.dropna(
        subset=[
            "spread_line",
            "home_score",
            "away_score",
        ]
    )

    if merged.empty:
        return pd.DataFrame()

    rows = []

    for _, game in merged.iterrows():
        home_margin = (
            float(game["home_score"])
            - float(game["away_score"])
        )

        # NFLverse spread_line:
        # Positive means home team is favored.
        # Negative means away team is favored.
        #
        # A conventional betting line has
        # the opposite sign for the favorite.
        home_spread = -float(
            game["spread_line"]
        )

        away_spread = -home_spread

        for location in (
            "home",
            "away",
        ):
            is_home = location == "home"

            team = game[
                "home_team"
                if is_home
                else "away_team"
            ]

            opponent = game[
                "away_team"
                if is_home
                else "home_team"
            ]

            points_for = int(
                game[
                    "home_score"
                    if is_home
                    else "away_score"
                ]
            )

            points_against = int(
                game[
                    "away_score"
                    if is_home
                    else "home_score"
                ]
            )

            margin = (
                home_margin
                if is_home
                else -home_margin
            )

            sportsbook_spread = (
                home_spread
                if is_home
                else away_spread
            )

            spread_performance = (
                margin + sportsbook_spread
            )

            if spread_performance > 0:
                ats_result = "W"
            elif spread_performance < 0:
                ats_result = "L"
            else:
                ats_result = "P"

            if margin > 0:
                result = "W"
            elif margin < 0:
                result = "L"
            else:
                result = "T"

            rows.append({
                "season": season,
                "week": int(
                    game["week"]
                ),
                "date": str(
                    game["date"]
                )[:10],
                "game_id": str(
                    game["game_id"]
                ),
                "team": team,
                "team_code": (
                    game["home_code"]
                    if is_home
                    else game["away_code"]
                ),
                "opponent": opponent,
                "opponent_code": (
                    game["away_code"]
                    if is_home
                    else game["home_code"]
                ),
                "location": location,
                "points_for": points_for,
                "points_against": points_against,
                "actual_margin": margin,
                "sportsbook_spread": (
                    sportsbook_spread
                ),
                "spread_performance": (
                    spread_performance
                ),
                "result": result,
                "ats_result": ats_result,
            })

    return pd.DataFrame(
        rows
    ).sort_values(
        ["week", "date", "team"]
    ).reset_index(
        drop=True
    )


def get_team_trends(
    season=CURRENT_SEASON,
):
    games = load_team_games(
        season
    )

    if games.empty:
        return []

    trends = []

    for team, group in games.groupby(
        "team"
    ):
        wins = int(
            (group["result"] == "W").sum()
        )

        losses = int(
            (group["result"] == "L").sum()
        )

        ties = int(
            (group["result"] == "T").sum()
        )

        ats_wins = int(
            (group["ats_result"] == "W").sum()
        )

        ats_losses = int(
            (group["ats_result"] == "L").sum()
        )

        ats_pushes = int(
            (group["ats_result"] == "P").sum()
        )

        decisions = (
            ats_wins + ats_losses
        )

        trends.append({
            "team": team,
            "code": TEAM_CODES[team],
            "games": int(len(group)),
            "record": (
                f"{wins}-{losses}-{ties}"
            ),
            "ats_record": (
                f"{ats_wins}-{ats_losses}-{ats_pushes}"
            ),
            "ats_win_pct": round(
                100 * ats_wins / decisions,
                1,
            ) if decisions else 0.0,
            "average_sportsbook_spread": round(
                float(
                    group[
                        "sportsbook_spread"
                    ].mean()
                ),
                2,
            ),
            "average_actual_margin": round(
                float(
                    group[
                        "actual_margin"
                    ].mean()
                ),
                2,
            ),
            "average_spread_performance": round(
                float(
                    group[
                        "spread_performance"
                    ].mean()
                ),
                2,
            ),
            "average_points_scored": round(
                float(
                    group[
                        "points_for"
                    ].mean()
                ),
                2,
            ),
            "average_points_allowed": round(
                float(
                    group[
                        "points_against"
                    ].mean()
                ),
                2,
            ),
        })

    return sorted(
        trends,
        key=lambda item: (
            -item["ats_win_pct"],
            item["team"],
        ),
    )


if __name__ == "__main__":
    seasons = available_seasons()

    print(
        "Available seasons:",
        seasons,
    )

    print()

    for season in seasons:
        games = load_team_games(
            season
        )

        teams = get_team_trends(
            season
        )

        print(
            f"{season}: "
            f"{len(games) // 2} games, "
            f"{len(teams)} teams"
        )
