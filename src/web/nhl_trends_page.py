
"""NHL Research Lab page with historical scores, puck lines and totals."""

import json

from src.services.nhl_team_trends import load_games
from src.web.components.navbar import build_navbar, get_navbar_css


def build_nhl_trends_page():
    games = load_games()
    payload = json.dumps(games, ensure_ascii=False).replace("<", "\\u003c")
    return (
        PAGE.replace("__GAMES__", payload)
        .replace("__NAVBAR_CSS__", get_navbar_css())
        .replace("__NAVBAR_HTML__", build_navbar("/nhl/trends"))
    )


PAGE = r'''<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <title>NHL Research Lab | Prediction Engine</title>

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
        }

        * {
            box-sizing: border-box;
        }

        body {
            margin: 0;
            background: var(--bg);
            color: var(--text);
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif;
        }

        main {
            max-width: 1280px;
            padding: 28px 24px 60px;
            margin: auto;
        }

        .eyebrow {
            font-size: 11px;
            font-weight: 850;
            letter-spacing: 1.4px;
            color: var(--accent);
            text-transform: uppercase;
        }

        h1 {
            font-size: 32px;
            letter-spacing: -1px;
            margin: 8px 0;
        }

        .intro {
            font-size: 13px;
            color: var(--muted);
            line-height: 1.6;
            margin: 0 0 20px;
        }

        .card {
            border: 1px solid var(--border);
            border-radius: 12px;
            background: var(--card);
            overflow: hidden;
        }

        .controls {
            padding: 17px;
        }

        .fields {
            display: grid;
            grid-template-columns: 120px repeat(2, minmax(160px, 1fr)) auto;
            gap: 11px;
            align-items: end;
        }

        .filters {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 11px;
            margin-top: 15px;
            padding-top: 14px;
            border-top: 1px solid var(--border);
        }

        label {
            display: block;
            font-size: 10px;
            text-transform: uppercase;
            letter-spacing: 0.6px;
            color: var(--muted);
            font-weight: 800;
            margin-bottom: 7px;
        }

        select,
        button {
            font: inherit;
        }

        select {
            width: 100%;
            height: 39px;
            border: 1px solid var(--border);
            background: white;
            border-radius: 7px;
            padding: 0 9px;
            font-size: 12px;
            color: var(--text);
            font-weight: 650;
        }

        button {
            cursor: pointer;
        }

        .btn {
            height: 39px;
            border: 1px solid var(--border);
            border-radius: 7px;
            background: #fff;
            color: var(--accent);
            font-weight: 800;
            font-size: 12px;
            padding: 0 15px;
        }

        .btn.active {
            color: #fff;
            background: var(--accent);
        }

        .minor {
            font-size: 11px;
            color: var(--muted);
            margin-top: 12px;
        }

        .heading {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 10px;
            margin: 25px 0 12px;
        }

        .heading h2 {
            font-size: 18px;
            margin: 0;
            letter-spacing: -0.3px;
        }

        .heading small {
            font-size: 11px;
            color: var(--muted);
        }

        .twocol {
            display: grid;
            grid-template-columns: 1fr;
            gap: 14px;
        }

        .twocol.compare {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }

        .panel {
            padding: 17px;
            min-width: 0;
        }

        .panel h3 {
            font-size: 15px;
            margin: 0 0 12px;
        }

        .team-name {
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .team-name img {
            width: 35px;
            height: 35px;
            object-fit: contain;
        }

        .stats {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 1px;
            background: var(--border);
            border-top: 1px solid var(--border);
            margin: 15px -17px -17px;
        }

        .stat {
            background: #fff;
            padding: 17px 12px;
            min-width: 0;
        }

        .stat label {
            margin: 0 0 8px;
        }

        .stat strong {
            font-size: 21px;
            letter-spacing: -0.5px;
        }

        .stat small {
            display: block;
            font-size: 10px;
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
            padding: 20px;
            color: var(--muted);
            font-size: 12px;
            line-height: 1.6;
        }

        .line {
            display: flex;
            justify-content: space-between;
            gap: 12px;
            border-bottom: 1px solid #eef0f4;
            padding: 11px 0;
            font-size: 12px;
        }

        .line:last-child {
            border-bottom: 0;
        }

        .line span {
            color: var(--muted);
        }

        .line strong {
            text-align: right;
        }

        .history-row {
            display: grid;
            grid-template-columns: minmax(120px, 1fr) 65px;
            gap: 10px;
            align-items: center;
            border-top: 1px solid #eef0f4;
            padding: 11px 0;
            font-size: 12px;
        }

        .history-row small {
            display: block;
            color: var(--muted);
            font-size: 11px;
            margin-top: 5px;
        }

        .performance {
            font-weight: 850;
            text-align: right;
        }

        .history-note {
            font-size: 11px;
            color: var(--muted);
            margin: 12px 0 0;
            line-height: 1.5;
        }

        .rowhead {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            padding: 14px 16px;
            border-bottom: 1px solid var(--border);
            font-size: 13px;
            font-weight: 850;
        }

        .games {
            max-height: 570px;
            overflow-y: auto;
        }

        #history-a,
        #history-b {
            max-height: 400px;
            overflow-y: auto;
        }

        .game {
            display: flex;
            align-items: center;
            justify-content: space-between;
            width: 100%;
            border: 0;
            border-bottom: 1px solid var(--border);
            padding: 11px 12px;
            background: #fff;
            text-align: left;
            gap: 8px;
            font-size: 12px;
            color: var(--text);
        }

        .game:hover {
            background: #f6f8fb;
        }

        .game.active {
            background: #edf2f9;
            box-shadow: inset 3px 0 var(--accent);
        }

        .game img {
            width: 26px;
            height: 26px;
            object-fit: contain;
        }

        .game span {
            color: var(--muted);
            font-size: 11px;
        }

        /* Game Explorer win/loss badges */

        .game-result {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 5px;
            flex-shrink: 0;
        }

        .game-score {
            font-size: 13px;
            font-weight: 850;
            white-space: nowrap;
        }

        .result-badge {
            display: inline-block;
            padding: 4px 9px;
            border-radius: 5px;
            font-size: 10px;
            font-weight: 850;
            letter-spacing: 0.4px;
        }

        .result-badge.win {
            color: #0f7745;
            background: #dff5e8;
        }

        .result-badge.loss {
            color: #b12f2f;
            background: #fde7e7;
        }

        .detail {
            padding: 18px;
        }

        .details-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 8px;
            margin: 13px 0;
        }

        .metric {
            padding: 13px 8px;
            text-align: center;
            background: #f4f5f7;
            border-radius: 8px;
        }

        .metric small {
            display: block;
            color: var(--muted);
            font-size: 10px;
            margin-bottom: 8px;
        }

        .metric strong {
            font-size: 18px;
        }

        .explorer {
            display: grid;
            grid-template-columns: 340px minmax(0, 1fr);
            gap: 14px;
        }

        .explorer.compare {
            grid-template-columns: 1fr;
        }

        .game-columns {
            display: grid;
            grid-template-columns: 1fr;
            gap: 14px;
        }

        .game-columns.compare {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }

        #explorer-b {
            display: none;
        }

        .badge {
            display: inline-block;
            padding: 4px 7px;
            border-radius: 5px;
            background: #edf2f9;
            font-weight: 800;
            color: var(--accent);
            font-size: 10px;
        }

        .warn {
            padding: 15px;
            border-radius: 9px;
            border: 1px solid #eadfc3;
            background: #fff9ea;
            color: #785f29;
            font-size: 12px;
            margin-top: 15px;
        }

        .chart {
            height: 10px;
            border-radius: 4px;
            background: linear-gradient(
                90deg,
                #f8e7e7 50%,
                #e5f4eb 50%
            );
            position: relative;
            margin: 6px 0;
        }

        .bar {
            height: 7px;
            position: absolute;
            top: 1.5px;
            border-radius: 2px;
        }

        .bar.win {
            background: var(--green);
        }

        .bar.loss {
            background: var(--red);
        }

        @media (max-width: 900px) {
            .fields {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }

            .filters {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }

            .explorer {
                grid-template-columns: 1fr;
            }

            .games {
                max-height: 280px;
            }
        }

        @media (max-width: 700px) {
            main {
                padding: 22px 12px 40px;
            }

            .header-inner {
                padding: 14px;
            }

            .twocol.compare,
            .game-columns.compare {
                grid-template-columns: 1fr;
            }

            .filters {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }

            .stats {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }

            .stat {
                padding: 13px;
            }

            .stat strong {
                font-size: 19px;
            }

            .details-grid {
                grid-template-columns: 1fr 1fr;
            }
        }

        /* SHARED PAGE SCALE — NHL TEAM INTELLIGENCE REFERENCE */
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
        .fields { gap: 12px; }
        .filters { gap: 10px; margin-top: 13px; padding-top: 12px; }
        label { font-size: 11px; margin-bottom: 6px; letter-spacing: .7px; }
        select { height: 41px; padding: 0 11px; font-size: 13px; }
        .btn { height: 41px; }
        .minor { margin-top: 10px; }
        .heading { margin: 22px 0 12px; }
        .heading h2 { font-size: 19px; }
        .twocol, .explorer, .game-columns { gap: 12px; }
        .panel { padding: 17px; }
        .panel h3 { margin-bottom: 10px; }
        .stat { padding: 14px 12px; }
        .stat strong { font-size: 20px; }
        .stat small { margin-top: 4px; }
        .line, .history-row { padding: 9px 0; }
        .detail { padding: 17px; }
        .metric { padding: 11px 8px; }
        .metric strong { font-size: 17px; }
        .rowhead { padding: 12px 15px; }
        .game { padding: 9px 11px; }

        @media (max-width: 700px) {
            main { width: calc(100% - 28px); padding: 20px 0 45px; }
            h1 { font-size: 27px; }
            .controls { padding: 16px; }
        }
    </style>
</head>

<body>

    __NAVBAR_HTML__

    <main>
        <div class="eyebrow">NHL / Research Lab</div>

        <h1>Team Trends</h1>

        <p class="intro">
            Historical results, team scoring, puck-line performance,
            totals, and head-to-head research.
        </p>

        <div class="card controls">
            <div class="fields">
                <div>
                    <label for="season">Season</label>
                    <select id="season"></select>
                </div>

                <div>
                    <label for="team-a">Team</label>
                    <select id="team-a"></select>
                </div>

                <div id="compare-field" style="display:none">
                    <label for="team-b">Compare Against</label>
                    <select id="team-b"></select>
                </div>

                <button class="btn" id="compare-toggle">
                    Compare Teams
                </button>
            </div>

            <div class="filters">
                <div>
                    <label for="recent">Game Range</label>
                    <select id="recent">
                        <option value="all">Full Season</option>
                        <option value="3">Last 3</option>
                        <option value="5">Last 5</option>
                        <option value="10">Last 10</option>
                        <option value="20">Last 20</option>
                    </select>
                </div>

                <div>
                    <label for="location">Location</label>
                    <select id="location">
                        <option value="all">Home & Away</option>
                        <option value="home">Home Only</option>
                        <option value="away">Away Only</option>
                    </select>
                </div>

                <div>
                    <label for="role">Puck-line Status</label>
                    <select id="role">
                        <option value="all">All Games</option>
                        <option value="favorite">Puck-line Favorite</option>
                        <option value="underdog">Puck-line Underdog</option>
                    </select>
                </div>

                <div>
                    <label for="opp">Opponent Strength</label>
                    <select id="opp">
                        <option value="all">All Opponents</option>
                        <option value="winning">Winning Records</option>
                        <option value="losing">Losing Records</option>
                        <option value="even">.500 Records</option>
                    </select>
                </div>
            </div>

            <div class="minor">
                <span id="filter-summary"></span>
                ·
                <button
                    id="reset"
                    style="border:0;background:none;color:var(--accent);font-weight:800"
                >
                    Reset Filters
                </button>
            </div>
        </div>

        <div id="notice"></div>

        <div class="heading">
            <h2>Team Overview</h2>
            <small>Based on selected filters</small>
        </div>

        <div id="overview" class="twocol">
            <div id="overview-a" class="card panel"></div>
            <div
                id="overview-b"
                class="card panel"
                style="display:none"
            ></div>
        </div>

        <div class="heading">
            <h2>Puck Line &amp; Totals Breakdown</h2>
            <small>Sportsbook comparisons where available</small>
        </div>

        <div id="breakdown" class="twocol">
            <div id="breakdown-a" class="card panel"></div>
            <div
                id="breakdown-b"
                class="card panel"
                style="display:none"
            ></div>
        </div>

        <div class="heading">
            <h2>Performance History</h2>
            <small>Most recent first · team score first</small>
        </div>

        <div id="history" class="twocol">
            <div id="history-a" class="card panel"></div>
            <div
                id="history-b"
                class="card panel"
                style="display:none"
            ></div>
        </div>

        <div class="heading">
            <h2>Game Explorer</h2>
            <small>Select a matchup to inspect</small>
        </div>

        <div id="explorer" class="explorer">
            <div id="game-columns" class="game-columns">
                <div class="card">
                    <div
                        class="rowhead"
                        id="games-a-title"
                    >
                        Historical Matchups
                    </div>
                    <div id="games-a" class="games"></div>
                </div>

                <div id="explorer-b" class="card">
                    <div
                        class="rowhead"
                        id="games-b-title"
                    ></div>
                    <div id="games-b" class="games"></div>
                </div>
            </div>

            <div class="card detail" id="detail">
                Select a game.
            </div>
        </div>

        <p class="history-note">
            Scores include overtime and shootout results.
            Records are final game winners; over/under and puck-line
            results require historical sportsbook lines.
            Past results don't predict future outcomes.
        </p>
    </main>

    <script>
        const ALL = __GAMES__;

        const $ = id => document.getElementById(id);

        let comparing = false;
        let selected = null;


        function current() {
            return ALL.filter(
                game => String(game.season) === $('season').value
            );
        }


        function teams() {
            const teamMap = new Map();

            for (const game of current()) {
                teamMap.set(game.home, game.hc);
                teamMap.set(game.away, game.ac);
            }

            return [...teamMap].sort(
                (a, b) => a[0].localeCompare(b[0])
            );
        }


        function code(name) {
            return teams().find(
                team => team[0] === name
            )?.[1] || name;
        }


        function logo(name) {
            const short = code(name).toLowerCase();

            return `https://a.espncdn.com/i/teamlogos/nhl/500/${short}.png`;
        }


        function signed(number) {
            if (number == null) {
                return 'N/A';
            }

            return (number > 0 ? '+' : '') + Number(number).toFixed(1);
        }


        function average(values) {
            if (!values.length) {
                return null;
            }

            return values.reduce(
                (sum, value) => sum + value,
                0
            ) / values.length;
        }


        function format(number) {
            return number == null
                ? 'N/A'
                : Number(number).toFixed(1);
        }


        function info(game, name) {
            const home = game.home === name;

            const pointsFor = home ? game.hs : game.as;
            const pointsAgainst = home ? game.as : game.hs;

            const line = game.homeLine == null
                ? null
                : home
                    ? game.homeLine
                    : -game.homeLine;

            const margin = pointsFor - pointsAgainst;

            const performance = line === null
                ? null
                : margin + line;

            const total = game.hs + game.as;

            return {
                g: game,
                name,
                pf: pointsFor,
                pa: pointsAgainst,
                margin,
                opponent: home ? game.away : game.home,
                location: home ? 'home' : 'away',
                line,
                performance,
                tot: total,
                over: game.totalLine === null
                    ? null
                    : total - game.totalLine,
                ml: home ? game.homeML : game.awayML,
                win: margin > 0,
                ot: game.ot,
                so: game.so
            };
        }


        function raw(name) {
            return current()
                .filter(
                    game => game.home === name || game.away === name
                )
                .map(game => info(game, name))
                .sort(
                    (a, b) =>
                        b.g.date.localeCompare(a.g.date) ||
                        b.g.id.localeCompare(a.g.id)
                );
        }


        function strength(name) {
            const games = raw(name);

            const wins = games.filter(game => game.win).length;
            const losses = games.length - wins;

            if (wins > losses) {
                return 'winning';
            }

            if (wins < losses) {
                return 'losing';
            }

            return 'even';
        }


        function filtered(name) {
            let games = raw(name);

            if ($('recent').value !== 'all') {
                games = games.slice(
                    0,
                    Number($('recent').value)
                );
            }

            if ($('location').value !== 'all') {
                games = games.filter(
                    game => game.location === $('location').value
                );
            }

            if ($('role').value === 'favorite') {
                games = games.filter(
                    game => game.line !== null && game.line < 0
                );
            }

            if ($('role').value === 'underdog') {
                games = games.filter(
                    game => game.line !== null && game.line > 0
                );
            }

            if ($('opp').value !== 'all') {
                games = games.filter(
                    game => strength(game.opponent) === $('opp').value
                );
            }

            return games;
        }


        function summary(games) {
            const covered = games.filter(
                game => game.performance !== null
            );

            const totals = games.filter(
                game => game.over !== null
            );

            const wins = games.filter(
                game => game.win
            ).length;

            const atsWins = covered.filter(
                game => game.performance > 0
            ).length;

            const atsLosses = covered.filter(
                game => game.performance < 0
            ).length;

            const overs = totals.filter(
                game => game.over > 0
            ).length;

            const unders = totals.filter(
                game => game.over < 0
            ).length;

            return {
                count: games.length,
                w: wins,
                l: games.length - wins,
                ot: games.filter(game => game.ot).length,

                atsW: atsWins,
                atsL: atsLosses,
                push: covered.length - atsWins - atsLosses,
                atsCount: covered.length,

                atsPct: atsWins + atsLosses
                    ? 100 * atsWins / (atsWins + atsLosses)
                    : null,

                over: overs,
                under: unders,
                totPush: totals.length - overs - unders,
                totCount: totals.length,

                goals: average(games.map(game => game.pf)),
                allowed: average(games.map(game => game.pa)),
                total: average(games.map(game => game.tot)),
                margin: average(games.map(game => game.margin))
            };
        }


        function tile(label, value, sub = '') {
            return `
                <div class="stat">
                    <label>${label}</label>
                    <strong>${value}</strong>
                    <small>${sub}</small>
                </div>
            `;
        }


        function overview(name, target) {
            const games = filtered(name);
            const stats = summary(games);

            let html = `
                <div class="team-name">
                    <img src="${logo(name)}" alt="">
                    <h3>${name}</h3>
                </div>

                <div class="minor">
                    ${games.length} filtered games
                </div>
            `;

            if (!games.length) {
                html += `
                    <div class="empty">
                        No games match the filters.
                    </div>
                `;

                $(target).innerHTML = html;
                return;
            }

            html += `
                <div class="stats">
                    ${tile(
                        'Record',
                        `${stats.w}-${stats.l}`,
                        'Includes OT/SO'
                    )}

                    ${tile(
                        'Puck-line ATS',
                        stats.atsCount
                            ? `${stats.atsW}-${stats.atsL}-${stats.push}`
                            : 'N/A',
                        stats.atsCount
                            ? `${format(stats.atsPct)}% cover · ${stats.atsCount} lines`
                            : 'No odds data'
                    )}

                    ${tile(
                        'Over / Under',
                        stats.totCount
                            ? `${stats.over}-${stats.under}-${stats.totPush}`
                            : 'N/A',
                        stats.totCount
                            ? `${stats.totCount} lines`
                            : 'No totals data'
                    )}

                    ${tile(
                        'Goals Scored',
                        format(stats.goals),
                        'Per game'
                    )}

                    ${tile(
                        'Goals Allowed',
                        format(stats.allowed),
                        'Per game'
                    )}

                    ${tile(
                        'Goal Margin',
                        signed(stats.margin),
                        'Per game'
                    )}
                </div>
            `;

            $(target).innerHTML = html;
        }


        function breakdown(name, target) {
            const games = filtered(name);

            const buckets = [
                [
                    'Favorite −1.5',
                    game => game.line === -1.5
                ],
                [
                    'Underdog +1.5',
                    game => game.line === 1.5
                ],
                [
                    'Other puck lines',
                    game =>
                        game.line !== null &&
                        Math.abs(game.line) !== 1.5
                ]
            ];

            let html = `<h3>${name}</h3>`;

            for (const [label, test] of buckets) {
                const matching = games.filter(test);
                const stats = summary(matching);

                const result = matching.length
                    ? `${stats.atsW}-${stats.atsL}-${stats.push} · ${format(stats.atsPct)}%`
                    : 'N/A';

                html += `
                    <div class="line">
                        <span>
                            ${label} · ${matching.length} games
                        </span>
                        <strong>${result}</strong>
                    </div>
                `;
            }

            const totals = summary(games);

            html += `
                <div class="line">
                    <span>Over / Under / Push</span>
                    <strong>
                        ${totals.totCount
                            ? `${totals.over}-${totals.under}-${totals.totPush}`
                            : 'N/A'}
                    </strong>
                </div>

                <div class="line">
                    <span>Average Combined Goals</span>
                    <strong>${format(totals.total)}</strong>
                </div>

                <p class="history-note">
                    ATS and totals omit games without recorded
                    sportsbook lines. No assumed −1.5 or 6.5 defaults.
                </p>
            `;

            $(target).innerHTML = html;
        }


        function history(name, target) {
            const games = filtered(name);

            const other = comparing
                ? filtered(
                    name === $('team-a').value
                        ? $('team-b').value
                        : $('team-a').value
                )
                : [];

            const dates = [
                ...new Set(
                    [...games, ...other].map(game => game.g.date)
                )
            ].sort().reverse();

            const gameMap = new Map(
                games.map(game => [game.g.date, game])
            );

            let html = `
                <h3>${name}</h3>

                <p class="history-note">
                    ${games.length} games · newest first
                </p>
            `;

            if (!dates.length) {
                html += `
                    <div class="empty">
                        No matching games.
                    </div>
                `;
            }

            for (const day of dates) {
                const game = gameMap.get(day);

                if (!game) {
                    html += `
                        <div class="history-row">
                            <div>
                                ${day}
                                <small>—</small>
                            </div>
                        </div>
                    `;
                    continue;
                }

                const performance = game.performance;

                const width = performance == null
                    ? 0
                    : Math.min(Math.abs(performance), 4) / 4 * 50;

                const position = performance >= 0
                    ? 50
                    : 50 - width;

                const outcome = game.win ? 'W' : 'L';

                const overtime = game.so
                    ? ' SO'
                    : game.ot
                        ? ' OT'
                        : '';

                const performanceClass = performance > 0
                    ? 'positive'
                    : performance < 0
                        ? 'negative'
                        : '';

                const coverResult = performance === null
                    ? 'N/A'
                    : performance > 0
                        ? 'Cover'
                        : performance < 0
                            ? 'Miss'
                            : 'Push';

                html += `
                    <div class="history-row">
                        <div>
                            <strong>
                                ${game.location === 'home' ? 'vs' : '@'}
                                ${code(game.opponent)}
                            </strong>

                            <small>
                                ${day} · ${outcome} ·
                                ${game.pf}–${game.pa}${overtime}
                            </small>

                            <small>
                                Puck line ${signed(game.line)} ·
                                Total ${game.g.totalLine == null
                                    ? 'N/A'
                                    : format(game.g.totalLine)}
                            </small>

                            <div class="chart">
                                ${performance === null
                                    ? ''
                                    : `
                                        <div
                                            class="bar ${performance > 0
                                                ? 'win'
                                                : 'loss'}"
                                            style="
                                                left:${position}%;
                                                width:${width}%;
                                            "
                                        ></div>
                                    `}
                            </div>
                        </div>

                        <div class="performance ${performanceClass}">
                            ${signed(performance)}
                            <small>${coverResult}</small>
                        </div>
                    </div>
                `;
            }

            $(target).innerHTML = html;
        }


        function renderGames(name, target, title) {
            const games = filtered(name);

            $(title).textContent =
                `${name} · ${games.length} games`;

            if (!games.length) {
                $(target).innerHTML = `
                    <div class="empty">
                        No matching games.
                    </div>
                `;
                return;
            }

            $(target).innerHTML = games.map(game => {
                const outcome = game.win ? 'WIN' : 'LOSS';
                const outcomeClass = game.win ? 'win' : 'loss';

                return `
                    <button
                        class="game ${selected === game.g.id
                            ? 'active'
                            : ''}"
                        data-id="${game.g.id}"
                    >
                        <img
                            src="${logo(game.g.away)}"
                            alt=""
                        >

                        <div style="flex:1;min-width:0">
                            <strong>
                                ${game.g.ac} @ ${game.g.hc}
                            </strong>
                            <br>
                            <span>${game.g.date}</span>
                        </div>

                        <div class="game-result">
                            <div class="game-score">
                                ${game.g.as}–${game.g.hs}
                            </div>

                            <span class="result-badge ${outcomeClass}">
                                ${outcome}
                            </span>
                        </div>

                        <img
                            src="${logo(game.g.home)}"
                            alt=""
                        >
                    </button>
                `;
            }).join('');
        }


        function detail() {
            const game = current().find(
                game => game.id === selected
            );

            if (!game) {
                $('detail').innerHTML =
                    'Select a game to view its results.';
                return;
            }

            const home = info(game, game.home);
            const total = game.hs + game.as;

            const display = value => value === null
                ? 'Unavailable'
                : signed(value);

            const gameType = game.ot
                ? game.so
                    ? 'Shootout'
                    : 'Overtime'
                : 'Regulation';

            const atsClass = home.performance > 0
                ? 'positive'
                : home.performance < 0
                    ? 'negative'
                    : '';

            let puckResult = '';

            if (home.performance !== null) {
                if (home.performance > 0) {
                    puckResult =
                        `${game.home} covered the puck line.`;
                } else if (home.performance < 0) {
                    puckResult =
                        `${game.away} covered the puck line.`;
                } else {
                    puckResult = 'Puck line pushed.';
                }
            }

            const missingOdds =
                game.homeLine === null ||
                game.totalLine === null;

            $('detail').innerHTML = `
                <div class="eyebrow">
                    ${game.date} · ${gameType}
                </div>

                <h3>${game.away} @ ${game.home}</h3>

                <div style="
                    font-size:28px;
                    font-weight:850;
                    margin:14px 0;
                ">
                    ${game.as} – ${game.hs}
                </div>

                <div class="details-grid">
                    <div class="metric">
                        <small>Home Puck Line</small>
                        <strong>
                            ${display(game.homeLine)}
                        </strong>
                    </div>

                    <div class="metric">
                        <small>Combined Goals</small>
                        <strong>${total}</strong>
                    </div>

                    <div class="metric">
                        <small>Sportsbook Total</small>
                        <strong>
                            ${game.totalLine === null
                                ? 'N/A'
                                : format(game.totalLine)}
                        </strong>
                    </div>

                    <div class="metric">
                        <small>Home ATS Margin</small>
                        <strong class="${atsClass}">
                            ${display(home.performance)}
                        </strong>
                    </div>

                    <div class="metric">
                        <small>Total vs Line</small>
                        <strong>${display(home.over)}</strong>
                    </div>

                    <div class="metric">
                        <small>Home Goal Margin</small>
                        <strong>${signed(home.margin)}</strong>
                    </div>
                </div>

                <p class="history-note">
                    ${missingOdds
                        ? 'Some sportsbook markets were not available for this historical game.'
                        : ''}
                    ${puckResult}
                </p>

                <a
                    href="/nhl/${game.id}/report"
                    style="
                        color:var(--accent);
                        font-size:12px;
                        font-weight:800;
                    "
                >
                    View Prediction Report
                </a>
            `;
        }


        function update() {
            const teamA = $('team-a').value;
            const teamB = $('team-b').value;

            for (const id of [
                'overview',
                'breakdown',
                'history'
            ]) {
                $(id).classList.toggle('compare', comparing);
            }

            $('compare-field').style.display = comparing
                ? 'block'
                : 'none';

            $('compare-toggle').classList.toggle(
                'active',
                comparing
            );

            $('compare-toggle').textContent = comparing
                ? 'Close Comparison'
                : 'Compare Teams';

            for (const id of [
                'overview-b',
                'breakdown-b',
                'history-b',
                'explorer-b'
            ]) {
                $(id).style.display = comparing
                    ? 'block'
                    : 'none';
            }

            $('explorer').classList.toggle(
                'compare',
                comparing
            );

            $('game-columns').classList.toggle(
                'compare',
                comparing
            );

            overview(teamA, 'overview-a');
            breakdown(teamA, 'breakdown-a');
            history(teamA, 'history-a');

            if (comparing) {
                overview(teamB, 'overview-b');
                breakdown(teamB, 'breakdown-b');
                history(teamB, 'history-b');
            }

            const gameIds = new Set(
                [
                    ...filtered(teamA),
                    ...(comparing ? filtered(teamB) : [])
                ].map(game => game.g.id)
            );

            if (!gameIds.has(selected)) {
                selected = null;
            }

            const availableGames = current().filter(
                game => gameIds.has(game.id)
            );

            if (!selected && availableGames.length) {
                selected = availableGames[0].id;
            }

            renderGames(
                teamA,
                'games-a',
                'games-a-title'
            );

            if (comparing) {
                renderGames(
                    teamB,
                    'games-b',
                    'games-b-title'
                );
            }

            detail();

            $('filter-summary').textContent = comparing
                ? `${filtered(teamA).length} ${code(teamA)} games · ${filtered(teamB).length} ${code(teamB)} games`
                : `${filtered(teamA).length} matching games`;

            const games = current();

            const markets = games.filter(
                game =>
                    game.homeLine !== null ||
                    game.totalLine !== null
            ).length;

            $('notice').innerHTML = markets < games.length
                ? `
                    <div class="warn">
                        Sportsbook coverage: ${markets} of
                        ${games.length} games have at least one
                        recorded puck line or total.
                        Games without lines show N/A instead
                        of estimated odds.
                    </div>
                `
                : '';

            document.querySelectorAll('[data-id]').forEach(
                element => {
                    element.onclick = () => {
                        selected = element.dataset.id;
                        update();
                    };
                }
            );
        }


        function populate() {
            const previousA = $('team-a').value;
            const previousB = $('team-b').value;

            const list = teams();

            for (const id of ['team-a', 'team-b']) {
                $(id).innerHTML = list.map(
                    ([name]) => `
                        <option value="${name}">
                            ${name}
                        </option>
                    `
                ).join('');
            }

            $('team-a').value = list.some(
                ([name]) => name === previousA
            )
                ? previousA
                : list[0]?.[0] || '';

            $('team-b').value = list.some(
                ([name]) =>
                    name === previousB &&
                    name !== $('team-a').value
            )
                ? previousB
                : list.find(
                    ([name]) => name !== $('team-a').value
                )?.[0] || '';
        }


        function setup() {
            const years = [
                ...new Set(
                    ALL.map(game => game.season)
                )
            ].sort((a, b) => b - a);

            $('season').innerHTML = years.map(
                year => `
                    <option value="${year}">
                        ${year}–${String(year + 1).slice(2)}
                    </option>
                `
            ).join('');

            if (!years.length) {
                $('notice').innerHTML = `
                    <div class="warn">
                        No NHL results yet.
                        Run the NHL results collector to
                        populate the dashboard.
                    </div>
                `;
                return;
            }

            populate();

            for (const id of [
                'team-a',
                'team-b',
                'recent',
                'location',
                'role',
                'opp'
            ]) {
                $(id).onchange = () => {
                    selected = null;
                    update();
                };
            }

            $('season').onchange = () => {
                selected = null;
                populate();
                update();
            };

            $('compare-toggle').onclick = () => {
                comparing = !comparing;
                selected = null;
                update();
            };

            $('reset').onclick = () => {
                for (const id of [
                    'recent',
                    'location',
                    'role',
                    'opp'
                ]) {
                    $(id).value = 'all';
                }

                selected = null;
                update();
            };

            update();
        }


        setup();
    </script>
</body>
</html>'''
