
import json
from pathlib import Path


DATA_DIR = Path("data/predictions")


def load_json(filename):
    path = DATA_DIR / filename

    if not path.exists():
        return []

    with path.open(encoding="utf-8") as file:
        data = json.load(file)

    return data if isinstance(data, list) else []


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

nav {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 22px;
    background: #19212e;
    padding: 17px max(24px, calc((100% - 1260px) / 2));
}

nav a {
    color: #d4dce8;
    text-decoration: none;
    font-weight: 600;
    font-size: 14px;
}

nav a.active {
    color: #ffffff;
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
</style>
</head>

<body>

<nav>
    <a href="/picks">Picks</a>
    <a href="/nfl/trends">NFL Trends</a>
    <a href="/nhl/trends">NHL Trends</a>
    <a class="active" href="/performance">Performance</a>
</nav>

<main>
    <div class="page-heading">
        <h1>Model Performance</h1>
        <p class="subtitle">
            Historical predictions, game results,
            and model accuracy.
        </p>
    </div>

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
        .sort((a, b) =>
            new Date(b.game_date) - new Date(a.game_date)
        );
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

    document.getElementById("history").innerHTML =
        filtered.map(game => {
            const prediction = game.prediction || {};
            const grades = getGrades(game);

            const winner = prediction.winner || {};
            const spread = prediction.spread || {};
            const puck = prediction.puck_line || {};
            const total = prediction.total || {};

            const moneylineText = winner.pick || "—";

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
</script>

</body>
</html>
"""

    return html.replace("__PAYLOAD__", payload)
