
import json
from html import escape
from urllib.parse import urlencode

import pandas as pd

from src.analytics.nhl.game_states import OUTPUT_FILE as GAME_STATES_FILE
from src.web.components.navbar import build_navbar, get_navbar_css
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


OUTCOME_STATES = [
    ("down_3_plus", "Down 3+", lambda x: x <= -3),
    ("down_2", "Down 2", lambda x: x == -2),
    ("down_1", "Down 1", lambda x: x == -1),
    ("tied", "Tied", lambda x: x == 0),
    ("up_1", "Up 1", lambda x: x == 1),
    ("up_2", "Up 2", lambda x: x == 2),
    ("up_3_plus", "Up 3+", lambda x: x >= 3),
]


def build_outcome_explorer_data(team_name, season, recent, location):
    """Calculate all selectable scenarios from one read of game-state data."""
    df = pd.read_csv(GAME_STATES_FILE)
    df = df.loc[df["season"] == season].copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    team_games = df.loc[df["team"] == team_name]
    if location != "all":
        team_games = team_games.loc[team_games["home_away"] == location]
    team_games = team_games.sort_values(["date", "game_id"])
    if recent is not None:
        team_games = team_games.tail(recent)

    def summarize(games, state_column):
        count = len(games)
        final = games["final_goal_diff"]
        counts = [
            int((final > 0).sum()),
            int((final == -1).sum()),
            int((final == -2).sum()),
            int((final <= -3).sum()),
        ]
        return {
            "games": count,
            "outcomes": [
                {"count": n, "pct": round(n / count * 100, 1) if count else None}
                for n in counts
            ],
            "average_final_margin": (
                round(float(final.mean()), 2) if count else None
            ),
            "average_remaining_regulation_margin": (
                round(float((games["after_3_diff"] - games[state_column]).mean()), 2)
                if count else None
            ),
        }

    results = {}
    for period in (1, 2):
        column = f"after_{period}_diff"
        results[str(period)] = {}
        for key, label, condition in OUTCOME_STATES:
            team_subset = team_games.loc[condition(team_games[column])]
            league_subset = df.loc[condition(df[column])]
            results[str(period)][key] = {
                "label": label,
                "team": summarize(team_subset, column),
                "league": summarize(league_subset, column),
            }
    return results


EXPLORER_CSS = """
/* Compact outcome explorer: consistent with the site's light theme. */
.explorer-panel { background:var(--surface); border:1px solid var(--border);
  border-radius:var(--radius); box-shadow:var(--shadow); padding:16px 18px; }
.explorer-head { display:flex; justify-content:space-between; gap:16px;
  align-items:flex-start; flex-wrap:wrap; margin-bottom:12px; }
.explorer-head p { margin-top:4px; font-size:13px; }
.explorer-controls { display:flex; gap:12px; flex-wrap:wrap; align-items:end; }
.explorer-control { min-width:170px; flex:1; }
.explorer-control label { display:block; color:var(--muted); font-size:11px;
  font-weight:800; letter-spacing:.6px; margin-bottom:5px; }
.explorer-control select { min-height:41px; }
.explorer-meta { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:14px; }
.explorer-chip { background:#f4f6f9; border:1px solid var(--border);
  border-radius:8px; padding:6px 9px; font-size:12px; color:var(--text); }
.explorer-chip strong { font-weight:850; }
.outcome-grid { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; }
.outcome-box { background:#fafbfd; border:1px solid var(--border);
  padding:10px; border-radius:10px; min-width:0; }
.outcome-box .outcome-name { color:var(--muted); text-transform:uppercase;
  font-size:10px; font-weight:850; letter-spacing:.5px; }
.outcome-box .outcome-number { display:block; font-size:23px; font-weight:850;
  letter-spacing:-.7px; margin-top:3px; }
.outcome-box .outcome-comparison { font-size:12px; color:var(--muted); margin-top:3px; }
.outcome-box .outcome-count { font-size:11px; color:var(--muted); margin-top:4px; }
.explorer-note { color:var(--muted); font-size:12px; margin-top:12px; }
details.compact-details { background:var(--surface); border:1px solid var(--border);
  border-radius:var(--radius); box-shadow:var(--shadow); margin-top:12px; }
.compact-details summary { cursor:pointer; list-style-position:inside; padding:11px 16px;
  font-weight:800; font-size:14px; }
.compact-details .details-body { padding:0 16px 11px; }
.compact-details .details-body table th,.compact-details .details-body table td { padding-top:8px; padding-bottom:8px; }
.section { margin-top:20px; }
@media (max-width:850px) { .outcome-grid { grid-template-columns:repeat(2,minmax(0,1fr)); } }
@media (max-width:480px) { .explorer-panel { padding:15px; }
  .explorer-controls { width:100%; } .explorer-control { min-width:120px; }
  .outcome-box .outcome-number { font-size:23px; } }
"""


EXPLORER_JS = """
(function () {
  const dataNode = document.getElementById('outcome-data');
  const periodSelect = document.getElementById('outcome-period');
  const stateSelect = document.getElementById('outcome-state');
  if (!dataNode || !periodSelect || !stateSelect) return;
  const data = JSON.parse(dataNode.textContent);
  const names = ['Final win', 'Lose by 1', 'Lose by 2', 'Lose by 3+'];
  const safePercent = value => value == null ? '—' : value.toFixed(1) + '%';
  const safeNumber = value => value == null ? '—' : (value > 0 ? '+' : '') + value.toFixed(2);
  function render() {
    const result = data[periodSelect.value][stateSelect.value];
    const team = result.team, league = result.league;
    document.getElementById('outcome-sample').textContent =
      team.games + ' team games · ' + league.games + ' NHL team-games';
    document.getElementById('outcome-average').textContent =
      'Avg final margin: ' + safeNumber(team.average_final_margin);
    document.getElementById('outcome-remaining').textContent =
      'Remaining regulation margin: ' + safeNumber(team.average_remaining_regulation_margin);
    const container = document.getElementById('outcome-results');
    container.replaceChildren();
    names.forEach((name, index) => {
      const box = document.createElement('div');
      box.className = 'outcome-box';
      const heading = document.createElement('div');
      heading.className = 'outcome-name';
      heading.textContent = name;
      const value = document.createElement('strong');
      value.className = 'outcome-number';
      value.textContent = safePercent(team.outcomes[index].pct);
      const comparison = document.createElement('div');
      comparison.className = 'outcome-comparison';
      comparison.textContent = 'NHL: ' + safePercent(league.outcomes[index].pct);
      const count = document.createElement('div');
      count.className = 'outcome-count';
      count.textContent = team.outcomes[index].count + ' of ' + team.games + ' games';
      box.append(heading, value, comparison, count);
      container.appendChild(box);
    });
    document.getElementById('outcome-empty').hidden = team.games !== 0;
  }
  periodSelect.addEventListener('change', render);
  stateSelect.addEventListener('change', render);
  render();
})();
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

    outcome_data = build_outcome_explorer_data(
        selected_team, season, recent, location
    )
    outcome_json = json.dumps(outcome_data).replace("<", "\\u003c")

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

    rankings_url = "/nhl/rankings?" + urlencode({
        "season": season,
        "recent": recent if recent is not None else "all",
        "location": location,
        "period": 2,
        "metric": "goals_scored",
    })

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

        /* PAGE LAYOUT */

        .container {{
            width: calc(100% - 64px);
            max-width: 1180px;
            margin: 0 auto;
            padding: 22px 0 48px;
        }}

        .eyebrow {{
            color: var(--navy);
            font-size: 12px;
            font-weight: 850;
            letter-spacing: 1.5px;
            text-transform: uppercase;
        }}

        .hero {{
            margin-bottom: 16px;
        }}

        h1 {{
            margin: 7px 0 8px;
            font-size: clamp(27px, 3vw, 34px);
            line-height: 1.15;
            letter-spacing: -1.5px;
            font-weight: 800;
        }}

        h2 {{
            margin: 0;
            font-size: 20px;
            font-weight: 800;
            letter-spacing: -0.5px;
        }}

        h3 {{
            margin: 0;
            font-size: 16px;
            font-weight: 800;
        }}

        p {{
            margin: 0;
            color: var(--muted);
        }}

        .hero-description {{
            font-size: 15px;
        }}

        /* TEAM RESEARCH / LEAGUE RANKINGS TABS */

        .research-tabs {{
            display: flex;
            gap: 8px;
            margin: 15px 0 18px;
            border-bottom: 1px solid var(--border);
        }}

        .research-tab {{
            padding: 9px 15px;
            color: var(--muted);
            font-size: 14px;
            font-weight: 800;
            border-bottom: 3px solid transparent;
        }}

        .research-tab.active {{
            color: var(--navy);
            border-bottom-color: var(--navy);
        }}

        .research-tab:hover {{
            color: var(--navy);
        }}

        /* FILTERS */

        .filter-panel {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: var(--radius);
            box-shadow: var(--shadow);

            padding: 18px 20px;
            margin: 18px 0 24px;
        }}

        .panel-title {{
            color: var(--muted);
            font-size: 12px;
            letter-spacing: 1px;
            font-weight: 850;
            margin-bottom: 12px;
        }}

        .filters {{
            display: grid;
            grid-template-columns: minmax(165px, 1.6fr) repeat(3, minmax(105px, 1fr)) auto;
            gap: 11px;
            align-items: end;
        }}

        .filter-field label {{
            display: block;
            margin-bottom: 6px;
            color: var(--muted);
            font-size: 11px;
            font-weight: 800;
            letter-spacing: 0.7px;
            text-transform: uppercase;
        }}

        select {{
            width: 100%;
            min-height: 41px;
            padding: 0 11px;

            background: #ffffff;
            color: var(--text);
            border: 1px solid var(--border);
            border-radius: 9px;

            font: inherit;
            font-size: 13px;
            font-weight: 600;
            cursor: pointer;
        }}

        select:focus {{
            outline: 2px solid var(--navy);
            outline-offset: 2px;
        }}

        .apply-button {{
            min-height: 41px;
            padding: 0 16px;

            background: var(--navy);
            color: #ffffff;
            border: 0;
            border-radius: 9px;

            font: inherit;
            font-size: 13px;
            font-weight: 800;
            cursor: pointer;
        }}

        .apply-button:hover {{
            background: var(--navy-dark);
        }}

        /* SECTIONS */

        .section {{
            margin-top: 20px;
        }}

        .section-header {{
            margin-bottom: 12px;
        }}

        .section-header p {{
            margin-top: 5px;
            font-size: 13px;
        }}

        .team-summary {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: var(--radius);
            box-shadow: var(--shadow);
            padding: 17px 20px;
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
            gap: 14px;
            margin-top: 14px;
            padding-top: 12px;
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
            font-size: 18px;
            font-weight: 800;
            margin-top: 2px;
        }}

        /* PERIOD CARDS */

        .period-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 12px;
        }}

        .period-card {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: var(--radius);
            box-shadow: var(--shadow);
            padding: 17px;
        }}

        .card-top {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 10px;
            margin-bottom: 12px;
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
            font-size: 10px;
            font-weight: 850;
            letter-spacing: 0.5px;
        }}

        .main-stat {{
            font-size: 30px;
            line-height: 1.2;
            font-weight: 850;
            letter-spacing: -1.5px;
            margin: 4px 0 6px;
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
            margin: 12px 0;
        }}

        .period-stat-grid {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 12px 10px;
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
            margin-top: 3px;
            font-size: 17px;
            font-weight: 850;
        }}

        .card-footer {{
            margin-top: 13px;
            padding-top: 10px;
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
            padding: 9px 10px;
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
            margin-top: 18px;
            padding-top: 12px;
            border-top: 1px solid var(--border);
            color: var(--muted);
            font-size: 12px;
            line-height: 1.7;
        }}

        /* RESPONSIVE */

        @media (max-width: 850px) {{
            .filters {{
                grid-template-columns: repeat(3, minmax(0, 1fr));
            }}
            .period-grid {{
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }}
        }}

        @media (max-width: 650px) {{
            .container {{
                width: calc(100% - 28px);
                padding-top: 24px;
            }}





            .filters {{
                grid-template-columns: 1fr;
            }}

            .summary-stats {{
                grid-template-columns: repeat(3, minmax(0, 1fr));
                gap: 8px;
            }}

            .summary-stat strong {{
                font-size: 16px;
            }}

            .period-grid {{
                grid-template-columns: 1fr;
            }}

            .filter-panel,
            .period-card,
            .table-card,
            .team-summary {{
                padding: 17px;
            }}

            h1 {{
                font-size: 27px;
            }}
        }}
        {EXPLORER_CSS}
        {get_navbar_css()}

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

    {build_navbar("/nhl/teams")}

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

        <nav class="research-tabs" aria-label="NHL research views">
            <a class="research-tab active" href="/nhl/teams" aria-current="page">
                Team Research
            </a>

            <a class="research-tab" href="{escape(rankings_url, quote=True)}">
                League Rankings
            </a>
        </nav>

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

            <article class="explorer-panel">
                <div class="explorer-head">
                    <div>
                        <h3>Game-State Outcome Explorer</h3>
                        <p>What happens to the final margin from a specific score situation?</p>
                    </div>
                    <div class="explorer-controls">
                        <div class="explorer-control">
                            <label for="outcome-period">SCORE AFTER</label>
                            <select id="outcome-period">
                                <option value="2" selected>2nd Period</option>
                                <option value="1">1st Period</option>
                            </select>
                        </div>
                        <div class="explorer-control">
                            <label for="outcome-state">GOAL DIFFERENCE</label>
                            <select id="outcome-state">
                                <option value="down_3_plus">Down 3+</option>
                                <option value="down_2">Down 2</option>
                                <option value="down_1" selected>Down 1</option>
                                <option value="tied">Tied</option>
                                <option value="up_1">Up 1</option>
                                <option value="up_2">Up 2</option>
                                <option value="up_3_plus">Up 3+</option>
                            </select>
                        </div>
                    </div>
                </div>
                <div class="explorer-meta">
                    <span class="explorer-chip" id="outcome-sample"></span>
                    <span class="explorer-chip" id="outcome-average"></span>
                    <span class="explorer-chip" id="outcome-remaining"></span>
                </div>
                <div class="outcome-grid" id="outcome-results"></div>
                <p id="outcome-empty" class="explorer-note" hidden>
                    No games match this situation in your selected sample.
                </p>
                <p class="explorer-note">
                    Wins include OT/SO; remaining goal change uses regulation only.
                    NHL comparison uses the full selected season. Final margins
                    may reflect empty-net goals; small samples deserve caution.
                </p>
            </article>

            <details class="compact-details">
                <summary>Detailed game-state win rates · after 1st period</summary>
                <div class="details-body">{first_period_html}</div>
            </details>
            <details class="compact-details">
                <summary>Detailed game-state win rates · after 2nd period</summary>
                <div class="details-body">{second_period_html}</div>
            </details>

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

    <script type="application/json" id="outcome-data">{outcome_json}</script>
    <script>{EXPLORER_JS}</script>
</body>
</html>
"""


if __name__ == "__main__":
    html = build_nhl_team_profiles_page()
    print(f"Generated {len(html):,} characters of HTML.")
