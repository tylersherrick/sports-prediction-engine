
from html import escape
from urllib.parse import urlencode

import pandas as pd

from src.analytics.nhl.league_rankings import get_league_rankings
from src.analytics.nhl.period_stats import OUTPUT_FILE
from src.web.components.navbar import build_navbar, get_navbar_css


METRIC_LABELS = {
    "goals_scored": "Goals Scored / Game",
    "goals_allowed": "Goals Allowed / Game",
    "goal_differential": "Goal Differential / Game",
    "scoring_pct": "Scored in Period %",
    "allowing_pct": "Allowed in Period %",
    "over_1_5_pct": "Over 1.5 Goals %",
}


def get_seasons():
    df = pd.read_csv(OUTPUT_FILE)

    return sorted(
        df["season"].dropna().astype(int).unique().tolist(),
        reverse=True,
    )


def season_label(season):
    return f"{season - 1}–{str(season)[-2:]}"


def select_options(values, selected, labels=None):
    labels = labels or {}
    options = []

    for value in values:
        selected_attr = (
            " selected" if str(value) == str(selected) else ""
        )

        safe_value = escape(str(value), quote=True)
        safe_label = escape(str(labels.get(value, value)))

        options.append(
            f'<option value="{safe_value}"{selected_attr}>'
            f"{safe_label}</option>"
        )

    return "\n".join(options)


def format_metric(value, metric):
    if metric.endswith("_pct"):
        return f"{value:.1f}%"

    if metric == "goal_differential":
        return f"{value:+.2f}"

    return f"{value:.2f}"


def build_rankings_table(result):
    rows = []

    metric = result["metric"]
    season = result["season"]
    recent = result["recent"]
    location = result["location"]

    # Always show scoring, defense, and differential together.
    # The selected ranking metric stays first; don't repeat a column.
    visible_metrics = [metric]

    for companion_metric in (
        "goals_scored",
        "goals_allowed",
        "goal_differential",
    ):
        if companion_metric not in visible_metrics:
            visible_metrics.append(companion_metric)

    for team in result["teams"]:
        rank = team["rank"]
        name = team["team"]
        games = team["games"]
        metric_cells = []

        for displayed_metric in visible_metrics:
            value = team[displayed_metric]
            metric_class = ""

            if displayed_metric == "goal_differential":
                metric_class = (
                    "positive" if value >= 0 else "negative"
                )

            metric_cells.append(f"""
            <td class="metric-value {metric_class}">
                {format_metric(value, displayed_metric)}
            </td>
            """)

        metrics_html = "\n".join(metric_cells)

        rank_class = "top-rank" if rank <= 3 else ""

        profile_params = {
            "team": name,
            "season": season,
            "recent": recent if recent is not None else "all",
            "location": location,
        }

        profile_url = (
            "/nhl/teams?" + urlencode(profile_params)
        )

        rows.append(f"""
        <tr data-team="{escape(name.lower(), quote=True)}">
            <td class="rank-cell {rank_class}">
                {rank}
            </td>

            <td>
                <a
                    class="team-link"
                    href="{escape(profile_url, quote=True)}"
                >
                    {escape(name)}
                </a>
            </td>

            <td>{games}</td>

            {metrics_html}
        </tr>
        """)

    return "\n".join(rows)


def build_nhl_league_rankings_page(
    season=2027,
    recent=10,
    location="all",
    period=2,
    metric="goals_scored",
):
    result = get_league_rankings(
        season=season,
        recent=recent,
        location=location,
        period=period,
        metric=metric,
    )

    seasons = get_seasons()

    season_options = select_options(
        seasons,
        season,
        {value: season_label(value) for value in seasons},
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

    period_options = select_options(
        [0, 1, 2, 3],
        period,
        {
            0: "Full Game",
            1: "1st Period",
            2: "2nd Period",
            3: "3rd Period",
        },
    )

    metric_options = select_options(
        list(METRIC_LABELS),
        metric,
        METRIC_LABELS,
    )

    rows_html = build_rankings_table(result)

    period_names = {
        0: "Full Game",
        1: "1st Period",
        2: "2nd Period",
        3: "3rd Period",
    }
    period_name = period_names[period]
    metric_name = METRIC_LABELS[metric]

    visible_metrics = [metric]

    for companion_metric in (
        "goals_scored",
        "goals_allowed",
        "goal_differential",
    ):
        if companion_metric not in visible_metrics:
            visible_metrics.append(companion_metric)

    metric_headers = {
        "goals_scored": "GF/GAME",
        "goals_allowed": "GA/GAME",
        "goal_differential": "DIFF/GAME",
        "scoring_pct": "SCORED IN %",
        "allowing_pct": "ALLOWED IN %",
        "over_1_5_pct": "OVER 1.5 GOALS %",
    }

    metric_headers_html = "\n".join(
        f"<th>{escape(period_name.upper())} {metric_headers[item]}</th>"
        for item in visible_metrics
    )

    team_count = len(result["teams"])

    navbar_css = get_navbar_css()
    navbar_html = build_navbar("/nhl/rankings")

    return f"""
<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">

    <meta
        name="viewport"
        content="width=device-width, initial-scale=1"
    >

    <title>NHL League Rankings | Sports Prediction Engine</title>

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

        .container {{
            width: calc(100% - 64px);
            max-width: 1180px;
            margin: auto;
            padding: 22px 0 48px;
        }}

        .eyebrow {{
            color: var(--navy);
            font-size: 12px;
            font-weight: 850;
            letter-spacing: 1.5px;
            text-transform: uppercase;
        }}

        h1 {{
            margin: 7px 0 8px;
            font-size: clamp(27px, 3vw, 34px);
            letter-spacing: -1px;
            line-height: 1.2;
        }}

        h2 {{
            margin: 0;
            font-size: 20px;
        }}

        p {{
            margin: 0;
            color: var(--muted);
        }}

        .hero p {{
            font-size: 15px;
        }}

        .tabs {{
            display: flex;
            gap: 8px;
            margin: 14px 0 16px;
            border-bottom: 1px solid var(--border);
        }}

        .tab {{
            padding: 8px 14px;
            color: var(--muted);
            font-size: 14px;
            font-weight: 800;
            border-bottom: 3px solid transparent;
        }}

        .tab.active {{
            color: var(--navy);
            border-bottom-color: var(--navy);
        }}

        .tab:hover {{
            color: var(--navy);
        }}

        .panel {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 15px;
            padding: 16px 18px;
            margin-bottom: 14px;
            box-shadow: 0 4px 14px rgba(24, 33, 52, 0.035);
        }}

        .panel-title {{
            color: var(--muted);
            font-size: 12px;
            font-weight: 850;
            letter-spacing: 1px;
            margin-bottom: 10px;
        }}

        .filters {{
            display: grid;
            grid-template-columns:
                1fr 1fr 1fr 1fr 1.6fr auto;
            gap: 9px;
            align-items: end;
        }}

        label {{
            display: block;
            color: var(--muted);
            font-size: 11px;
            font-weight: 800;
            letter-spacing: 0.7px;
            margin-bottom: 7px;
        }}

        select,
        input {{
            width: 100%;
            height: 39px;
            padding: 0 10px;
            font: inherit;
            font-size: 13px;
            font-weight: 600;
            color: var(--text);
            background: white;
            border: 1px solid var(--border);
            border-radius: 8px;
        }}

        button {{
            height: 39px;
            padding: 0 14px;
            font: inherit;
            font-size: 13px;
            font-weight: 800;
            color: white;
            background: var(--navy);
            border: 0;
            border-radius: 8px;
            cursor: pointer;
        }}

        button:hover {{
            background: var(--navy-dark);
        }}

        .rankings-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 12px;
            margin-bottom: 12px;
        }}

        .rankings-header p {{
            margin-top: 4px;
            font-size: 13px;
        }}

        .search {{
            width: min(220px, 100%);
        }}

        .table-wrap {{
            max-height: 490px;
            overflow: auto;
            border: 1px solid var(--border);
            border-radius: 9px;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
            text-align: left;
            font-size: 13px;
        }}

        thead th {{
            position: sticky;
            top: 0;
            z-index: 1;
            background: #f7f8fa;
            color: var(--muted);
            font-size: 11px;
            font-weight: 850;
            letter-spacing: 0.6px;
        }}

        th,
        td {{
            padding: 9px 11px;
            border-bottom: 1px solid #e9ecf0;
        }}

        tbody tr[hidden] {{
            display: none;
        }}

        tbody tr:last-child td {{
            border-bottom: 0;
        }}

        tbody tr:hover {{
            background: #f8f9fb;
        }}

        .rank-cell {{
            width: 62px;
            font-weight: 800;
            color: var(--muted);
        }}

        .top-rank {{
            color: var(--navy);
        }}

        .team-link {{
            color: var(--navy);
            font-weight: 800;
        }}

        .team-link:hover {{
            text-decoration: underline;
        }}

        .metric-value {{
            font-size: 15px;
            font-weight: 850;
        }}

        .positive {{
            color: var(--green);
        }}

        .negative {{
            color: var(--red);
        }}

        .note {{
            font-size: 12px;
            color: var(--muted);
            margin-top: 10px;
        }}

        @media (max-width: 1100px) {{
            .filters {{
                grid-template-columns: repeat(3, 1fr);
            }}
        }}

        @media (max-width: 650px) {{
            .container {{
                width: calc(100% - 28px);
                padding-top: 23px;
            }}

            .filters {{
                grid-template-columns: 1fr 1fr;
            }}

            .panel {{
                padding: 15px;
            }}

            .rankings-header {{
                align-items: stretch;
            }}

            .search {{
                width: 100%;
            }}

            th,
            td {{
                padding: 9px 8px;
            }}
        }}

        {navbar_css}

        /* SHARED RESEARCH PAGE SCALE — SAME VALUES ON BOTH PAGES */
        .container {{
            width: calc(100% - 64px);
            max-width: 1180px;
            margin: 0 auto;
            padding: 22px 0 48px;
        }}

        .hero {{
            margin: 0;
        }}

        .eyebrow {{
            color: var(--navy);
            font-size: 12px;
            font-weight: 850;
            letter-spacing: 1.5px;
            text-transform: uppercase;
        }}

        h1 {{
            margin: 7px 0 8px;
            font-size: clamp(27px, 3vw, 32px);
            font-weight: 800;
            line-height: 1.2;
            letter-spacing: -1px;
        }}

        .hero p, .hero-description {{
            margin: 0;
            font-size: 15px;
            line-height: 1.5;
            color: var(--muted);
        }}

        .tabs, .research-tabs {{
            display: flex;
            gap: 8px;
            margin: 18px 0 20px;
            border-bottom: 1px solid var(--border);
        }}

        .tab, .research-tab {{
            padding: 9px 16px;
            color: var(--muted);
            font-size: 14px;
            font-weight: 800;
            border-bottom: 3px solid transparent;
        }}

        .tab.active, .research-tab.active {{
            color: var(--navy);
            border-bottom-color: var(--navy);
        }}

        .filter-panel, .panel {{
            padding: 18px 20px;
        }}

        .filter-panel {{
            margin: 0 0 18px;
        }}

        .panel {{
            margin-bottom: 18px;
        }}

        .panel-title {{
            font-size: 12px;
            font-weight: 850;
            letter-spacing: 1px;
            margin-bottom: 12px;
        }}

        .filter-field label, .filters label {{
            font-size: 11px;
            font-weight: 800;
            letter-spacing: .7px;
            margin-bottom: 6px;
        }}

        .filters select, .filters button {{
            min-height: 41px;
            height: 41px;
            font-size: 13px;
        }}

        @media (max-width: 650px) {{
            .container {{
                width: calc(100% - 28px);
                padding-top: 20px;
            }}
            h1 {{
                font-size: 27px;
            }}
            .filter-panel, .panel {{
                padding: 16px;
            }}
        }}
    </style>
</head>

<body>
    {navbar_html}

    <main class="container">

        <header class="hero">
            <div class="eyebrow">
                PREDICTION ENGINE / NHL RESEARCH
            </div>

            <h1>NHL League Rankings</h1>

            <p>
                Compare teams across scoring periods,
                recent form, and game situations.
            </p>
        </header>

        <nav class="tabs">
            <a class="tab" href="/nhl/teams">
                Team Research
            </a>

            <a class="tab active" href="/nhl/rankings">
                League Rankings
            </a>
        </nav>

        <section class="panel">
            <div class="panel-title">
                RANKING FILTERS
            </div>

            <form
                class="filters"
                method="get"
                action="/nhl/rankings"
            >

                <div>
                    <label for="season">SEASON</label>
                    <select id="season" name="season">
                        {season_options}
                    </select>
                </div>

                <div>
                    <label for="recent">RECENT GAMES</label>
                    <select id="recent" name="recent">
                        {recent_options}
                    </select>
                </div>

                <div>
                    <label for="location">LOCATION</label>
                    <select id="location" name="location">
                        {location_options}
                    </select>
                </div>

                <div>
                    <label for="period">PERIOD</label>
                    <select id="period" name="period">
                        {period_options}
                    </select>
                </div>

                <div>
                    <label for="metric">RANK BY</label>
                    <select id="metric" name="metric">
                        {metric_options}
                    </select>
                </div>

                <button type="submit">
                    Apply
                </button>

            </form>
        </section>

        <section class="panel">

            <div class="rankings-header">
                <div>
                    <h2>{escape(period_name)} · {escape(metric_name)} Rankings</h2>

                    <p>
                        {escape(period_name)} ·
                        {team_count} teams ·
                        {escape(season_label(season))}
                    </p>
                </div>

                <input
                    class="search"
                    id="team-search"
                    type="search"
                    placeholder="Search for a team..."
                    aria-label="Search for a team"
                >
            </div>

            <div class="table-wrap">
                <table id="rankings-table">
                    <thead>
                        <tr>
                            <th>RANK</th>
                            <th>TEAM</th>
                            <th>GAMES</th>
                            {metric_headers_html}
                        </tr>
                    </thead>

                    <tbody>
                        {rows_html}
                    </tbody>
                </table>
            </div>

            <p class="note">
                Click a team to open its Team Intelligence profile.
                Rankings are based on the selected sample.
                Full-game scoring excludes overtime.
                Percentages are descriptive, not predictions.
            </p>

        </section>

    </main>

    <script>
        const search = document.getElementById("team-search");
        const rows = document.querySelectorAll(
            "#rankings-table tbody tr"
        );

        search.addEventListener("input", function () {{
            const query = search.value.trim().toLowerCase();

            rows.forEach(function (row) {{
                const team = row.dataset.team || "";

                row.hidden = !team.includes(query);
            }});
        }});
    </script>

</body>
</html>
"""


if __name__ == "__main__":
    html = build_nhl_league_rankings_page()
    print(f"Generated {len(html):,} characters of HTML.")
