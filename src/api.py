
from datetime import date

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from src.analytics.nhl.profile_service import get_team_profile
from src.collectors.nhl_odds import evaluate_game_lines
from src.nfl_prediction import get_nfl_prediction
from src.nhl_prediction import get_nhl_prediction

from src.web.nfl_trends_page import build_nfl_trends_page
from src.web.nhl_trends_page import build_nhl_trends_page
from src.web.performance_page import build_performance_page
from src.web.picks import build_picks_page
from src.web.reports import build_nfl_report, build_nhl_report
from src.web.nhl_team_profiles_page import build_nhl_team_profiles_page
from src.web.nhl_league_rankings_page import build_nhl_league_rankings_page


app = FastAPI(title="Sports Prediction Engine")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://tylersherrick.github.io",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"status": "Sports Prediction Engine running"}


@app.get("/picks", response_class=HTMLResponse)
def picks(
    selected_date: date | None = Query(
        default=None,
        alias="date",
    ),
):
    try:
        return build_picks_page(selected_date)
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


@app.get("/performance", response_class=HTMLResponse)
def performance():
    try:
        return build_performance_page()
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


@app.get("/nfl/trends", response_class=HTMLResponse)
def nfl_trends():
    try:
        return build_nfl_trends_page()
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


@app.get("/nfl/{game_id}")
def nfl_prediction(game_id: str):
    try:
        return get_nfl_prediction(game_id)
    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


@app.get("/nhl/trends", response_class=HTMLResponse)
def nhl_trends():
    return build_nhl_trends_page()


@app.get("/nhl/teams", response_class=HTMLResponse)
def nhl_teams(
    team: str = Query(default="Washington"),
    season: int = Query(default=2027),
    recent: str = Query(default="10"),
    location: str = Query(default="all"),
):
    try:
        recent_value = (
            None if recent == "all" else int(recent)
        )

        return build_nhl_team_profiles_page(
            team=team,
            season=season,
            recent=recent_value,
            location=location,
        )

    except (ValueError, FileNotFoundError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


# NEW: NHL LEAGUE RANKINGS
@app.get("/nhl/rankings", response_class=HTMLResponse)
def nhl_rankings(
    season: int = Query(default=2027),
    recent: str = Query(default="10"),
    location: str = Query(default="all"),
    period: int = Query(default=2),
    metric: str = Query(default="goals_scored"),
):
    try:
        recent_value = (
            None if recent == "all" else int(recent)
        )

        return build_nhl_league_rankings_page(
            season=season,
            recent=recent_value,
            location=location,
            period=period,
            metric=metric,
        )

    except (ValueError, FileNotFoundError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


# Keep static NHL routes above /nhl/{game_id}.
@app.get("/nhl/team-profile")
def nhl_team_profile(
    team: str = Query(default="Washington", min_length=1),
    season: int = Query(default=2027, ge=2016),
    recent: int | None = Query(default=None, ge=1),
    location: str = Query(
        default="all",
        pattern="^(all|home|away)$",
    ),
):
    try:
        return get_team_profile(
            team=team,
            season=season,
            recent=recent,
            location=location,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


@app.get("/nhl/{game_id}")
def nhl_prediction(game_id: str):
    try:
        prediction = get_nhl_prediction(game_id)

        prediction["market_comparison"] = evaluate_game_lines(
            prediction,
            prediction.get("market_odds"),
        )

        return prediction

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


@app.get(
    "/nhl/{game_id}/report",
    response_class=HTMLResponse,
)
def nhl_report(game_id: str):
    try:
        result = get_nhl_prediction(game_id)

        result["market_comparison"] = evaluate_game_lines(
            result,
            result.get("market_odds"),
        )

        return build_nhl_report(result)

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


@app.get(
    "/nfl/{game_id}/report",
    response_class=HTMLResponse,
)
def nfl_report(game_id: str):
    try:
        result = get_nfl_prediction(game_id)

        return build_nfl_report(result)

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )
