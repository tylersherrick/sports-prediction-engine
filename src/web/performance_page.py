
import csv
import json
from pathlib import Path

from src.web.components.navbar import build_navbar, get_navbar_css


DATA_DIR = Path("data/predictions")


def load_json(filename):
    path = DATA_DIR / filename

    if not path.exists():
        return []

    with path.open(encoding="utf-8") as file:
        data = json.load(file)

    return data if isinstance(data, list) else []



def load_historical_games():
    """Retrospective market evaluations, separate from frozen live picks."""
    processed = Path("data/processed")
    results = []

    for league in ("nfl", "nhl"):
        market_file = processed / f"{league}_historical_markets.csv"
        games_file = processed / f"{league}_games.csv"
        if not market_file.exists():
            continue

        dates = {}
        if games_file.exists():
            with games_file.open(newline="", encoding="utf-8") as file:
                for row in csv.DictReader(file):
                    if row.get("game_id"):
                        dates[str(row["game_id"])] = row.get("date")

        def numeric(value):
            try:
                number = float(value)
                return number if number == number and abs(number) != float("inf") else None
            except (ValueError, TypeError):
                return None

        with market_file.open(newline="", encoding="utf-8") as file:
            for row in csv.DictReader(file):
                game_id = str(row.get("game_id", ""))
                if not game_id:
                    continue

                confidence = numeric(row.get("model_confidence"))
                if confidence is not None and not 0 <= confidence <= 1:
                    confidence = None

                def result_of(key):
                    value = (row.get(key) or "N/A").upper()
                    return value if value in ("WIN", "LOSS", "PUSH") else "N/A"

                results.append({
                    "game_id": game_id,
                    "league": league.upper(),
                    "game_date": dates.get(game_id) or row.get("date") or None,
                    "away_team": row.get("away_team"),
                    "home_team": row.get("home_team"),
                    "away_score": numeric(row.get("away_score")),
                    "home_score": numeric(row.get("home_score")),
                    "confidence": confidence,
                    "moneyline_pick": row.get("moneyline_pick"),
                    "moneyline_result": result_of("moneyline_result"),
                    "home_moneyline": numeric(row.get("home_moneyline")),
                    "away_moneyline": numeric(row.get("away_moneyline")),
                    "model_home_margin": numeric(row.get("model_home_margin")),
                    "home_handicap": numeric(row.get("market_home_spread" if league == "nfl" else "home_puck_line")),
                    "spread_pick": row.get("spread_pick" if league == "nfl" else "puck_line_pick"),
                    "spread_result": result_of("spread_result" if league == "nfl" else "puck_line_result"),
                    "model_total": numeric(row.get("model_total")),
                    "total_line": numeric(row.get("total_line")),
                    "total_pick": row.get("total_pick"),
                    "total_result": result_of("total_result"),
                })

    return results


def build_performance_page():
    database = {}

    for league in ("nfl", "nhl"):
        predictions = load_json(
            f"{league}_predictions.json"
        )

        grades = load_json(
            f"{league}_grades.json"
        )

        grades_by_id = {
            str(record["game_id"]): record
            for record in grades
        }

        games = []

        for record in predictions:
            game_id = str(record["game_id"])
            prediction = record.get("prediction", {})
            grade = grades_by_id.get(game_id)

            games.append({
                "game_id": game_id,
                "league": league.upper(),
                "game_date": record.get("game_date"),
                "recorded_at": record.get("recorded_at"),
                "home_team": record.get("home_team"),
                "away_team": record.get("away_team"),
                "prediction": prediction,
                "grade": grade,
            })

        database[league] = games

    database["historical"] = load_historical_games()

    payload = json.dumps(
        database,
        allow_nan=False,
    ).replace("<", "\\u003c")

    html = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">

<title>Model Performance | Prediction Engine</title>

<style>
:root {
    --bg: #f4f5f7;
    --card: #ffffff;
    --text: #19212e;
    --muted: #788294;
    --border: #e2e6ec;
    --accent: #2563eb;
    --green: #16834a;
    --red: #dc3545;
    --amber: #a56a0a;
}

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont,
        "Segoe UI", sans-serif;
}

main {
    max-width: 1260px;
    margin: 0 auto;
    padding: 35px 24px 70px;
}

.page-heading {
    margin-bottom: 26px;
}

h1 {
    font-size: 29px;
    margin: 0 0 8px;
    letter-spacing: -0.6px;
}

.subtitle {
    color: var(--muted);
    font-size: 14px;
    margin: 0;
}

.filters {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 24px;
}

button, select {
    padding: 10px 15px;
    border: 1px solid var(--border);
    background: var(--card);
    border-radius: 8px;
    color: var(--text);
    font: inherit;
    font-size: 14px;
    cursor: pointer;
}

button.active {
    background: var(--accent);
    color: white;
    border-color: var(--accent);
}

.stats {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 15px;
    margin-bottom: 25px;
}

.card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 21px;
}

.stat-label {
    color: var(--muted);
    font-size: 13px;
    margin-bottom: 9px;
}

.stat-value {
    font-size: 29px;
    font-weight: 750;
    letter-spacing: -0.5px;
}

.stat-detail {
    margin-top: 7px;
    color: var(--muted);
    font-size: 12px;
}

.section-heading {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin: 28px 0 14px;
}

h2 {
    margin: 0;
    font-size: 19px;
}

.table-wrapper {
    overflow-x: auto;
    background: white;
    border: 1px solid var(--border);
    border-radius: 12px;
}

table {
    width: 100%;
    border-collapse: collapse;
    min-width: 850px;
}

th {
    padding: 14px 16px;
    text-align: left;
    color: var(--muted);
    background: #fafbfc;
    font-size: 12px;
    font-weight: 650;
    white-space: nowrap;
}

td {
    padding: 15px 16px;
    font-size: 13px;
    border-top: 1px solid var(--border);
    vertical-align: middle;
}

.team-matchup {
    font-weight: 650;
}

.secondary {
    color: var(--muted);
    font-size: 12px;
    margin-top: 4px;
}

.result {
    display: inline-block;
    font-size: 11px;
    font-weight: 750;
    padding: 5px 9px;
    border-radius: 6px;
}

.result.WIN {
    background: #e5f5ea;
    color: var(--green);
}

.result.LOSS {
    background: #fde9eb;
    color: var(--red);
}

.result.PUSH {
    background: #fff3db;
    color: var(--amber);
}

.result.PENDING {
    background: #edf0f5;
    color: #657083;
}

.empty {
    text-align: center;
    color: var(--muted);
    padding: 38px;
}

.summary-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 15px;
    margin-top: 20px;
}

.metric-title {
    font-weight: 700;
    font-size: 15px;
    margin-bottom: 12px;
}

.metric-line {
    color: var(--muted);
    font-size: 13px;
    margin-top: 7px;
}

.metric-line strong {
    color: var(--text);
}

@media(max-width: 850px) {
    .stats {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .summary-grid {
        grid-template-columns: 1fr;
    }
}

@media(max-width: 460px) {
    main {
        padding: 24px 14px;
    }

    .stats {
        gap: 9px;
    }

    .card {
        padding: 15px;
    }

    .stat-value {
        font-size: 24px;
    }

    h1 {
        font-size: 25px;
    }
}

/* Historical backtests use their own view and never affect live stats. */
#live-view[hidden], #historical-view[hidden] { display: none !important; }
.mode-switch { display: flex; gap: 9px; flex-wrap: wrap; margin: 20px 0 22px; }
.mode-switch button, .historical-filters button {
    border: 1px solid var(--border); background: var(--card);
    color: var(--text); border-radius: 8px; padding: 10px 16px;
    cursor: pointer; font: inherit; font-size: 14px; font-weight: 600;
}
.mode-switch button.active, .historical-filters button.active {
    color: white; background: var(--accent); border-color: var(--accent);
}
.historical-filters { display: flex; gap: 8px; flex-wrap: wrap; margin: 16px 0; }
.backtest-note { color: var(--muted); margin: 6px 0 18px; font-size: 14px; line-height: 1.5; }
.historical-table { width: 100%; border-collapse: collapse; }
.historical-table th, .historical-table td { padding: 13px 14px; text-align: left; border-bottom: 1px solid var(--border); }
.historical-table th { color: var(--muted); font-size: 12px; text-transform: uppercase; white-space: nowrap; }
.historical-table td { font-size: 13px; }
.historical-table .result { display: inline-block; }


/* PERFORMANCE TABLE RESPONSIVE FIX */
.table-wrapper {
    width: 100%;
    overflow-x: visible;
}

.table-wrapper table {
    width: 100%;
    min-width: 0;
    table-layout: fixed;
    border-collapse: collapse;
}

.table-wrapper th,
.table-wrapper td {
    padding: 15px 10px;
    vertical-align: middle;
    overflow-wrap: anywhere;
    word-break: normal;
    font-size: 13px;
    line-height: 1.45;
}

.table-wrapper th:nth-child(1) { width: 10%; }
.table-wrapper th:nth-child(2) { width: 8%; }
.table-wrapper th:nth-child(3) { width: 24%; }
.table-wrapper th:nth-child(4) { width: 18%; }
.table-wrapper th:nth-child(5) { width: 17%; }
.table-wrapper th:nth-child(6) { width: 14%; }
.table-wrapper th:nth-child(7) { width: 9%; }

.table-wrapper .team-matchup {
    font-weight: 650;
    line-height: 1.4;
}

.table-wrapper .secondary {
    margin-top: 5px;
}

.table-wrapper .result {
    display: inline-block;
    white-space: nowrap;
    font-size: 11px;
}

@media (max-width: 760px) {
    .table-wrapper {
        background: transparent;
        border: 0;
        overflow: visible;
    }

    .table-wrapper table,
    .table-wrapper tbody {
        display: block;
        width: 100%;
        min-width: 0;
    }

    .table-wrapper thead {
        display: none;
    }

    .table-wrapper tr {
        display: grid;
        grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
        gap: 12px;
        background: var(--card);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 16px;
        margin-bottom: 12px;
    }

    .table-wrapper td {
        display: block;
        width: auto;
        padding: 0;
        border: 0;
        font-size: 13px;
    }

    .table-wrapper td:nth-child(3) {
        grid-column: 1 / -1;
        grid-row: 1;
        font-size: 15px;
    }

    .table-wrapper td:nth-child(1),
    .table-wrapper td:nth-child(2) {
        color: var(--muted);
    }

    .table-wrapper td:nth-child(4)::before,
    .table-wrapper td:nth-child(5)::before,
    .table-wrapper td:nth-child(6)::before,
    .table-wrapper td:nth-child(7)::before {
        display: block;
        color: var(--muted);
        font-size: 11px;
        font-weight: 700;
        margin-bottom: 5px;
    }

    .table-wrapper td:nth-child(4)::before { content: "MONEYLINE"; }
    .table-wrapper td:nth-child(5)::before { content: "SPREAD / PUCK LINE"; }
    .table-wrapper td:nth-child(6)::before { content: "TOTAL"; }
    .table-wrapper td:nth-child(7)::before { content: "STATUS"; }

    .table-wrapper td.empty {
        grid-column: 1 / -1;
    }
}


/* LIVE GAME CARDS V1 */
table:has(.live-game-cards) {
    border: 0;
    background: transparent;
}
table:has(.live-game-cards) thead {
    display: none;
}
table:has(.live-game-cards) tbody,
table:has(.live-game-cards) tr,
table:has(.live-game-cards) td {
    display: block;
    width: 100%;
    border: 0;
    padding: 0;
}
.table-wrapper:has(.live-game-cards) {
    border: 0;
    background: transparent;
    overflow: visible;
}
.live-game-cards {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
}
.live-game-card {
    min-width: 0;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 15px;
    padding: 22px;
}
.live-card-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    color: var(--muted);
    font-size: 12px;
}
.live-card-status {
    background: #edf0f5;
    border-radius: 6px;
    padding: 5px 9px;
    font-weight: 700;
    white-space: nowrap;
}
.live-card-matchup {
    margin-top: 14px;
    font-size: 18px;
    font-weight: 750;
    line-height: 1.4;
}
.live-card-score {
    font-size: 12px;
    color: var(--muted);
    margin-top: 5px;
}
.live-card-pick {
    margin-top: 19px;
    padding: 17px;
    border-radius: 11px;
    background: #f3f6fb;
}
.live-card-label {
    font-size: 11px;
    color: var(--muted);
    text-transform: uppercase;
    font-weight: 750;
    letter-spacing: .6px;
}
.live-card-team {
    font-size: 16px;
    font-weight: 700;
    margin-top: 7px;
}
.live-card-confidence {
    font-size: 35px;
    font-weight: 800;
    color: #16834a;
    letter-spacing: -1px;
    margin-top: 6px;
    font-variant-numeric: tabular-nums;
}
.live-card-confidence-note {
    font-size: 12px;
    color: var(--muted);
}
.live-card-markets {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 15px;
    margin-top: 18px;
}
.live-card-market-value {
    margin-top: 7px;
    font-size: 14px;
    font-weight: 650;
    overflow-wrap: anywhere;
}
@media (max-width: 760px) {
    .live-game-cards {
        grid-template-columns: 1fr;
    }
    .live-game-card {
        padding: 18px;
    }
}


/* One complete betting analysis per historical matchup. */
.historical-game-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
.historical-game-card { border: 1px solid var(--border); border-radius: 14px; padding: 16px; min-width: 0; }
.historical-game-top { display: flex; justify-content: space-between; align-items: start; gap: 12px; margin-bottom: 14px; }
.historical-game-score { font-weight: 700; white-space: nowrap; }
.historical-market-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.historical-market { border: 1px solid var(--border); border-radius: 10px; padding: 12px; min-width: 0; }
.historical-market-name { color: var(--muted); font-size: 11px; text-transform: uppercase; margin-bottom: 6px; }
.historical-market-pick { font-weight: 700; font-size: 13px; overflow-wrap: anywhere; }
.historical-market-detail { color: var(--muted); font-size: 11px; line-height: 1.5; margin-top: 6px; }
.historical-market-outcome { margin-top: 8px; }
@media (max-width: 1100px) { .historical-game-grid { grid-template-columns: 1fr; } }
@media (max-width: 600px) { .historical-market-grid { grid-template-columns: 1fr; } }


/* SITEWIDE NAVBAR — SINGLE SHARED SOURCE */
__NAVBAR_CSS__

/* PERFORMANCE PAGE — MATCH NHL RESEARCH PAGE SCALE */
:root {
    --bg: #f3f4f6;
    --card: #ffffff;
    --text: #202633;
    --muted: #7d8595;
    --border: #dce0e5;
    --accent: #304b76;
    --green: #16845c;
    --red: #c4434b;
}

body {
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
}

main {
    width: calc(100% - 64px);
    max-width: 1180px;
    margin: 0 auto;
    padding: 22px 0 48px;
}

.page-heading {
    margin: 0 0 18px;
}

.eyebrow {
    color: #304b76;
    font-size: 12px;
    font-weight: 850;
    letter-spacing: 1.5px;
    text-transform: uppercase;
}

h1 {
    margin: 7px 0 8px;
    font-size: clamp(27px, 3vw, 32px);
    line-height: 1.2;
    letter-spacing: -1px;
    font-weight: 800;
}

.subtitle {
    font-size: 15px;
    line-height: 1.5;
    color: #7d8595;
}

h2 {
    font-size: 19px;
    letter-spacing: -0.4px;
    font-weight: 800;
}

.mode-switch {
    margin: 16px 0 17px;
    gap: 8px;
}

.filters {
    margin-bottom: 17px;
    gap: 9px;
}

button, select, .mode-switch button, .historical-filters button {
    min-height: 38px;
    padding: 8px 12px;
    font-size: 12px;
    font-weight: 750;
    border-radius: 8px;
}

.stats {
    gap: 11px;
    margin-bottom: 17px;
}

.card {
    border-color: var(--border);
    border-radius: 14px;
    padding: 16px;
    box-shadow: 0 4px 14px rgba(24, 33, 52, 0.035);
}

.stat-label {
    font-size: 11px;
    font-weight: 800;
    margin-bottom: 5px;
}

.stat-value {
    font-size: 23px;
    font-weight: 850;
    line-height: 1.2;
}

.stat-detail {
    font-size: 11px;
    margin-top: 5px;
}

.section-heading {
    margin: 20px 0 10px;
}

.summary-grid {
    gap: 11px;
    margin-top: 12px;
}

.metric-title {
    font-size: 13px;
    margin-bottom: 8px;
}

.metric-line {
    font-size: 12px;
    margin-top: 5px;
}

.table-wrapper {
    border-color: var(--border);
    border-radius: 12px;
}

.table-wrapper th, .table-wrapper td {
    padding: 10px 9px;
    font-size: 12px;
    line-height: 1.4;
}

.table-wrapper th {
    font-size: 10px;
    font-weight: 850;
}

.live-game-cards, .historical-game-grid {
    gap: 12px;
}

.live-game-card {
    padding: 16px;
    border-radius: 13px;
}

.live-card-matchup {
    margin-top: 10px;
    font-size: 15px;
}

.live-card-pick {
    margin-top: 13px;
    padding: 13px;
}

.live-card-team {
    font-size: 14px;
}

.live-card-confidence {
    font-size: 26px;
}

.live-card-markets {
    gap: 11px;
    margin-top: 13px;
}

.historical-filters {
    margin: 12px 0;
}

.backtest-note {
    font-size: 12px;
    margin: 7px 0 13px;
}

.historical-game-card {
    padding: 13px;
}

.historical-market {
    padding: 10px;
}

@media (max-width: 760px) {
    .table-wrapper td { padding: 0; }
}

@media (max-width: 650px) {
    main { width: calc(100% - 28px); padding: 20px 0 44px; }
    h1 { font-size: 27px; }
    .stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .card { padding: 13px; }
    .live-game-card { padding: 14px; }
}

</style>
</head>

<body>

__NAVBAR_HTML__

<main>
    <div class="page-heading">
        <div class="eyebrow">PREDICTION ENGINE / MODEL RESEARCH</div>
        <h1>Model Performance</h1>
        <p class="subtitle">
            Historical predictions, game results,
            and model accuracy.
        </p>
    </div>

    <div class="mode-switch" aria-label="Performance data source">
        <button class="active" type="button" data-mode="live">Live Predictions</button>
        <button type="button" data-mode="historical">Historical Backtests</button>
    </div>

    <div id="live-view">
    <div class="filters">
        <button class="active" data-league="all">All Leagues</button>
        <button data-league="nfl">NFL</button>
        <button data-league="nhl">NHL</button>

        <select id="status-filter">
            <option value="all">All Games</option>
            <option value="graded">Completed</option>
            <option value="pending">Pending</option>
        </select>
    </div>

    <div class="stats" id="stats"></div>

    <div class="section-heading">
        <h2>Prediction Accuracy</h2>
    </div>

    <div class="summary-grid" id="accuracy"></div>

    <div class="section-heading">
        <h2>Prediction History</h2>
        <span class="secondary" id="game-count"></span>
    </div>

    <div class="table-wrapper">
        <table>
            <thead>
                <tr>
                    <th>Date</th>
                    <th>League</th>
                    <th>Matchup</th>
                    <th>Moneyline</th>
                    <th>Spread / Puck Line</th>
                    <th>Total</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody id="history"></tbody>
        </table>
    </div>

    </div><!-- live-view -->

    <div id="historical-view" hidden>
        <p class="backtest-note">
            Retrospective evaluations made using historical game data. These are
            <strong>not</strong> picks recorded before the games started. Moneyline,
            spread/puck line and totals use saved historical sportsbook lines whose capture times are unverified.
        </p>
        <div class="historical-filters" aria-label="Backtest league">
            <button type="button" class="active" data-backtest-league="all">All Leagues</button>
            <button type="button" data-backtest-league="nfl">NFL</button>
            <button type="button" data-backtest-league="nhl">NHL</button>
        </div>
        <div class="stats" id="historical-stats"></div>
        <div class="section-heading"><h2>Accuracy by Confidence</h2></div>
        <div class="summary-grid" id="historical-confidence"></div>
        <div class="section-heading">
            <h2>Historical Game Results</h2>
            <span class="secondary" id="historical-count"></span>
        </div>
        <div class="historical-game-grid" id="historical-history"></div>
    </div><!-- historical-view -->

</main>

<script>
const database = __PAYLOAD__;

let selectedLeague = "all";
let selectedStatus = "all";

function escapeHtml(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

function formatNumber(value, digits = 1) {
    const number = Number(value);
    return Number.isFinite(number)
        ? number.toFixed(digits)
        : "—";
}

function formatDate(value) {
    if (!value) return "—";

    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "—";

    return date.toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        year: "numeric"
    });
}

function allGames() {
    return [...database.nfl, ...database.nhl];
}

function selectedGames() {
    return allGames()
        .filter(game =>
            selectedLeague === "all" ||
            game.league.toLowerCase() === selectedLeague
        )
        .sort((a, b) => {
            const aPending = !a.grade;
            const bPending = !b.grade;

            // Upcoming games appear before completed games.
            if (aPending !== bPending) {
                return aPending ? -1 : 1;
            }

            const aTime = new Date(a.game_date).getTime();
            const bTime = new Date(b.game_date).getTime();

            // Pending: earliest first. Completed: newest first.
            return aPending ? aTime - bTime : bTime - aTime;
        });
}

function getGrades(game) {
    return game.grade?.grades || {};
}

function badge(result) {
    const status = ["WIN", "LOSS", "PUSH"].includes(result)
        ? result
        : "PENDING";

    return `<span class="result ${status}">${status}</span>`;
}

function winRate(results) {
    const wins = results.filter(x => x === "WIN").length;
    const losses = results.filter(x => x === "LOSS").length;
    const pushes = results.filter(x => x === "PUSH").length;
    const decisions = wins + losses;

    return {
        wins,
        losses,
        pushes,
        percent: decisions
            ? (100 * wins / decisions).toFixed(1) + "%"
            : "—"
    };
}

function getResult(game, market) {
    return getGrades(game)[market]?.result ?? null;
}

function renderStats(games) {
    const completed = games.filter(g => g.grade);
    const pending = games.length - completed.length;

    const ml = completed
        .map(g => getResult(g, "moneyline"))
        .filter(Boolean);

    const mlStats = winRate(ml);

    const stats = [
        ["Total Predictions", games.length, "Saved before kickoff"],
        ["Graded Games", completed.length, "Final results recorded"],
        ["Pending Games", pending, "Awaiting final scores"],
        ["Moneyline Win Rate", mlStats.percent,
            `${mlStats.wins} wins · ${mlStats.losses} losses`]
    ];

    document.getElementById("stats").innerHTML =
        stats.map(([label, value, detail]) => `
            <div class="card">
                <div class="stat-label">${escapeHtml(label)}</div>
                <div class="stat-value">${escapeHtml(value)}</div>
                <div class="stat-detail">${escapeHtml(detail)}</div>
            </div>
        `).join("");
}

function metricCard(title, results) {
    const summary = winRate(results);

    return `
        <div class="card">
            <div class="metric-title">${escapeHtml(title)}</div>
            <div class="stat-value">${summary.percent}</div>
            <div class="metric-line">
                Wins: <strong>${summary.wins}</strong>
            </div>
            <div class="metric-line">
                Losses: <strong>${summary.losses}</strong>
            </div>
            <div class="metric-line">
                Pushes: <strong>${summary.pushes}</strong>
            </div>
        </div>
    `;
}

function renderAccuracy(games) {
    const completed = games.filter(g => g.grade);

    const moneylines = completed
        .map(g => getResult(g, "moneyline"))
        .filter(Boolean);

    const spreads = completed
        .map(g => getResult(g, "spread"))
        .filter(Boolean);

    const totals = completed
        .map(g => getResult(g, "total"))
        .filter(Boolean);

    document.getElementById("accuracy").innerHTML =
        metricCard("Moneyline", moneylines) +
        metricCard("NFL Spread", spreads) +
        metricCard("NFL Over / Under", totals);
}


function formatGameDateTime(value) {
    if (!value) return "Date unavailable";

    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "Date unavailable";

    const day = date.toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        year: "numeric",
        timeZone: "America/Chicago"
    });

    if (/^\\d{4}-\\d{2}-\\d{2}$/.test(value)) return day;

    const time = date.toLocaleTimeString("en-US", {
        hour: "numeric",
        minute: "2-digit",
        timeZone: "America/Chicago"
    });

    return `${day} · ${time} CT`;
}

function renderHistory(games) {
    let filtered = games;

    if (selectedStatus === "graded") {
        filtered = games.filter(g => g.grade);
    } else if (selectedStatus === "pending") {
        filtered = games.filter(g => !g.grade);
    }

    document.getElementById("game-count").textContent =
        `${filtered.length} games`;

    if (!filtered.length) {
        document.getElementById("history").innerHTML = `
            <tr>
                <td colspan="7" class="empty">
                    No predictions match these filters.
                </td>
            </tr>
        `;
        return;
    }

    if (filtered.every(game => Boolean(game.recorded_at))) {
        document.getElementById("history").innerHTML = `
            <tr><td colspan="7">
                <div class="live-game-cards">
                    ${filtered.map(game => {
                        const prediction = game.prediction || {};
                        const winner = prediction.winner || {};
                        const spread = prediction.spread || {};
                        const puck = prediction.puck_line || {};
                        const total = prediction.total || {};
                        const probability = Number(winner.probability);
                        const confidence = winner.probability != null
                            && Number.isFinite(probability)
                            ? (probability * 100).toFixed(1) + "%"
                            : "—";

                        const lineText = game.league === "NFL"
                            ? (() => {
                                const team = spread.edge_team || spread.model_team;
                                if (!team || spread.model_line == null) return "—";

                                const modelLine = Number(spread.model_line);
                                const line = team === spread.model_team
                                    ? modelLine
                                    : -modelLine;

                                return team + " " +
                                    (line > 0 ? "+" : "") + line.toFixed(1);
                            })()
                            : puck.team
                                ? puck.team + " " + formatNumber(puck.line, 2)
                                : "—";

                        const totalText = game.league === "NFL"
                            ? (total.lean
                                ? total.lean.toUpperCase() + " " + (total.market_total ?? "—")
                                : total.model_total != null
                                    ? "Model " + total.model_total
                                    : "—")
                            : total.predicted_total != null
                                ? "Model " + total.predicted_total
                                : "—";

                        const score = game.grade
                            ? game.grade.away_score + "–" + game.grade.home_score
                            : "Awaiting result";

                        return `
                            <article class="live-game-card">
                                <div class="live-card-top">
                                    <span>${escapeHtml(game.league)} · ${escapeHtml(formatGameDateTime(game.game_date))}</span>
                                    <span class="live-card-status">${game.grade ? "COMPLETED" : "PENDING"}</span>
                                </div>
                                <div class="live-card-matchup">
                                    ${escapeHtml(game.away_team)} @ ${escapeHtml(game.home_team)}
                                </div>
                                <div class="live-card-score">${escapeHtml(score)}</div>
                                <div class="live-card-pick">
                                    <div class="live-card-label">Moneyline Pick</div>
                                    <div class="live-card-team">${escapeHtml(winner.pick || "—")}</div>
                                    <div class="live-card-confidence">${escapeHtml(confidence)}</div>
                                    <div class="live-card-confidence-note">Model confidence</div>
                                    ${game.grade ? badge(getResult(game, "moneyline")) : ""}
                                </div>
                                <div class="live-card-markets">
                                    <div>
                                        <div class="live-card-label">${game.league === "NFL" ? "Spread" : "Puck Line"}</div>
                                        <div class="live-card-market-value">${escapeHtml(lineText)}</div>
                                    </div>
                                    <div>
                                        <div class="live-card-label">Predicted Total</div>
                                        <div class="live-card-market-value">${escapeHtml(totalText)}</div>
                                    </div>
                                </div>
                            </article>
                        `;
                    }).join("")}
                </div>
            </td></tr>
        `;
        return;
    }

    document.getElementById("history").innerHTML =
        filtered.map(game => {
            const prediction = game.prediction || {};
            const grades = getGrades(game);

            const winner = prediction.winner || {};
            const spread = prediction.spread || {};
            const puck = prediction.puck_line || {};
            const total = prediction.total || {};

            const confidence = winner.probability != null
                ? ` (${(Number(winner.probability) * 100).toFixed(1)}%)`
                : "";

            const moneylineText = winner.pick
                ? `${winner.pick}${confidence}`
                : "—";

            let lineText = "—";

            if (game.league === "NFL") {
                if (spread.edge_team) {
                    lineText = `${spread.edge_team} (edge)`;
                } else if (spread.model_team) {
                    lineText = `${spread.model_team} ${spread.model_line}`;
                }
            } else if (puck.team) {
                lineText = `${puck.team} ${formatNumber(puck.line, 2)}`;
            }

            let totalText = "—";

            if (game.league === "NFL") {
                if (total.lean) {
                    totalText = `${total.lean.toUpperCase()} ${total.market_total ?? "—"}`;
                } else if (total.model_total != null) {
                    totalText = `Model ${total.model_total}`;
                }
            } else if (total.predicted_total != null) {
                totalText = `Model ${total.predicted_total}`;
            }

            const score = game.grade
                ? `${game.grade.away_score}–${game.grade.home_score}`
                : "Awaiting result";

            const status = game.grade ? "GRADED" : "PENDING";

            return `
                <tr>
                    <td>${escapeHtml(formatDate(game.game_date))}</td>
                    <td><strong>${escapeHtml(game.league)}</strong></td>
                    <td>
                        <div class="team-matchup">
                            ${escapeHtml(game.away_team)} @
                            ${escapeHtml(game.home_team)}
                        </div>
                        <div class="secondary">${escapeHtml(score)}</div>
                    </td>
                    <td>
                        ${escapeHtml(moneylineText)}
                        <div class="secondary">
                            ${badge(grades.moneyline?.result)}
                        </div>
                    </td>
                    <td>
                        ${escapeHtml(lineText)}
                        <div class="secondary">
                            ${game.league === "NFL"
                                ? badge(grades.spread?.result)
                                : "Model margin only"}
                        </div>
                    </td>
                    <td>
                        ${escapeHtml(totalText)}
                        <div class="secondary">
                            ${game.league === "NFL"
                                ? badge(grades.total?.result)
                                : "Model total only"}
                        </div>
                    </td>
                    <td>${escapeHtml(status)}</td>
                </tr>
            `;
        }).join("");
}

function render() {
    const games = selectedGames();

    renderStats(games);
    renderAccuracy(games);
    renderHistory(games);
}

document.querySelectorAll("[data-league]").forEach(button => {
    button.addEventListener("click", () => {
        selectedLeague = button.dataset.league;

        document.querySelectorAll("[data-league]")
            .forEach(item => item.classList.remove("active"));

        button.classList.add("active");
        render();
    });
});

document.getElementById("status-filter")
    .addEventListener("change", event => {
        selectedStatus = event.target.value;
        render();
    });

render();

let selectedBacktestLeague = "all";

function historicalGames() {
    return (database.historical || [])
        .filter(g => selectedBacktestLeague === "all" ||
            g.league.toLowerCase() === selectedBacktestLeague)
        .sort((a, b) => new Date(b.game_date || 0) - new Date(a.game_date || 0));
}

function renderHistorical() {
    const games = historicalGames();
    const marketStats = [
        ["Moneyline", "moneyline_result"],
        ["Spread / Puck Line", "spread_result"],
        ["Over / Under", "total_result"]
    ];

    const stats = [["Games Evaluated", String(games.length), "Historical matchups"]];
    for (const [label, field] of marketStats) {
        const record = winRate(games.map(g => g[field]));
        const pushes = games.filter(g => g[field] === "PUSH").length;
        stats.push([`${label} Win Rate`, record.percent,
            `${record.wins}–${record.losses} · ${pushes} pushes`]);
    }

    document.getElementById("historical-stats").innerHTML =
        stats.map(([label, value, detail]) => `<div class="card">
            <div class="stat-label">${escapeHtml(label)}</div>
            <div class="stat-value">${escapeHtml(value)}</div>
            <div class="stat-detail">${escapeHtml(detail)}</div>
        </div>`).join("");

    document.getElementById("historical-confidence").innerHTML =
        [0.60, 0.65, 0.70].map(threshold => {
            const group = games.filter(g => g.confidence != null &&
                Number(g.confidence) >= threshold &&
                ["WIN", "LOSS"].includes(g.moneyline_result));
            const record = winRate(group.map(g => g.moneyline_result));
            return `<div class="card">
                <div class="metric-title">${Math.round(threshold * 100)}%+ ML Confidence</div>
                <div class="stat-value">${record.percent}</div>
                <div class="metric-line">Record: <strong>${record.wins}–${record.losses}</strong></div>
                <div class="metric-line">Games: <strong>${group.length}</strong></div>
            </div>`;
        }).join("");

    const number = (value, decimals = 1) => value == null || !Number.isFinite(Number(value))
        ? "—" : Number(value).toFixed(decimals);
    const signed = value => value == null || !Number.isFinite(Number(value))
        ? "" : `${Number(value) > 0 ? "+" : ""}${number(value)}`;
    const validPick = value => value && value !== "nan" ? escapeHtml(value) : "Unavailable";

    const marketCard = (title, pick, detail, outcome) => `<div class="historical-market">
        <div class="historical-market-name">${escapeHtml(title)}</div>
        <div class="historical-market-pick">${pick}</div>
        <div class="historical-market-detail">${detail}</div>
        <div class="historical-market-outcome">${badge(outcome)}</div>
    </div>`;

    document.getElementById("historical-count").textContent = `${games.length} games`;
    document.getElementById("historical-history").innerHTML = games.length
        ? games.map(g => {
            const mlOdds = g.moneyline_pick === g.home_team
                ? g.home_moneyline : g.away_moneyline;
            const mlDetail = `Confidence: ${g.confidence == null ? "—" :
                number(100 * g.confidence) + "%"} · Odds: ${signed(mlOdds) || "—"}`;
            const homeSide = g.spread_pick === g.home_team;
            const handicap = g.home_handicap == null ? "—" :
                signed(homeSide ? g.home_handicap : -g.home_handicap);
            const spreadDetail = `Market: ${handicap} · Model home margin: ${signed(g.model_home_margin) || "—"}`;
            const totalDetail = `Model: ${number(g.model_total)} · Market: ${number(g.total_line)}`;
            const score = g.away_score == null || g.home_score == null
                ? "Final score unavailable"
                : `${number(g.away_score, 0)}–${number(g.home_score, 0)}`;
            return `<article class="historical-game-card">
                <div class="historical-game-top">
                    <div><strong>${escapeHtml(g.away_team)} @ ${escapeHtml(g.home_team)}</strong>
                    <div class="secondary">${escapeHtml(formatDate(g.game_date))} · ${escapeHtml(g.league)}</div></div>
                    <div class="historical-game-score">${escapeHtml(score)}</div>
                </div>
                <div class="historical-market-grid">
                    ${marketCard("Moneyline", validPick(g.moneyline_pick), mlDetail, g.moneyline_result)}
                    ${marketCard(g.league === "NFL" ? "Spread" : "Puck Line",
                        `${validPick(g.spread_pick)} ${handicap}`, spreadDetail, g.spread_result)}
                    ${marketCard("Over / Under", validPick(g.total_pick), totalDetail, g.total_result)}
                </div>
            </article>`;
        }).join("")
        : `<div class="empty">No historical results for this league.</div>`;
}

document.querySelectorAll("[data-mode]").forEach(button => {
    button.addEventListener("click", () => {
        const historical = button.dataset.mode === "historical";
        document.getElementById("historical-view").hidden = !historical;
        document.getElementById("live-view").hidden = historical;
        document.querySelectorAll("[data-mode]").forEach(b =>
            b.classList.toggle("active", b === button));
        if (historical) renderHistorical();
    });
});

document.querySelectorAll("[data-backtest-league]").forEach(button => {
    button.addEventListener("click", () => {
        selectedBacktestLeague = button.dataset.backtestLeague;
        document.querySelectorAll("[data-backtest-league]").forEach(b =>
            b.classList.toggle("active", b === button));
        renderHistorical();
    });
});

renderHistorical();

</script>

</body>
</html>
"""

    return (
        html.replace("__PAYLOAD__", payload)
        .replace("__NAVBAR_CSS__", get_navbar_css())
        .replace("__NAVBAR_HTML__", build_navbar("/performance"))
    )
