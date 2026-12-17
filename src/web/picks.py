from datetime import date, datetime, timedelta
from html import escape
from zoneinfo import ZoneInfo

from src.services.schedule import get_nfl_games, get_nhl_games


CENTRAL = ZoneInfo("America/Chicago")


def get_team(game, home_away):
    competition = game["competitions"][0]

    return next(
        competitor
        for competitor in competition["competitors"]
        if competitor["homeAway"] == home_away
    )


def build_game_card(game, league):
    away = get_team(game, "away")
    home = get_team(game, "home")

    away_team = away["team"]
    home_team = home["team"]

    away_logo = escape(away_team.get("logo", ""), quote=True)
    home_logo = escape(home_team.get("logo", ""), quote=True)
    away_name = escape(away_team["displayName"], quote=True)
    home_name = escape(home_team["displayName"], quote=True)
    away_abbr = escape(away_team["abbreviation"])
    home_abbr = escape(home_team["abbreviation"])

    game_time = datetime.fromisoformat(
        game["date"].replace("Z", "+00:00")
    ).astimezone(CENTRAL)

    time_display = game_time.strftime("%I:%M %p CT").lstrip("0")
    game_id = escape(str(game["id"]), quote=True)

    return f"""
        <a class="game-card" href="/{league}/{game_id}/report">
            <div class="matchup">
                <div class="team">
                    <img src="{away_logo}" alt="{away_name}">
                    <span>{away_abbr}</span>
                </div>
                <span class="versus">VS</span>
                <div class="team">
                    <img src="{home_logo}" alt="{home_name}">
                    <span>{home_abbr}</span>
                </div>
            </div>
            <div class="game-time">{time_display}</div>
            <div class="card-action">View prediction <span aria-hidden="true">→</span></div>
        </a>
    """


def build_league_section(title, games, league):
    if not games:
        return ""

    cards = "".join(build_game_card(game, league) for game in games)

    return f"""
        <section class="league-section" data-league="{league}">
            <div class="section-heading">
                <h2>{title} <span class="league-count">{len(games)} {'game' if len(games) == 1 else 'games'}</span></h2>
            </div>
            <div class="games">{cards}</div>
        </section>
    """


def build_league_filters(nfl_games, nhl_games):
    leagues = []

    if nhl_games:
        leagues.append(("nhl", "NHL"))

    if nfl_games:
        leagues.append(("nfl", "NFL"))

    if len(leagues) <= 1:
        return ""

    buttons = """
        <button class="filter-button active" type="button"
                aria-pressed="true" onclick="filterLeague('all', this)">
            All Games
        </button>
    """

    for league, label in leagues:
        buttons += f"""
            <button class="filter-button" type="button"
                    aria-pressed="false"
                    onclick="filterLeague('{league}', this)">
                {label}
            </button>
        """

    return f'<div class="filters" aria-label="League filters">{buttons}</div>'


def build_date_picker(selected_date):
    previous_date = selected_date - timedelta(days=1)
    next_date = selected_date + timedelta(days=1)

    return f"""
        <div class="date-picker">
            <a class="date-arrow" aria-label="Previous day"
               href="/picks?date={previous_date.isoformat()}">←</a>
            <input type="date" id="game-date" aria-label="Select game date"
                   value="{selected_date.isoformat()}"
                   onchange="changeDate(this.value)">
            <a class="date-arrow" aria-label="Next day"
               href="/picks?date={next_date.isoformat()}">→</a>
        </div>
    """


def build_picks_page(selected_date=None):
    if selected_date is None:
        selected_date = date.today()

    nfl_games = get_nfl_games(selected_date)
    nhl_games = get_nhl_games(selected_date)

    date_picker = build_date_picker(selected_date)
    filters = build_league_filters(nfl_games, nhl_games)
    nfl_section = build_league_section("NFL", nfl_games, "nfl")
    nhl_section = build_league_section("NHL", nhl_games, "nhl")

    if not nfl_section and not nhl_section:
        content = f"""
            <div class="empty">
                No NFL or NHL games on {selected_date.strftime('%B %d, %Y')}.
            </div>
        """
    else:
        content = nhl_section + nfl_section

    date_display = selected_date.strftime("%A, %B %d, %Y").replace(" 0", " ")

    return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Picks | Sports Prediction Engine</title>
    <style>
        :root {{
            --bg: #f4f5f7;
            --card: #fff;
            --text: #19212e;
            --muted: #788294;
            --border: #e1e5ec;
            --accent: #304b78;
            --shadow: 0 5px 20px rgba(15, 23, 42, .035);
        }}
        * {{ box-sizing: border-box; }}
        body {{
            margin: 0;
            background: var(--bg);
            color: var(--text);
            font-family: -apple-system, BlinkMacSystemFont,
                "Segoe UI", Roboto, Arial, sans-serif;
        }}
        header {{
            background: #fff;
            border-bottom: 1px solid var(--border);
        }}
        .header-inner {{
            max-width: 1280px;
            min-height: 58px;
            padding: 12px 24px;
            margin: auto;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 15px;
        }}
        .brand {{
            color: var(--text);
            text-decoration: none;
            font-weight: 850;
            letter-spacing: -.4px;
            font-size: 15px;
        }}
        .brand span {{ color: var(--muted); font-weight: 500; }}
        .nav {{ display: flex; gap: 20px; align-items: center; }}
        .nav a {{
            color: var(--accent);
            text-decoration: none;
            font-size: 13px;
            font-weight: 800;
        }}
        .nav a.active {{ color: var(--text); }}
        .nav a:hover {{ text-decoration: underline; }}
        main {{ max-width: 1280px; margin: auto; padding: 24px 24px 55px; }}
        .eyebrow {{
            font-size: 11px;
            font-weight: 850;
            color: var(--accent);
            letter-spacing: 1.4px;
            text-transform: uppercase;
        }}
        h1 {{
            font-size: clamp(26px, 4vw, 33px);
            letter-spacing: -1px;
            margin: 9px 0;
        }}
        .intro {{
            color: var(--muted);
            font-size: 14px;
            line-height: 1.6;
            margin: 0 0 17px;
        }}
        .toolbar {{
            background: var(--card);
            border: 1px solid var(--border);
            border-radius: 11px;
            padding: 14px 17px;
            margin-bottom: 20px;
            box-shadow: var(--shadow);
        }}
        .toolbar-label {{
            display: block;
            margin-bottom: 9px;
            color: var(--muted);
            font-size: 11px;
            font-weight: 800;
            text-transform: uppercase;
            letter-spacing: .5px;
        }}
        .date-picker {{ display: flex; align-items: center; gap: 9px; }}
        .date-picker input, .date-arrow {{
            height: 38px;
            background: #fff;
            color: var(--text);
            border: 1px solid var(--border);
            border-radius: 8px;
            font-family: inherit;
        }}
        .date-picker input {{ padding: 9px 12px; font-size: 14px; }}
        .date-arrow {{
            width: 38px;
            display: flex;
            align-items: center;
            justify-content: center;
            text-decoration: none;
            font-size: 19px;
            font-weight: 700;
        }}
        .date-arrow:hover, .filter-button:hover {{ background: #f6f8fb; }}
        .filters {{ display: flex; gap: 9px; flex-wrap: wrap; margin-top: 12px; }}
        .filter-button {{
            min-height: 33px;
            border: 1px solid var(--border);
            background: #fff;
            color: var(--accent);
            padding: 6px 12px;
            border-radius: 8px;
            cursor: pointer;
            font-family: inherit;
            font-size: 12px;
            font-weight: 800;
        }}
        .filter-button.active {{
            background: var(--accent);
            border-color: var(--accent);
            color: #fff;
        }}
        .league-section {{ margin-bottom: 25px; }}
        .section-heading {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin: 0 0 11px;
            gap: 12px;
        }}
        h2 {{ font-size: 17px; letter-spacing: -.4px; margin: 0; display: flex; gap: 9px; align-items: baseline; }}
        .league-count {{ font-size: 12px; font-weight: 600; color: var(--muted); letter-spacing: 0; }}
        .section-heading small {{ color: var(--muted); font-size: 12px; }}
        .games {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(205px, 1fr));
            gap: 11px;
        }}
        .game-card {{
            display: block;
            background: var(--card);
            border: 1px solid var(--border);
            border-radius: 11px;
            padding: 14px 14px 11px;
            color: var(--text);
            text-decoration: none;
            box-shadow: var(--shadow);
            transition: transform .15s ease, border-color .15s ease,
                box-shadow .15s ease;
        }}
        .game-card:hover {{
            transform: translateY(-2px);
            border-color: #b8c5d8;
            box-shadow: 0 8px 25px rgba(15, 23, 42, .07);
        }}
        .game-card:focus-visible, .filter-button:focus-visible,
        .date-arrow:focus-visible {{ outline: 2px solid var(--accent); outline-offset: 3px; }}
        .matchup {{
            display: flex;
            justify-content: center;
            align-items: center;
            gap: 14px;
        }}
        .team {{
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 6px;
            min-width: 54px;
            font-size: 14px;
            font-weight: 850;
        }}
        .team img {{ width: 46px; height: 46px; object-fit: contain; }}
        .versus {{
            color: #9ca6b6;
            font-size: 10px;
            font-weight: 850;
            letter-spacing: .7px;
        }}
        .game-time {{
            text-align: center;
            color: var(--muted);
            font-size: 12px;
            font-weight: 650;
            margin-top: 11px;
        }}
        .card-action {{
            border-top: 1px solid var(--border);
            padding-top: 9px;
            margin-top: 11px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            color: var(--accent);
            font-size: 12px;
            font-weight: 800;
        }}
        .empty {{
            padding: 24px;
            background: var(--card);
            border: 1px solid var(--border);
            border-radius: 14px;
            color: var(--muted);
            font-size: 14px;
        }}
        @media (max-width: 600px) {{
            .header-inner {{ padding: 15px 12px; flex-wrap: wrap; }}
            .nav {{ gap: 15px; }}
            main {{ padding: 24px 12px 50px; }}
            .toolbar {{ padding: 13px; }}
            .date-picker input {{ min-width: 0; flex: 1; }}
            .games {{ grid-template-columns: 1fr; }}
            .game-card {{ padding: 14px 13px 11px; }}
        }}
    </style>
</head>
<body>
    <header>
        <div class="header-inner">
            <a class="brand" href="/picks">SPORTS <span>/ PREDICTION ENGINE</span></a>
            <nav class="nav" aria-label="Main navigation">
                <a href="/picks" class="active" aria-current="page">Picks</a>
                <a href="/nfl/trends">NFL Trends</a>
                <a href="/nhl/trends">NHL Trends</a>
                <a href="/performance">Performance</a>
</nav>
        </div>
    </header>

    <main>
        <div class="eyebrow">Prediction Engine / Daily Slate</div>
        <h1>Picks</h1>
        <p class="intro">{date_display} · Select a matchup to view its prediction report.</p>

        <section class="toolbar">
            <label class="toolbar-label" for="game-date">Game Date</label>
            {date_picker}
            {filters}
        </section>

        {content}
    </main>

    <script>
        function changeDate(value) {{
            if (value) window.location.href = "/picks?date=" + value;
        }}
        function filterLeague(league, button) {{
            document.querySelectorAll(".filter-button").forEach(element => {{
                const active = element === button;
                element.classList.toggle("active", active);
                element.setAttribute("aria-pressed", String(active));
            }});
            document.querySelectorAll(".league-section").forEach(section => {{
                section.style.display =
                    league === "all" || section.dataset.league === league
                        ? "" : "none";
            }});
        }}
    </script>
</body>
</html>
    """
