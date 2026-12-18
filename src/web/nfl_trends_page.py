
import json
from pathlib import Path

from src.web.components.navbar import build_navbar, get_navbar_css

from src.services.nfl_team_trends import (
    available_seasons,
    get_team_trends,
    load_team_games,
)


def build_nfl_trends_page():
    seasons = available_seasons()

    if not seasons:
        return """
        <h2>No NFL data available.</h2>
        <p>Process NFL results and download odds first.</p>
        """

    database = {}

    for season in seasons:
        teams = get_team_trends(season)
        team_games = load_team_games(season)

        games = []

        if not team_games.empty:
            home_games = team_games[
                team_games["location"] == "home"
            ]

            for _, game in home_games.iterrows():
                games.append({
                    "id": str(game["game_id"]),
                    "season": int(season),
                    "week": int(game["week"]),
                    "date": str(game["date"])[:10],
                    "home": game["team"],
                    "away": game["opponent"],
                    "home_score": int(game["points_for"]),
                    "away_score": int(game["points_against"]),
                    "home_spread": float(
                        game["sportsbook_spread"]
                    ),
                })

        database[str(season)] = {
            "teams": teams,
            "games": games,
        }

    payload = json.dumps(
        database,
        allow_nan=False,
    ).replace("<", "\\u003c")

    html = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta
    name="viewport"
    content="width=device-width, initial-scale=1"
>
<title>NFL Research Lab | Prediction Engine</title>

<style>
:root {
    --bg: #f4f5f7;
    --card: #fff;
    --text: #19212e;
    --muted: #788294;
    --border: #e1e5ec;
    --accent: #304b78;
    --green: #178352;
    --red: #c34242;
    --amber: #a47720;
}

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont,
        "Segoe UI", Arial, sans-serif;
}

main {
    max-width: 1280px;
    margin: auto;
    padding: 34px 24px 70px;
}

.eyebrow {
    font-size: 11px;
    font-weight: 850;
    color: var(--accent);
    letter-spacing: 1.4px;
    text-transform: uppercase;
}

h1 {
    font-size: clamp(28px, 4vw, 38px);
    letter-spacing: -1px;
    margin: 9px 0;
}

.intro {
    color: var(--muted);
    font-size: 14px;
    line-height: 1.6;
    margin: 0 0 25px;
}

.card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 14px;
    overflow: hidden;
}

.controls {
    padding: 20px;
}

.main-controls {
    display: grid;
    grid-template-columns: 130px minmax(180px, 1fr) auto;
    align-items: end;
    gap: 14px;
}

.field label {
    display: block;
    font-size: 11px;
    font-weight: 800;
    color: var(--muted);
    margin-bottom: 8px;
    text-transform: uppercase;
    letter-spacing: .5px;
}

select {
    width: 100%;
    min-height: 44px;
    padding: 11px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: white;
    color: var(--text);
    font-family: inherit;
    font-size: 13px;
    font-weight: 650;
}

button {
    font-family: inherit;
    cursor: pointer;
}

.compare-button {
    height: 44px;
    padding: 0 17px;
    border-radius: 8px;
    border: 1px solid var(--border);
    background: white;
    color: var(--accent);
    font-weight: 800;
    font-size: 12px;
}

.compare-button.active {
    background: var(--accent);
    color: white;
    border-color: var(--accent);
}

#compare-field {
    display: none;
    margin-top: 16px;
}

.filter-heading {
    margin-top: 22px;
    padding: 17px 0 12px;
    border-top: 1px solid var(--border);
    font-size: 12px;
    font-weight: 850;
}

.filters {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
}

.filter-footer {
    display: flex;
    gap: 12px;
    align-items: center;
    justify-content: space-between;
    margin-top: 15px;
}

.filter-summary {
    font-size: 12px;
    color: var(--muted);
}

.reset-button {
    background: transparent;
    color: var(--accent);
    border: 0;
    font-size: 12px;
    font-weight: 800;
}

.section-heading {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin: 30px 0 14px;
}

.section-heading h2 {
    font-size: 19px;
    margin: 0;
    letter-spacing: -.4px;
}

.section-heading small {
    font-size: 12px;
    color: var(--muted);
}

.team-grid {
    display: grid;
    grid-template-columns: 1fr;
    gap: 16px;
}

.team-grid.comparing {
    grid-template-columns: repeat(2, minmax(0, 1fr));
}

.team-header {
    display: flex;
    align-items: center;
    gap: 18px;
    padding: 23px;
    border-bottom: 1px solid var(--border);
}

.team-logo {
    width: 74px;
    height: 74px;
    object-fit: contain;
}

.team-header h3 {
    margin: 0 0 7px;
    font-size: 21px;
    letter-spacing: -.5px;
}

.team-header p {
    margin: 0;
    font-size: 12px;
    color: var(--muted);
}

.stats {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1px;
    background: var(--border);
}

.stat {
    background: white;
    padding: 22px;
    min-width: 0;
}

.stat-label {
    color: var(--muted);
    font-size: 11px;
    font-weight: 750;
    margin-bottom: 9px;
}

.stat-value {
    font-size: clamp(20px, 3vw, 29px);
    font-weight: 850;
    letter-spacing: -.6px;
}

.stat-subtitle {
    font-size: 11px;
    line-height: 1.5;
    color: var(--muted);
    margin-top: 6px;
}

.positive {
    color: var(--green);
}

.negative {
    color: var(--red);
}

.empty {
    padding: 25px;
    color: var(--muted);
    font-size: 13px;
    line-height: 1.6;
}

.breakdown-grid {
    display: grid;
    grid-template-columns: 1fr;
    gap: 16px;
}

.breakdown-grid.comparing {
    grid-template-columns: repeat(2, minmax(0, 1fr));
}

.breakdown {
    padding: 22px;
}

.breakdown h3 {
    font-size: 15px;
    margin: 0 0 8px;
}

.breakdown-subtitle {
    font-size: 12px;
    color: var(--muted);
    margin-bottom: 18px;
}

.bucket {
    display: grid;
    grid-template-columns: 135px minmax(0, 1fr) 95px;
    gap: 12px;
    align-items: center;
    padding: 12px 0;
    border-bottom: 1px solid #eef0f4;
}

.bucket-name {
    font-size: 12px;
    font-weight: 750;
}

.bucket-name small {
    display: block;
    font-size: 10px;
    color: var(--muted);
    margin-top: 4px;
    font-weight: 500;
}

.bucket-track {
    height: 10px;
    background: #f0f1f4;
    border-radius: 15px;
    overflow: hidden;
}

.bucket-fill {
    height: 100%;
    background: var(--accent);
    border-radius: 15px;
}

.bucket-fill.strong {
    background: var(--green);
}

.bucket-fill.weak {
    background: var(--red);
}

.bucket-result {
    font-size: 12px;
    font-weight: 850;
    text-align: right;
}

.bucket-result small {
    display: block;
    font-size: 10px;
    margin-top: 5px;
    color: var(--muted);
    font-weight: 500;
}

.comparison-card {
    display: none;
    padding: 22px;
}

.comparison-row {
    display: grid;
    grid-template-columns: 90px 1fr 90px;
    gap: 13px;
    align-items: center;
    margin: 22px 0;
}

.comparison-value {
    text-align: center;
    font-weight: 850;
    font-size: 16px;
}

.comparison-center {
    text-align: center;
}

.comparison-label {
    font-size: 12px;
    color: var(--muted);
    font-weight: 750;
    margin-bottom: 9px;
}

.comparison-track {
    display: flex;
    height: 9px;
    overflow: hidden;
    border-radius: 15px;
    background: #edf0f4;
}

.comparison-left {
    background: var(--accent);
}

.comparison-right {
    background: #a4b1c4;
}

.history-card {
    padding: 22px;
}

.history-card h3 {
    font-size: 15px;
    margin: 0 0 6px;
}

.history-intro {
    font-size: 12px;
    color: var(--muted);
    margin-bottom: 18px;
}

.history-row {
    display: grid;
    grid-template-columns: 115px minmax(0, 1fr) 65px;
    align-items: center;
    gap: 12px;
    padding: 11px 0;
    border-bottom: 1px solid #eef0f4;
}

.history-opponent {
    font-size: 12px;
    font-weight: 750;
}

.history-opponent small {
    display: block;
    color: var(--muted);
    font-size: 10px;
    margin-top: 5px;
}

.history-track {
    height: 14px;
    position: relative;
    background: linear-gradient(
        to right,
        #f8e7e7 0 50%,
        #e5f4eb 50% 100%
    );
    border-radius: 4px;
}

.history-center {
    position: absolute;
    left: 50%;
    top: -3px;
    height: 20px;
    width: 1px;
    background: #a2acba;
}

.history-bar {
    position: absolute;
    top: 2px;
    height: 10px;
    border-radius: 3px;
}

.history-bar.win {
    background: var(--green);
}

.history-bar.loss {
    background: var(--red);
}

.history-result {
    font-size: 12px;
    font-weight: 850;
    text-align: right;
}

.history-note {
    font-size: 11px;
    color: var(--muted);
    margin-top: 16px;
    line-height: 1.6;
}

.explorer {
    display: grid;
    grid-template-columns: 340px minmax(0, 1fr);
    gap: 16px;
}

.explorer.comparing {
    grid-template-columns: repeat(2, minmax(0, 1fr));
}

.explorer.comparing .game-detail {
    grid-column: 1 / -1;
}

#game-list-b-card {
    display: none;
}

.explorer.comparing #game-list-b-card {
    display: block;
}

.game-list-title {
    padding: 17px;
    font-size: 13px;
    font-weight: 850;
    border-bottom: 1px solid var(--border);
}

.game-list {
    max-height: 580px;
    overflow-y: auto;
}

.game-button {
    display: flex;
    align-items: center;
    gap: 10px;
    width: 100%;
    padding: 13px;
    border: 0;
    border-bottom: 1px solid var(--border);
    background: white;
    text-align: left;
    color: inherit;
}

.game-button:hover {
    background: #f6f8fb;
}

.game-button.active {
    background: #edf2f9;
    box-shadow: inset 3px 0 var(--accent);
}

.game-button img {
    width: 35px;
    height: 35px;
    object-fit: contain;
}

.game-info {
    flex: 1;
    min-width: 0;
}

.game-info strong {
    font-size: 12px;
    display: block;
}

.game-info small {
    display: block;
    color: var(--muted);
    font-size: 11px;
    margin-top: 5px;
}

.game-score {
    white-space: nowrap;
    font-size: 13px;
    font-weight: 850;
}

.game-detail {
    padding: 23px;
}

.detail-label {
    color: var(--muted);
    font-size: 11px;
    font-weight: 850;
    letter-spacing: .6px;
    text-transform: uppercase;
}

.matchup {
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    gap: 14px;
    align-items: center;
    text-align: center;
    padding: 25px 0;
}

.matchup img {
    width: 72px;
    height: 72px;
    object-fit: contain;
}

.matchup strong {
    display: block;
    margin-top: 9px;
    font-size: 14px;
}

.matchup .score {
    display: block;
    font-size: 28px;
    font-weight: 900;
    margin-top: 9px;
}

.vs {
    color: var(--muted);
    font-weight: 850;
    font-size: 11px;
}

.detail-stats {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
}

.detail-stat {
    background: #f5f6f8;
    border-radius: 9px;
    padding: 16px 10px;
    text-align: center;
}

.detail-stat span {
    display: block;
    color: var(--muted);
    font-weight: 750;
    font-size: 10px;
    margin-bottom: 9px;
}

.detail-stat strong {
    font-size: 19px;
    font-weight: 850;
}

.verdict {
    margin-top: 19px;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 17px;
    font-size: 13px;
    line-height: 1.7;
}

.verdict strong {
    display: block;
    font-size: 14px;
    margin-bottom: 6px;
}

.notice {
    margin-top: 15px;
    padding: 13px 16px;
    font-size: 12px;
    line-height: 1.6;
    background: #fff9e9;
    border: 1px solid #ebdfc1;
    color: #795e24;
    border-radius: 9px;
}

footer {
    margin-top: 28px;
    color: var(--muted);
    font-size: 12px;
    line-height: 1.8;
}


@media (max-width: 950px) {
    .filters {
        grid-template-columns: repeat(2, 1fr);
    }

    .explorer {
        grid-template-columns: 1fr;
    }

    .game-list {
        max-height: 260px;
    }
}

@media (max-width: 750px) {
    main {
        padding: 22px 12px 45px;
    }

    .main-controls {
        grid-template-columns: 1fr;
    }

    .filters {
        grid-template-columns: 1fr;
    }

    .team-grid.comparing,
    .breakdown-grid.comparing {
        grid-template-columns: 1fr;
    }

    .stats {
        grid-template-columns: repeat(2, 1fr);
    }

    .stat {
        padding: 16px;
    }

    .team-header {
        padding: 18px;
    }

    .team-logo {
        width: 57px;
        height: 57px;
    }

    .bucket {
        grid-template-columns: 105px minmax(0, 1fr) 73px;
        gap: 8px;
    }

    .comparison-row {
        grid-template-columns: 55px 1fr 55px;
        gap: 8px;
    }

    .comparison-value {
        font-size: 13px;
    }

    .history-row {
        grid-template-columns: 85px minmax(0, 1fr) 50px;
        gap: 7px;
    }

    .game-detail {
        padding: 15px;
    }

    .matchup img {
        width: 53px;
        height: 53px;
    }

    .detail-stats {
        gap: 6px;
    }

    .detail-stat {
        padding: 12px 5px;
    }

    .detail-stat strong {
        font-size: 15px;
    }
}

/* EXACT SHARED PAGE SCALE — NHL TEAM INTELLIGENCE REFERENCE */
__NAVBAR_CSS__

body {
    background: #f3f4f6;
    color: #202633;
    line-height: 1.5;
}

main {
    width: calc(100% - 64px);
    max-width: 1180px;
    margin: 0 auto;
    padding: 22px 0 48px;
}

.eyebrow {
    color: #304b76;
    font-size: 12px;
    font-weight: 850;
    letter-spacing: 1.5px;
}

h1 {
    margin: 7px 0 8px;
    font-size: clamp(27px, 3vw, 32px);
    font-weight: 800;
    line-height: 1.2;
    letter-spacing: -1px;
}

.intro {
    margin: 0 0 20px;
    font-size: 15px;
    line-height: 1.5;
    color: #7d8595;
}

.card {
    border-color: #dce0e5;
    border-radius: 15px;
    box-shadow: 0 4px 14px rgba(24, 33, 52, 0.035);
}

.controls { padding: 18px 20px; }
.main-controls { gap: 12px; }
.field label { font-size: 11px; margin-bottom: 6px; letter-spacing: .7px; }
select { min-height: 41px; padding: 8px 11px; font-size: 13px; }
.compare-button { height: 41px; }
.filter-heading { margin-top: 15px; padding: 12px 0 10px; }
.filters { gap: 10px; }
.filter-footer { margin-top: 11px; }
.section-heading { margin: 22px 0 12px; }
.section-heading h2 { font-size: 19px; }
.team-grid, .breakdown-grid { gap: 12px; }
.team-header { gap: 12px; padding: 15px 18px; }
.team-logo { width: 55px; height: 55px; }
.team-header h3 { font-size: 18px; margin-bottom: 4px; }
.stat { padding: 14px 16px; }
.stat-label { margin-bottom: 5px; }
.stat-value { font-size: clamp(18px, 2.3vw, 24px); }
.stat-subtitle { margin-top: 3px; }
.breakdown, .history-card, .comparison-card, .game-detail { padding: 17px; }
.breakdown-subtitle { margin-bottom: 12px; }
.bucket { padding: 9px 0; }
.history-row { padding: 8px 0; }
.history-intro { margin-bottom: 12px; }
.game-list-title { padding: 13px 15px; }
.game-button { padding: 10px 12px; }
.matchup { padding: 16px 0; }
.matchup img { width: 58px; height: 58px; }
.matchup .score { font-size: 24px; }
.detail-stat { padding: 12px 8px; }
.detail-stat strong { font-size: 17px; }
.verdict { margin-top: 13px; padding: 14px; }

@media (max-width: 650px) {
    main { width: calc(100% - 28px); padding: 20px 0 45px; }
    h1 { font-size: 27px; }
    .controls { padding: 16px; }
}
</style>
</head>

<body>

__NAVBAR_HTML__


<main>
    <div class="eyebrow">NFL / Research Lab</div>
    <h1>Team Trends</h1>

    <p class="intro">
        Research how NFL teams perform against sportsbook
        expectations. Analyze spread ranges, recent form,
        opponent strength, and individual games.
    </p>

    <section class="card controls">
        <div class="main-controls">
            <div class="field">
                <label for="season">Season</label>
                <select id="season"></select>
            </div>

            <div class="field">
                <label for="team-a">Team</label>
                <select id="team-a"></select>
            </div>

            <button
                id="compare-toggle"
                class="compare-button"
                type="button"
            >
                Compare Teams
            </button>
        </div>

        <div id="compare-field" class="field">
            <label for="team-b">Compare Against</label>
            <select id="team-b"></select>
        </div>

        <div class="filter-heading">
            Performance Filters
        </div>

        <div class="filters">
            <div class="field">
                <label for="recent">Game Range</label>
                <select id="recent">
                    <option value="all">Full Season</option>
                    <option value="3">Last 3 Games</option>
                    <option value="5">Last 5 Games</option>
                    <option value="10">Last 10 Games</option>
                </select>
            </div>

            <div class="field">
                <label for="location">Location</label>
                <select id="location">
                    <option value="all">Home & Away</option>
                    <option value="home">Home Only</option>
                    <option value="away">Away Only</option>
                </select>
            </div>

            <div class="field">
                <label for="role">Sportsbook Status</label>
                <select id="role">
                    <option value="all">All Games</option>
                    <option value="favorite">Favorites</option>
                    <option value="underdog">Underdogs</option>
                    <option value="pickem">Pick'em</option>
                </select>
            </div>

            <div class="field">
                <label for="opponent-strength">
                    Opponent Strength
                </label>
                <select id="opponent-strength">
                    <option value="all">All Opponents</option>
                    <option value="winning">
                        Winning Records
                    </option>
                    <option value="losing">
                        Losing Records
                    </option>
                    <option value="even">
                        .500 Records
                    </option>
                </select>
            </div>
        </div>

        <div class="filter-footer">
            <span
                id="filter-summary"
                class="filter-summary"
            ></span>

            <button
                id="reset"
                class="reset-button"
                type="button"
            >
                Reset Filters
            </button>
        </div>
    </section>

    <div id="coverage-notice"></div>

    <div class="section-heading">
        <h2>Team Overview</h2>
        <small id="season-label"></small>
    </div>

    <div id="team-grid" class="team-grid">
        <section id="panel-a" class="card"></section>
        <section
            id="panel-b"
            class="card"
            style="display:none"
        ></section>
    </div>

    <div class="section-heading">
        <h2>Spread Breakdown</h2>
        <small>Against-the-spread results by line</small>
    </div>

    <div id="breakdown-grid" class="breakdown-grid">
        <section
            id="breakdown-a"
            class="card breakdown"
        ></section>

        <section
            id="breakdown-b"
            class="card breakdown"
            style="display:none"
        ></section>
    </div>

    <section
        id="comparison-section"
        style="display:none"
    >
        <div class="section-heading">
            <h2>Team Comparison</h2>
            <small>Using selected filters</small>
        </div>

        <div
            id="comparison"
            class="card comparison-card"
        ></div>
    </section>

    <div class="section-heading">
        <h2>Spread Performance History</h2>
        <small>Points above or below sportsbook line</small>
    </div>

    <div id="history-grid" class="team-grid">
        <section class="card history-card">
            <div id="history-a"></div>
        </section>

        <section
            id="history-b-card"
            class="card history-card"
            style="display:none"
        >
            <div id="history-b"></div>
        </section>
    </div>

    <div class="section-heading">
        <h2>Game Explorer</h2>
        <small>Click a game to investigate</small>
    </div>

    <section id="game-explorer" class="explorer">
        <div class="card">
            <div id="game-list-a-title" class="game-list-title">
                Historical Matchups
            </div>
            <div id="game-list" class="game-list"></div>
        </div>

        <div id="game-list-b-card" class="card">
            <div id="game-list-b-title" class="game-list-title"></div>
            <div id="game-list-b" class="game-list"></div>
        </div>

        <div class="card game-detail">
            <div id="game-detail"></div>
        </div>
    </section>

    <footer>
        ATS = Against the spread. Negative sportsbook
        spreads indicate favorites. Positive spreads
        indicate underdogs. Spread performance shows
        points above or below the sportsbook line.
        Opponent strength is based on completed games
        with matched sportsbook data for the selected
        season. Filters are descriptive and use finished
        games, not pregame information.
        Historical results do not guarantee future outcomes.
    </footer>
</main>

<script>
const DATABASE = __DATA__;

const $ = id => document.getElementById(id);

const seasonSelect = $("season");
const teamASelect = $("team-a");
const teamBSelect = $("team-b");

let comparing = false;
let selectedGame = null;

function currentData() {
    return DATABASE[seasonSelect.value] || {
        teams: [],
        games: []
    };
}

function teamMap() {
    return Object.fromEntries(
        currentData().teams.map(
            team => [team.team, team]
        )
    );
}

function logo(name) {
    const team = teamMap()[name];

    if (!team) return "";

    let code = team.code.toLowerCase();

    if (code === "la") code = "lar";
    if (code === "was") code = "wsh";

    return (
        "https://a.espncdn.com/i/teamlogos/nfl/500/" +
        code + ".png"
    );
}

function fmt(value, decimals = 1) {
    return Number(value).toFixed(decimals);
}

function signed(value, decimals = 1) {
    const number = Number(value);

    return (
        (number > 0 ? "+" : "") +
        number.toFixed(decimals)
    );
}

function colorClass(value) {
    if (value > 0) return "positive";
    if (value < 0) return "negative";
    return "";
}

function sum(values) {
    return values.reduce(
        (total, value) => total + value,
        0
    );
}

function mean(values) {
    return values.length
        ? sum(values) / values.length
        : 0;
}

function getTeamGameInfo(game, name) {
    const home = game.home === name;

    const margin = home
        ? game.home_score - game.away_score
        : game.away_score - game.home_score;

    const spread = home
        ? game.home_spread
        : -game.home_spread;

    const performance = margin + spread;

    return {
        id: game.id,
        week: game.week,
        date: game.date,
        opponent: home ? game.away : game.home,
        location: home ? "home" : "away",
        margin,
        spread,
        performance,
        pointsFor: home
            ? game.home_score
            : game.away_score,
        pointsAgainst: home
            ? game.away_score
            : game.home_score,
        result:
            margin > 0 ? "W" :
            margin < 0 ? "L" : "T",
        ats:
            performance > 0 ? "W" :
            performance < 0 ? "L" : "P"
    };
}

function allTeamGames(name) {
    return currentData().games
        .filter(game =>
            game.home === name ||
            game.away === name
        )
        .map(game => getTeamGameInfo(game, name))
        .sort((a, b) =>
            b.week - a.week ||
            b.date.localeCompare(a.date)
        );
}

function opponentStrength(name) {
    const games = allTeamGames(name);

    const wins = games.filter(
        game => game.result === "W"
    ).length;

    const losses = games.filter(
        game => game.result === "L"
    ).length;

    return {
        wins,
        losses,
        category:
            wins > losses ? "winning" :
            wins < losses ? "losing" : "even"
    };
}

function filteredTeamGames(name) {
    let games = allTeamGames(name);

    const recent = $("recent").value;
    const location = $("location").value;
    const role = $("role").value;
    const strength = $("opponent-strength").value;

    // Recent games are selected before situational
    // filters, so "Last 5" always means the team's
    // last five completed tracked games.
    if (recent !== "all") {
        games = games.slice(0, Number(recent));
    }

    if (location !== "all") {
        games = games.filter(
            game => game.location === location
        );
    }

    if (role === "favorite") {
        games = games.filter(game => game.spread < 0);
    } else if (role === "underdog") {
        games = games.filter(game => game.spread > 0);
    } else if (role === "pickem") {
        games = games.filter(game => game.spread === 0);
    }

    if (strength !== "all") {
        games = games.filter(game =>
            opponentStrength(game.opponent).category ===
            strength
        );
    }

    return games;
}

function summarize(games) {
    const wins = games.filter(
        game => game.result === "W"
    ).length;

    const losses = games.filter(
        game => game.result === "L"
    ).length;

    const ties = games.filter(
        game => game.result === "T"
    ).length;

    const atsWins = games.filter(
        game => game.ats === "W"
    ).length;

    const atsLosses = games.filter(
        game => game.ats === "L"
    ).length;

    const atsPushes = games.filter(
        game => game.ats === "P"
    ).length;

    const decisions = atsWins + atsLosses;

    return {
        games: games.length,
        record: `${wins}-${losses}-${ties}`,
        atsRecord:
            `${atsWins}-${atsLosses}-${atsPushes}`,
        atsWins,
        atsLosses,
        atsPushes,
        atsPct: decisions
            ? 100 * atsWins / decisions
            : null,
        averageSpread: mean(
            games.map(game => game.spread)
        ),
        averageMargin: mean(
            games.map(game => game.margin)
        ),
        averagePerformance: mean(
            games.map(game => game.performance)
        ),
        pointsScored: mean(
            games.map(game => game.pointsFor)
        ),
        pointsAllowed: mean(
            games.map(game => game.pointsAgainst)
        ),
    };
}

function stat(label, value, subtitle, color = "") {
    return `
        <div class="stat">
            <div class="stat-label">${label}</div>
            <div class="stat-value ${color}">
                ${value}
            </div>
            <div class="stat-subtitle">
                ${subtitle}
            </div>
        </div>
    `;
}

function renderTeamPanel(name, target) {
    const games = filteredTeamGames(name);
    const summary = summarize(games);

    let content = `
        <div class="team-header">
            <img
                class="team-logo"
                src="${logo(name)}"
                alt=""
            >

            <div>
                <h3>${name}</h3>
                <p>
                    ${summary.record} ·
                    ${summary.games} filtered games
                </p>
            </div>
        </div>
    `;

    if (!games.length) {
        content += `
            <div class="empty">
                No games match these filters.
            </div>
        `;

        $(target).innerHTML = content;
        return;
    }

    content += `
        <div class="stats">
            ${stat(
                "Against the Spread",
                summary.atsRecord,
                summary.atsPct === null
                    ? "No ATS decisions"
                    : `${fmt(summary.atsPct)}% cover rate`
            )}

            ${stat(
                "Average Sportsbook Line",
                signed(summary.averageSpread),
                "Negative = favored"
            )}

            ${stat(
                "Actual Scoring Margin",
                signed(summary.averageMargin),
                "Average points won/lost by",
                colorClass(summary.averageMargin)
            )}

            ${stat(
                "Performance vs Spread",
                signed(summary.averagePerformance),
                "Points above/below line",
                colorClass(summary.averagePerformance)
            )}

            ${stat(
                "Points Scored",
                fmt(summary.pointsScored),
                "Per game"
            )}

            ${stat(
                "Points Allowed",
                fmt(summary.pointsAllowed),
                "Per game"
            )}
        </div>
    `;

    $(target).innerHTML = content;
}

const SPREAD_BUCKETS = [
    {
        label: "Favorite 1–3",
        matches: spread =>
            spread < 0 && -spread <= 3
    },
    {
        label: "Favorite 3.5–6.5",
        matches: spread =>
            spread <= -3.5 && spread >= -6.5
    },
    {
        label: "Favorite 7+",
        matches: spread => spread <= -7
    },
    {
        label: "Underdog 1–3",
        matches: spread =>
            spread > 0 && spread <= 3
    },
    {
        label: "Underdog 3.5–6.5",
        matches: spread =>
            spread >= 3.5 && spread <= 6.5
    },
    {
        label: "Underdog 7+",
        matches: spread => spread >= 7
    },
    {
        label: "Pick'em",
        matches: spread => spread === 0
    }
];

function renderBreakdown(name, target) {
    const games = filteredTeamGames(name);

    let html = `
        <h3>${name}</h3>
        <div class="breakdown-subtitle">
            Cover percentage by sportsbook spread range
        </div>
    `;

    for (const bucket of SPREAD_BUCKETS) {
        const matching = games.filter(game =>
            bucket.matches(game.spread)
        );

        const result = summarize(matching);

        const pct = result.atsPct;
        const width = pct === null ? 0 : pct;

        const fillClass =
            pct === null ? "" :
            pct >= 60 ? "strong" :
            pct < 45 ? "weak" : "";

        html += `
            <div class="bucket">
                <div class="bucket-name">
                    ${bucket.label}
                    <small>
                        ${result.games} games
                    </small>
                </div>

                <div class="bucket-track">
                    <div
                        class="bucket-fill ${fillClass}"
                        style="width:${width}%"
                    ></div>
                </div>

                <div class="bucket-result">
                    ${
                        pct === null
                            ? "—"
                            : `${fmt(pct)}%`
                    }

                    <small>
                        ${result.atsRecord}
                    </small>
                </div>
            </div>
        `;
    }

    html += `
        <div class="history-note">
            ATS percentage excludes pushes.
            An empty range displays —.
        </div>
    `;

    $(target).innerHTML = html;
}

function comparisonMetric(label, a, b) {
    if (a === null || b === null) {
        return "";
    }

    const min = Math.min(a, b);
    const offset = min < 0 ? -min : 0;

    const first = a + offset;
    const second = b + offset;

    const total = first + second;

    const width = total > 0
        ? first / total * 100
        : 50;

    return `
        <div class="comparison-row">
            <div class="comparison-value">
                ${fmt(a)}
            </div>

            <div class="comparison-center">
                <div class="comparison-label">
                    ${label}
                </div>

                <div class="comparison-track">
                    <div
                        class="comparison-left"
                        style="width:${width}%"
                    ></div>
                    <div
                        class="comparison-right"
                        style="width:${100 - width}%"
                    ></div>
                </div>
            </div>

            <div class="comparison-value">
                ${fmt(b)}
            </div>
        </div>
    `;
}

function renderComparison() {
    const a = summarize(
        filteredTeamGames(teamASelect.value)
    );

    const b = summarize(
        filteredTeamGames(teamBSelect.value)
    );

    if (!a.games || !b.games) {
        $("comparison").innerHTML = `
            <div class="empty">
                Both teams need matching games
                for this comparison.
            </div>
        `;
        return;
    }

    $("comparison").innerHTML = `
        <div class="history-note">
            Left: ${teamASelect.value}
            · Right: ${teamBSelect.value}
        </div>

        ${comparisonMetric(
            "ATS Win %",
            a.atsPct,
            b.atsPct
        )}

        ${comparisonMetric(
            "Actual Margin",
            a.averageMargin,
            b.averageMargin
        )}

        ${comparisonMetric(
            "Performance vs Spread",
            a.averagePerformance,
            b.averagePerformance
        )}

        ${comparisonMetric(
            "Points Scored",
            a.pointsScored,
            b.pointsScored
        )}

        ${comparisonMetric(
            "Points Allowed",
            a.pointsAllowed,
            b.pointsAllowed
        )}
    `;
}


function renderHistory(name, target) {
    const games = filteredTeamGames(name);

    const otherName = name === teamASelect.value
        ? teamBSelect.value
        : teamASelect.value;

    const otherGames = comparing
        ? filteredTeamGames(otherName)
        : [];

    const weeks = [...new Set([
        ...games.map(game => game.week),
        ...otherGames.map(game => game.week)
    ])].sort((a, b) => b - a);

    const gameMap = new Map(
        games.map(game => [game.week, game])
    );

    const allWeeks = new Set(
        allTeamGames(name).map(game => game.week)
    );

    let html = `
        <h3>${name}</h3>
        <div class="history-intro">
            ${games.length} games ·
            Green = covered · Red = missed
        </div>
    `;

    if (!weeks.length) {
        html += `
            <div class="empty">
                No games match these filters.
            </div>
        `;
    }

    for (const week of weeks) {
        const game = gameMap.get(week);

        if (!game) {
            const label = allWeeks.has(week)
                ? "Filtered out"
                : "Bye / No game";

            html += `
                <div class="history-row">
                    <div class="history-opponent">
                        Week ${week}
                        <small>${label}</small>
                    </div>
                    <div class="history-track"></div>
                    <div class="history-result">—</div>
                </div>
            `;
            continue;
        }

        const capped = Math.min(
            Math.abs(game.performance),
            25
        );

        const width = capped / 25 * 50;
        const positive = game.performance >= 0;
        const position = positive ? 50 : 50 - width;

        html += `
            <div class="history-row">
                <div class="history-opponent">
                    ${
                        game.location === "home"
                            ? "vs"
                            : "@"
                    }
                    ${
                        teamMap()[game.opponent]?.code ||
                        game.opponent
                    }

                    <small>
                        W${game.week} · ${game.ats} ·
                        ${game.pointsFor}–${game.pointsAgainst}
                        <div>Spread ${signed(game.spread)}</div>
                    </small>
                </div>

                <div class="history-track">
                    <div class="history-center"></div>

                    <div
                        class="history-bar ${
                            positive ? "win" : "loss"
                        }"
                        style="
                            left:${position}%;
                            width:${width}%;
                        "
                    ></div>
                </div>

                <div class="history-result ${
                    colorClass(game.performance)
                }">
                    ${signed(game.performance)}
                </div>
            </div>
        `;
    }

    html += `
        <div class="history-note">
            Values show points above or below the
            sportsbook spread.
        </div>
    `;

    $(target).innerHTML = html;
}


function explorerGamesForTeam(name) {
    const ids = new Set(
        filteredTeamGames(name).map(game => game.id)
    );

    return currentData().games
        .filter(game => ids.has(game.id))
        .sort((a, b) =>
            b.week - a.week ||
            b.date.localeCompare(a.date)
        );
}

function filteredExplorerGames() {
    const names = comparing
        ? [teamASelect.value, teamBSelect.value]
        : [teamASelect.value];

    const seen = new Set();
    const games = [];

    for (const name of names) {
        for (const game of explorerGamesForTeam(name)) {
            if (!seen.has(game.id)) {
                seen.add(game.id);
                games.push(game);
            }
        }
    }

    return games.sort((a, b) =>
        b.week - a.week ||
        b.date.localeCompare(a.date)
    );
}

function renderGamesForTeam(name, target) {
    const games = explorerGamesForTeam(name);
    const container = $(target);

    if (!games.length) {
        container.innerHTML = `
            <div class="empty">
                No games match the selected filters.
            </div>
        `;
        return;
    }

    container.innerHTML = games.map(game => `
        <button
            class="game-button ${
                selectedGame && selectedGame.id === game.id
                    ? "active"
                    : ""
            }"
            data-game="${game.id}"
        >
            <img src="${logo(game.away)}" alt="">

            <div class="game-info">
                <strong>
                    ${teamMap()[game.away]?.code} @
                    ${teamMap()[game.home]?.code}
                </strong>
                <small>Week ${game.week}</small>
            </div>

            <div class="game-score">
                ${game.away_score}–${game.home_score}
            </div>

            <img src="${logo(game.home)}" alt="">
        </button>
    `).join("");

    container.querySelectorAll("[data-game]").forEach(
        button => {
            button.addEventListener("click", () => {
                selectedGame = games.find(
                    game => game.id === button.dataset.game
                );

                renderGameList();
                renderGameDetail();
            });
        }
    );
}

function renderGameList() {
    const games = filteredExplorerGames();

    if (
        !selectedGame ||
        !games.some(game => game.id === selectedGame.id)
    ) {
        selectedGame = games[0] || null;
    }

    $("game-explorer").classList.toggle(
        "comparing",
        comparing
    );

    $("game-list-a-title").textContent = comparing
        ? teamASelect.value
        : "Historical Matchups";

    renderGamesForTeam(teamASelect.value, "game-list");

    if (comparing) {
        $("game-list-b-title").textContent = teamBSelect.value;
        renderGamesForTeam(teamBSelect.value, "game-list-b");
    } else {
        $("game-list-b").innerHTML = "";
    }
}

function renderGameDetail() {
    if (!selectedGame) {
        $("game-detail").innerHTML = `
            <div class="empty">
                Select a game to view its results.
            </div>
        `;
        return;
    }

    const game = selectedGame;

    const home = getTeamGameInfo(game, game.home);
    const away = getTeamGameInfo(game, game.away);

    const expectedHomeMargin = -game.home_spread;
    const actualHomeMargin =
        game.home_score - game.away_score;

    const covered =
        home.ats === "W" ? game.home :
        away.ats === "W" ? game.away :
        null;

    const difference = Math.abs(home.performance);

    $("game-detail").innerHTML = `
        <div class="detail-label">
            ${game.season} · Week ${game.week}
            · ${game.date}
        </div>

        <div class="matchup">
            <div>
                <img src="${logo(game.away)}" alt="">
                <strong>
                    ${teamMap()[game.away]?.code}
                </strong>
                <span class="score">
                    ${game.away_score}
                </span>
            </div>

            <div class="vs">FINAL</div>

            <div>
                <img src="${logo(game.home)}" alt="">
                <strong>
                    ${teamMap()[game.home]?.code}
                </strong>
                <span class="score">
                    ${game.home_score}
                </span>
            </div>
        </div>

        <div class="detail-stats">
            <div class="detail-stat">
                <span>HOME SPREAD</span>
                <strong>
                    ${signed(game.home_spread)}
                </strong>
            </div>

            <div class="detail-stat">
                <span>EXPECTED HOME MARGIN</span>
                <strong>
                    ${signed(expectedHomeMargin)}
                </strong>
            </div>

            <div class="detail-stat">
                <span>ACTUAL HOME MARGIN</span>
                <strong>
                    ${signed(actualHomeMargin)}
                </strong>
            </div>
        </div>

        <div class="verdict">
            <strong>Spread Result</strong>

            ${
                covered
                    ? `${covered} covered by
                       ${fmt(difference)} points.`
                    : "The sportsbook spread was a push."
            }

            <div style="margin-top:12px">
                ${game.home}:
                ${
                    home.ats === "W" ? "Covered" :
                    home.ats === "L" ? "Did not cover" :
                    "Push"
                }
            </div>

            <div>
                ${game.away}:
                ${
                    away.ats === "W" ? "Covered" :
                    away.ats === "L" ? "Did not cover" :
                    "Push"
                }
            </div>
        </div>
    `;
}

function populateTeams() {
    const sorted = [...currentData().teams].sort(
        (a, b) => a.team.localeCompare(b.team)
    );

    const previousA = teamASelect.value;
    const previousB = teamBSelect.value;

    teamASelect.innerHTML = "";
    teamBSelect.innerHTML = "";

    for (const select of [teamASelect, teamBSelect]) {
        for (const team of sorted) {
            const option = document.createElement("option");
            option.value = team.team;
            option.textContent = team.team;
            select.appendChild(option);
        }
    }

    const names = sorted.map(team => team.team);

    teamASelect.value = names.includes(previousA)
        ? previousA
        : names.includes("Cincinnati Bengals")
            ? "Cincinnati Bengals"
            : names[0] || "";

    teamBSelect.value = names.includes(previousB)
        ? previousB
        : names.find(name => name !== teamASelect.value)
            || "";

    if (teamASelect.value === teamBSelect.value) {
        teamBSelect.value = names.find(
            name => name !== teamASelect.value
        ) || "";
    }
}

function update() {
    const nameA = teamASelect.value;
    const nameB = teamBSelect.value;

    const gamesA = filteredTeamGames(nameA);

    const summary = comparing
        ? `${gamesA.length} ${nameA} games · ` +
          `${filteredTeamGames(nameB).length} ` +
          `${nameB} games`
        : `${gamesA.length} matching games`;

    $("filter-summary").textContent = summary;

    $("season-label").textContent =
        `${seasonSelect.value} season`;

    $("team-grid").classList.toggle(
        "comparing",
        comparing
    );

    $("breakdown-grid").classList.toggle(
        "comparing",
        comparing
    );

    $("history-grid").classList.toggle(
        "comparing",
        comparing
    );

    $("compare-field").style.display =
        comparing ? "block" : "none";

    $("panel-b").style.display =
        comparing ? "block" : "none";

    $("breakdown-b").style.display =
        comparing ? "block" : "none";

    $("history-b-card").style.display =
        comparing ? "block" : "none";

    $("comparison-section").style.display =
        comparing ? "block" : "none";

    $("compare-toggle").classList.toggle(
        "active",
        comparing
    );

    $("compare-toggle").textContent = comparing
        ? "Close Comparison"
        : "Compare Teams";

    renderTeamPanel(nameA, "panel-a");
    renderBreakdown(nameA, "breakdown-a");
    renderHistory(nameA, "history-a");

    if (comparing) {
        renderTeamPanel(nameB, "panel-b");
        renderBreakdown(nameB, "breakdown-b");
        renderHistory(nameB, "history-b");
        renderComparison();
    }

    const total = currentData().games.length;

    $("coverage-notice").innerHTML = total < 200
        ? `
            <div class="notice">
                ${seasonSelect.value} has ${total}
                completed games matched with
                sportsbook spreads.
                The season may still be in progress.
            </div>
        `
        : "";

    renderGameList();
    renderGameDetail();
}

function resetFilters() {
    $("recent").value = "all";
    $("location").value = "all";
    $("role").value = "all";
    $("opponent-strength").value = "all";

    selectedGame = null;
    update();
}

function setup() {
    const seasons = Object.keys(DATABASE).sort(
        (a, b) => Number(b) - Number(a)
    );

    for (const season of seasons) {
        const option = document.createElement("option");
        option.value = season;
        option.textContent = season;
        seasonSelect.appendChild(option);
    }

    seasonSelect.value = seasons.includes("2026")
        ? "2026"
        : seasons[0];

    populateTeams();

    seasonSelect.addEventListener("change", () => {
        selectedGame = null;
        populateTeams();
        update();
    });

    teamASelect.addEventListener("change", () => {
        selectedGame = null;

        if (teamASelect.value === teamBSelect.value) {
            const alternative = currentData().teams.find(
                team => team.team !== teamASelect.value
            );

            if (alternative) {
                teamBSelect.value = alternative.team;
            }
        }

        update();
    });

    teamBSelect.addEventListener("change", () => {
        selectedGame = null;

        if (teamBSelect.value === teamASelect.value) {
            const alternative = currentData().teams.find(
                team => team.team !== teamBSelect.value
            );

            if (alternative) {
                teamASelect.value = alternative.team;
            }
        }

        update();
    });

    $("compare-toggle").addEventListener("click", () => {
        comparing = !comparing;
        selectedGame = null;
        update();
    });

    for (const id of [
        "recent",
        "location",
        "role",
        "opponent-strength"
    ]) {
        $(id).addEventListener("change", () => {
            selectedGame = null;
            update();
        });
    }

    $("reset").addEventListener(
        "click",
        resetFilters
    );

    update();
}

setup();
</script>
</body>
</html>
"""

    return (
        html.replace("__DATA__", payload)
        .replace("__NAVBAR_CSS__", get_navbar_css())
        .replace("__NAVBAR_HTML__", build_navbar("/nfl/trends"))
    )


if __name__ == "__main__":
    output = Path("/tmp/nfl-team-trends.html")

    output.write_text(
        build_nfl_trends_page(),
        encoding="utf-8",
    )

    print(f"Dashboard generated: {output}")
