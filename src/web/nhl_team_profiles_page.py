
from html import escape

import pandas as pd

from src.analytics.nhl.profile_service import (
    PERIOD_FILE,
    get_team_profile,
)


SITUATION_LABELS = {
    "down_2_plus": "Trailing by 2+",
    "down_1": "Trailing by 1",
    "tied": "Tied",
    "up_1": "Leading by 1",
    "up_2_plus": "Leading by 2+",
}


def pct(value):
    return "—" if value is None else f"{value:.1f}%"


def number(value):
    return f"{value:.2f}"


def get_teams_and_seasons():
    df = pd.read_csv(PERIOD_FILE)

    teams = sorted(
        df["team"].dropna().unique().tolist()
    )

    seasons = sorted(
        df["season"].dropna().astype(int).unique().tolist(),
        reverse=True,
    )

    return teams, seasons


def select_options(values, selected, labels=None):
    options = []
    labels = labels or {}

    for value in values:
        selected_attr = (
            " selected"
            if str(value) == str(selected)
            else ""
        )

        safe_value = escape(str(value), quote=True)
        label = escape(str(labels.get(value, value)))

        options.append(
            f'<option value="{safe_value}"{selected_attr}>'
            f"{label}</option>"
        )

    return "\n".join(options)


def period_cards(profile):
    cards = []

    for team_period, league_period in zip(
        profile["periods"],
        profile["league_periods"],
    ):
        period = team_period["period"]

        scored = team_period["goals_scored_per_game"]
        allowed = team_period["goals_allowed_per_game"]
        differential = team_period["goal_differential_per_game"]

        league_scored = league_period["goals_scored_per_game"]
        difference = scored - league_scored

        difference_class = (
            "positive" if difference >= 0 else "negative"
        )

        differential_class = (
            "positive" if differential >= 0 else "negative"
        )

        cards.append(f"""
        <article class="period-card">

            <div class="card-top">
                <h3>Period {period}</h3>
                <span class="card-badge">REGULATION</span>
            </div>

            <div class="metric-label">
                GOALS SCORED PER GAME
            </div>

            <div class="main-stat">
                {number(scored)}
            </div>

            <div class="league-comparison">
                <span>
                    NHL Average:
                    <strong>{number(league_scored)}</strong>
                </span>

                <span class="{difference_class}">
                    {difference:+.2f} vs NHL
                </span>
            </div>

            <div class="stat-divider"></div>

            <div class="period-stat-grid">

                <div class="mini-stat">
                    <span>GOALS ALLOWED / GAME</span>
                    <strong>{number(allowed)}</strong>
                </div>

                <div class="mini-stat">
                    <span>GOAL DIFFERENTIAL</span>
                    <strong class="{differential_class}">
                        {differential:+.2f}
                    </strong>
                </div>

                <div class="mini-stat">
                    <span>SCORED IN PERIOD</span>
                    <strong>
                        {pct(team_period["scored_in_pct"])}
                    </strong>
                </div>

                <div class="mini-stat">
                    <span>OVER 1.5 GOALS</span>
                    <strong>
                        {pct(team_period["over_1_5_pct"])}
                    </strong>
                </div>

            </div>

            <div class="card-footer">
                {team_period["games"]} games analyzed
            </div>

        </article>
        """)

    return "\n".join(cards)


def game_state_table(rows):
    body = []

    for row in rows:
        situation = SITUATION_LABELS.get(
            row["situation"],
            row["situation"],
        )

        team_pct = row["team_win_pct"]
        league_pct = row["league_win_pct"]

        difference_html = "—"

        if team_pct is not None and league_pct is not None:
            difference = team_pct - league_pct

            difference_class = (
                "positive" if difference >= 0 else "negative"
            )

            difference_html = (
                f'<span class="{difference_class}">'
                f"{difference:+.1f} pp</span>"
            )

        team_games = row["team_games"]

        sample_class = (
            "small-sample" if team_games < 10 else ""
        )

        body.append(f"""
        <tr>
            <td class="situation-name">
                {escape(situation)}
            </td>

            <td>
                {row["team_wins"]}/{team_games}
            </td>

            <td>
                <strong>{pct(team_pct)}</strong>
            </td>

            <td>
                {pct(league_pct)}
            </td>

            <td>
                {difference_html}
            </td>

            <td class="{sample_class}">
                {team_games}
            </td>
        </tr>
        """)

    return f"""
    <div class="table-scroll">
        <table>
            <thead>
                <tr>
                    <th>SITUATION</th>
                    <th>WINS / GAMES</th>
                    <th>TEAM WIN %</th>
                    <th>NHL WIN %</th>
                    <th>VS NHL</th>
                    <th>SAMPLE</th>
                </tr>
            </thead>

            <tbody>
                {''.join(body)}
            </tbody>
        </table>
    </div>
    """


def build_nhl_team_profiles_page(
    team="Washington",
    season=2027,
    recent=10,
    location="all",
):
    profile = get_team_profile(
        team=team,
        season=season,
        recent=recent,
        location=location,
    )

    teams, seasons = get_teams_and_seasons()

    selected_team = profile["team"]
    games = profile["games"]

    season_text = f"{season - 1}–{str(season)[-2:]}"

    team_options = select_options(
        teams,
        selected_team,
    )

    season_options = select_options(
        seasons,
        season,
        {
            value: f"{value - 1}–{str(value)[-2:]}"
            for value in seasons
        },
    )

    recent_options = select_options(
        ["all", 3, 5, 10, 20, 30],
        recent if recent is not None else "all",
        {
            "all": "Full Season",
            3: "Last 3",
            5: "Last 5",
            10: "Last 10",
            20: "Last 20",
            30: "Last 30",
        },
    )

    location_options = select_options(
        ["all", "home", "away"],
        location,
        {
            "all": "All Games",
            "home": "Home",
            "away": "Away",
        },
    )

    period_html = period_cards(profile)

    first_period_html = game_state_table(
        profile["game_states"]["after_period_1"]
    )

    second_period_html = game_state_table(
        profile["game_states"]["after_period_2"]
    )

    sample_label = (
        f"Last {recent}"
        if recent is not None
        else "Full Season"
    )

    return f"""
<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta
        name="viewport"
        content="width=device-width, initial-scale=1"
    >

    <title>
        NHL Team Intelligence — {escape(selected_team)}
    </title>

    <style>
        :root {{
            color-scheme: light;

            --background: #f3f4f6;
            --surface: #ffffff;
            --text: #202633;
            --muted: #7d8595;
            --navy: #304b76;
            --navy-dark: #263c60;
            --border: #dce0e5;
            --green: #16845c;
            --red: #c4434b;

            --radius: 16px;
            --shadow: 0 4px 14px rgba(24, 33, 52, 0.035);
        }}

        * {{
            box-sizing: border-box;
        }}

        body {{
            margin: 0;
            background: var(--background);
            color: var(--text);
            font-family:
                -apple-system,
                BlinkMacSystemFont,
                "Segoe UI",
                Arial,
                sans-serif;
            line-height: 1.5;
        }}

        a {{
            color: inherit;
            text-decoration: none;
        }}

        /* NAVIGATION */

        .topbar {{
            background: #ffffff;
            border-bottom: 1px solid var(--border);
            width: 100%;
        }}

        .topbar-inner {{
            max-width: 1440px;
            margin: 0 auto;
            padding: 24px 32px;

            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 24px;
        }}

        .brand {{
            font-size: 19px;
            font-weight: 800;
            letter-spacing: -0.6px;
            white-space: nowrap;
        }}

        .brand strong {{
            color: #202633;
        }}

        .brand span {{
            color: var(--muted);
        }}

        .nav-links {{
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 30px;
        }}

        .nav-links a {{
            color: var(--navy);
            font-size: 17px;
            font-weight: 750;
            white-space: nowrap;
        }}

        .nav-links a:hover {{
            color: #202633;
        }}

        .nav-links a.active {{
            color: #202633;
        }}

        /* PAGE LAYOUT */

        .container {{
            width: calc(100% - 64px);
            max-width: 1440px;
            margin: 0 auto;
            padding: 32px 0 90px;
        }}

        .eyebrow {{
            color: var(--navy);
            font-size: 14px;
            font-weight: 850;
            letter-spacing: 2px;
            text-transform: uppercase;
        }}

        .hero {{
            margin-bottom: 27px;
        }}

        h1 {{
            margin: 9px 0 12px;
            font-size: clamp(35px, 4vw, 45px);
            line-height: 1.15;
            letter-spacing: -1.5px;
            font-weight: 800;
        }}

        h2 {{
            margin: 0;
            font-size: 24px;
            font-weight: 800;
            letter-spacing: -0.5px;
        }}

        h3 {{
            margin: 0;
            font-size: 19px;
            font-weight: 800;
        }}

        p {{
            margin: 0;
            color: var(--muted);
        }}

        .hero-description {{
            font-size: 18px;
        }}

        /* FILTERS */

        .filter-panel {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: var(--radius);
            box-shadow: var(--shadow);

            padding: 24px;
            margin: 25px 0 32px;
        }}

        .panel-title {{
            color: var(--muted);
            font-size: 14px;
            letter-spacing: 1px;
            font-weight: 850;
            margin-bottom: 15px;
        }}

        .filters {{
            display: grid;
            grid-template-columns: 2fr 1fr 1fr 1fr auto;
            gap: 14px;
            align-items: end;
        }}

        .filter-field label {{
            display: block;
            margin-bottom: 8px;
            color: var(--muted);
            font-size: 12px;
            font-weight: 800;
            letter-spacing: 0.7px;
            text-transform: uppercase;
        }}

        select {{
            width: 100%;
            min-height: 47px;
            padding: 0 13px;

            background: #ffffff;
            color: var(--text);
            border: 1px solid var(--border);
            border-radius: 9px;

            font: inherit;
            font-size: 14px;
            font-weight: 600;
            cursor: pointer;
        }}

        select:focus {{
            outline: 2px solid var(--navy);
            outline-offset: 2px;
        }}

        .apply-button {{
            min-height: 47px;
            padding: 0 22px;

            background: var(--navy);
            color: #ffffff;
            border: 0;
            border-radius: 9px;

            font: inherit;
            font-size: 14px;
            font-weight: 800;
            cursor: pointer;
        }}

        .apply-button:hover {{
            background: var(--navy-dark);
        }}

        /* SECTIONS */

        .section {{
            margin-top: 36px;
        }}

        .section-header {{
            margin-bottom: 17px;
        }}

        .section-header p {{
            margin-top: 5px;
            font-size: 15px;
        }}

        .team-summary {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: var(--radius);
            box-shadow: var(--shadow);
            padding: 24px;
        }}

        .team-summary-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 15px;
            flex-wrap: wrap;
        }}

        .team-summary-header p {{
            margin-top: 4px;
        }}

        .season-tag {{
            border: 1px solid var(--border);
            border-radius: 9px;
            padding: 8px 13px;
            font-size: 14px;
            font-weight: 800;
            color: var(--navy);
        }}

        .summary-stats {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 18px;
            margin-top: 24px;
            padding-top: 21px;
            border-top: 1px solid var(--border);
        }}

        .summary-stat span {{
            display: block;
            color: var(--muted);
            font-size: 12px;
            font-weight: 800;
            letter-spacing: 0.7px;
        }}

        .summary-stat strong {{
            display: block;
            font-size: 23px;
            font-weight: 800;
            margin-top: 3px;
        }}

        /* PERIOD CARDS */

        .period-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 16px;
        }}

        .period-card {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: var(--radius);
            box-shadow: var(--shadow);
            padding: 23px;
        }}

        .card-top {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 10px;
            margin-bottom: 26px;
        }}

        .card-badge {{
            padding: 5px 9px;
            border: 1px solid var(--border);
            border-radius: 7px;
            color: var(--muted);
            font-size: 10px;
            font-weight: 850;
            letter-spacing: 0.5px;
        }}

        .metric-label {{
            color: var(--muted);
            font-size: 12px;
            font-weight: 850;
            letter-spacing: 0.8px;
        }}

        .main-stat {{
            font-size: 45px;
            line-height: 1.2;
            font-weight: 850;
            letter-spacing: -1.5px;
            margin: 7px 0 8px;
        }}

        .league-comparison {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 12px;
            flex-wrap: wrap;
            font-size: 13px;
            color: var(--muted);
        }}

        .league-comparison strong {{
            color: var(--text);
        }}

        .positive {{
            color: var(--green) !important;
            font-weight: 800;
        }}

        .negative {{
            color: var(--red) !important;
            font-weight: 800;
        }}

        .stat-divider {{
            height: 1px;
            background: var(--border);
            margin: 22px 0;
        }}

        .period-stat-grid {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 21px 12px;
        }}

        .mini-stat span {{
            display: block;
            font-size: 10px;
            font-weight: 800;
            letter-spacing: 0.35px;
            color: var(--muted);
        }}

        .mini-stat strong {{
            display: block;
            margin-top: 5px;
            font-size: 21px;
            font-weight: 850;
        }}

        .card-footer {{
            margin-top: 24px;
            padding-top: 15px;
            border-top: 1px solid var(--border);
            color: var(--muted);
            font-size: 12px;
        }}

        /* GAME-STATE TABLES */

        .table-card {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: var(--radius);
            box-shadow: var(--shadow);
            padding: 23px;
            margin-bottom: 18px;
        }}

        .table-card h3 {{
            margin-bottom: 17px;
        }}

        .table-scroll {{
            overflow-x: auto;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
            text-align: left;
            font-size: 14px;
        }}

        th {{
            color: var(--muted);
            font-size: 11px;
            font-weight: 850;
            letter-spacing: 0.6px;
        }}

        th, td {{
            padding: 15px 13px;
            border-bottom: 1px solid #e8ebef;
            white-space: nowrap;
        }}

        th:first-child,
        td:first-child {{
            padding-left: 0;
        }}

        tbody tr:last-child td {{
            border-bottom: none;
        }}

        tbody tr:hover {{
            background: #f8f9fb;
        }}

        .situation-name {{
            font-weight: 750;
        }}

        .small-sample {{
            color: var(--muted);
        }}

        .footer-note {{
            margin-top: 29px;
            padding-top: 18px;
            border-top: 1px solid var(--border);
            color: var(--muted);
            font-size: 12px;
            line-height: 1.7;
        }}

        /* RESPONSIVE */

        @media (max-width: 1050px) {{
            .filters {{
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }}

            .period-grid {{
                grid-template-columns: 1fr;
            }}

            .topbar-inner {{
                flex-wrap: wrap;
            }}
        }}

        @media (max-width: 650px) {{
            .container {{
                width: calc(100% - 28px);
                padding-top: 24px;
            }}

            .topbar-inner {{
                padding: 18px 15px;
            }}

            .brand {{
                font-size: 17px;
            }}

            .nav-links {{
                gap: 15px;
            }}

            .nav-links a {{
                font-size: 13px;
            }}

            .filters {{
                grid-template-columns: 1fr;
            }}

            .summary-stats {{
                grid-template-columns: 1fr;
            }}

            .filter-panel,
            .period-card,
            .table-card,
            .team-summary {{
                padding: 17px;
            }}

            h1 {{
                font-size: 35px;
            }}
        }}
    </style>
</head>

<body>

    <header class="topbar">
        <div class="topbar-inner">

            <a class="brand" href="/picks">
                <strong>SPORTS</strong>
                <span>/ PREDICTION ENGINE</span>
            </a>

            <nav class="nav-links">
                <a href="/picks">Picks</a>
                <a href="/nfl/trends">NFL Trends</a>
                <a href="/nhl/trends">NHL Trends</a>
                <a href="/performance">Performance</a>
                <a class="active" href="/nhl/teams">
                    NHL Teams
                </a>
            </nav>

        </div>
    </header>

    <main class="container">

        <header class="hero">
            <div class="eyebrow">
                PREDICTION ENGINE / TEAM RESEARCH
            </div>

            <h1>NHL Team Intelligence</h1>

            <p class="hero-description">
                Period scoring, situational performance,
                and historical team tendencies.
            </p>
        </header>

        <div class="filter-panel">
            <div class="panel-title">
                TEAM RESEARCH FILTERS
            </div>

            <form
                class="filters"
                method="get"
                action="/nhl/teams"
            >

                <div class="filter-field">
                    <label for="team">TEAM</label>

                    <select id="team" name="team">
                        {team_options}
                    </select>
                </div>

                <div class="filter-field">
                    <label for="season">SEASON</label>

                    <select id="season" name="season">
                        {season_options}
                    </select>
                </div>

                <div class="filter-field">
                    <label for="recent">RECENT GAMES</label>

                    <select id="recent" name="recent">
                        {recent_options}
                    </select>
                </div>

                <div class="filter-field">
                    <label for="location">LOCATION</label>

                    <select id="location" name="location">
                        {location_options}
                    </select>
                </div>

                <button class="apply-button" type="submit">
                    Apply Filters
                </button>

            </form>
        </div>

        <section class="section">
            <div class="section-header">
                <div class="eyebrow">
                    TEAM OVERVIEW
                </div>
            </div>

            <div class="team-summary">

                <div class="team-summary-header">
                    <div>
                        <h2>{escape(selected_team)}</h2>

                        <p>
                            Performance breakdown for
                            the selected sample.
                        </p>
                    </div>

                    <span class="season-tag">
                        {season_text}
                    </span>
                </div>

                <div class="summary-stats">

                    <div class="summary-stat">
                        <span>GAMES ANALYZED</span>
                        <strong>{games}</strong>
                    </div>

                    <div class="summary-stat">
                        <span>LOCATION</span>
                        <strong>
                            {escape(location.title())}
                        </strong>
                    </div>

                    <div class="summary-stat">
                        <span>GAME SAMPLE</span>
                        <strong>{sample_label}</strong>
                    </div>

                </div>
            </div>
        </section>

        <section class="section">

            <div class="section-header">
                <div class="eyebrow">
                    PERIOD ANALYTICS
                </div>

                <h2>Scoring by Period</h2>

                <p>
                    Team scoring averages compared with
                    the NHL season average.
                    Regulation periods only.
                </p>
            </div>

            <div class="period-grid">
                {period_html}
            </div>

        </section>

        <section class="section">

            <div class="section-header">
                <div class="eyebrow">
                    SITUATIONAL ANALYTICS
                </div>

                <h2>Game-State Performance</h2>

                <p>
                    Win rates based on the scoreboard
                    after the first and second periods.
                </p>
            </div>

            <article class="table-card">
                <h3>After the First Period</h3>
                {first_period_html}
            </article>

            <article class="table-card">
                <h3>After the Second Period</h3>
                {second_period_html}
            </article>

        </section>

        <p class="footer-note">
            NHL averages use the selected season.
            Team statistics reflect the selected filters.
            Win percentages include overtime and shootout results.
            Period scoring excludes overtime.
            Differences in win percentage are shown in
            percentage points (pp).
            Small samples may produce volatile percentages.
            These statistics describe historical performance
            and do not guarantee future results.
        </p>

    </main>

</body>
</html>
"""


if __name__ == "__main__":
    html = build_nhl_team_profiles_page()
    print(f"Generated {len(html):,} characters of HTML.")
