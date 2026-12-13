from datetime import datetime
from zoneinfo import ZoneInfo


def build_nfl_report(result):
    winner = result["winner"]
    spread = result["spread"]
    total = result["total"]

    game_date = datetime.fromisoformat(result["game_date"])
    game_date = game_date.astimezone(
        ZoneInfo("America/Chicago")
    )
    game_date_display = game_date.strftime(
        "%A, %B %d, %Y • %I:%M %p CT"
    ).replace(" 0", " ")

    winner_market_odds = (
        f'{winner["market_odds"]:+d}'
        if winner["market_odds"] is not None
        else "Unavailable"
    )

    winner_breakeven = (
        f'{winner["market_breakeven_probability"]:.1%}'
        if winner["market_breakeven_probability"] is not None
        else "Unavailable"
    )

    value_pick = (
        winner["value_pick"]
        if winner["value_pick"] is not None
        else "No positive value"
    )

    value_market_odds = (
        f'{winner["value_market_odds"]:+d}'
        if winner["value_market_odds"] is not None
        else "Unavailable"
    )

    value_model_probability = (
        f'{winner["value_model_probability"]:.1%}'
        if winner["value_model_probability"] is not None
        else "Unavailable"
    )

    value_breakeven = (
        f'{winner["value_breakeven_probability"]:.1%}'
        if winner["value_breakeven_probability"] is not None
        else "Unavailable"
    )

    value_edge = (
        f'+{winner["value_edge"]:.1%}'
        if winner["value_edge"] is not None
        else "Unavailable"
    )

    expected_value = (
        f'+{winner["expected_value"]:.1%}'
        if winner["expected_value"] is not None
        else "Unavailable"
    )

    spread_market = (
        f'{spread["market_team"]} '
        f'{spread["market_line"]:+.1f}'
        if spread["market_line"] is not None
        else "Unavailable"
    )

    spread_edge = (
        f'{spread["edge_team"]} '
        f'{spread["edge"]:.1f} points'
        if spread["edge"] is not None
        else "Unavailable"
    )

    total_market = (
        f'{total["market_total"]:.1f}'
        if total["market_total"] is not None
        else "Unavailable"
    )

    total_lean = (
        total["lean"].title()
        if total["lean"] is not None
        else "Unavailable"
    )

    total_edge = (
        f'{total["edge"]:.1f} points'
        if total["edge"] is not None
        else "Unavailable"
    )

    away_logo = (
        "https://a.espncdn.com/i/teamlogos/nfl/500/"
        f'{result["away_abbreviation"].lower()}.png'
    )

    home_logo = (
        "https://a.espncdn.com/i/teamlogos/nfl/500/"
        f'{result["home_abbreviation"].lower()}.png'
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
            {result["away_team"]} @ {result["home_team"]}
        </title>

        <style>

:root {{
 --bg:#f4f5f7;--card:#fff;--text:#19212e;--muted:#788294;
 --border:#e1e5ec;--accent:#304b78;--green:#178352;
 --shadow:0 5px 20px rgba(15,23,42,.035);
}}
* {{box-sizing:border-box}}
body {{margin:0;background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif}}
header {{background:#fff;border-bottom:1px solid var(--border)}}
.header-inner {{max-width:1280px;min-height:58px;padding:12px 24px;margin:auto;display:flex;align-items:center;justify-content:space-between;gap:15px}}
.brand {{color:var(--text);text-decoration:none;font-weight:850;letter-spacing:-.4px;font-size:15px}}
.brand span {{color:var(--muted);font-weight:500}}
.nav {{display:flex;gap:20px;align-items:center}}
.nav a {{color:var(--accent);text-decoration:none;font-size:13px;font-weight:800}}
.nav a:hover {{text-decoration:underline}}
main.container {{max-width:1050px;margin:auto;padding:24px 24px 55px}}
.eyebrow {{font-size:11px;font-weight:850;color:var(--accent);letter-spacing:1.4px;text-transform:uppercase;margin-bottom:7px}}
h1 {{font-size:clamp(24px,3vw,31px);letter-spacing:-.8px;margin:0 0 6px}}
.intro {{color:var(--muted);font-size:13px;margin:0 0 17px;line-height:1.5}}
.back-button {{display:inline-flex;align-items:center;margin-bottom:15px;color:var(--accent);font-size:12px;font-weight:800;text-decoration:none}}
.back-button:hover {{text-decoration:underline}}
.matchup-card {{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:20px;background:#fff;border:1px solid var(--border);border-radius:12px;padding:18px 23px;margin-bottom:11px;box-shadow:var(--shadow)}}
.team {{display:flex;align-items:center;gap:13px;min-width:0}}
.team.home {{flex-direction:row-reverse;text-align:right}}
.team-logo {{width:63px;height:63px;object-fit:contain;flex-shrink:0}}
.team-name {{font-size:18px;font-weight:850;line-height:1.2}}
.team-label {{color:var(--muted);font-size:10px;font-weight:750;text-transform:uppercase;letter-spacing:.6px;margin-top:5px}}
.at {{color:var(--muted);font-size:11px;font-weight:850;letter-spacing:1px}}
.game-info {{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:5px 14px;margin-bottom:19px}}
.game-date {{color:var(--text);font-size:12px;font-weight:650}}
.game-id {{color:var(--muted);font-size:11px}}
.card {{background:#fff;border:1px solid var(--border);border-radius:12px;margin-bottom:14px;overflow:hidden;box-shadow:var(--shadow)}}
.card-header,.section-header {{display:flex;justify-content:space-between;align-items:center;gap:12px;min-height:45px;padding:12px 17px;background:#fff;border-bottom:1px solid var(--border)}}
h2 {{font-size:12px;color:var(--accent);margin:0;letter-spacing:.6px;font-weight:850}}
.card-body {{padding:17px}}
.pick {{font-size:17px;font-weight:850;margin-bottom:3px}}
.winner-pick {{font-size:20px;font-weight:850}}
.winner-probability {{font-size:32px;font-weight:850;line-height:1;margin:9px 0 4px}}
.probability-label {{color:var(--muted);font-size:12px;margin-bottom:4px}}
.row {{display:flex;justify-content:space-between;align-items:center;gap:20px;padding:11px 17px;border-top:1px solid #eef0f4;font-size:13px}}
.label {{color:var(--muted)}}
.value {{text-align:right;font-weight:800;color:var(--text)}}
.toggle {{display:flex;border:1px solid var(--border);border-radius:7px;overflow:hidden}}
.toggle button {{border:0;background:#fff;color:var(--accent);padding:6px 12px;cursor:pointer;font-family:inherit;font-size:12px;font-weight:800}}
.toggle button.active {{background:var(--accent);color:#fff}}
.prediction-grid {{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px;margin-bottom:0}}
.prediction-grid .card {{margin-bottom:14px}}
.explanation {{background:#f7f9fc;color:#5e6d82;border-top:1px solid var(--border);padding:12px 17px;font-size:12px;line-height:1.5}}
.percent {{display:none}}
.collapse-arrow {{display:none;color:var(--muted);font-size:16px;line-height:1;transition:transform .2s ease}}
a:focus-visible,button:focus-visible {{outline:2px solid var(--accent);outline-offset:3px}}
@media(max-width:650px) {{
 .header-inner {{padding:15px 12px;flex-wrap:wrap}}
 .nav {{gap:15px}}
 main.container {{padding:20px 12px 45px}}
 .matchup-card {{gap:9px;padding:15px 10px}}
 .team,.team.home {{flex-direction:column;text-align:center;gap:7px}}
 .team-logo {{width:51px;height:51px}}
 .team-name {{font-size:14px}}
 .team-label {{font-size:10px}}
 .game-info {{justify-content:center;text-align:center;margin-bottom:14px}}
 .prediction-grid {{display:block}}
 .prediction-grid .card,.card {{margin-bottom:12px}}
 .row {{gap:12px;padding:11px 13px}}
 .card-header,.section-header {{padding:12px 13px}}
 .card-body {{padding:14px 13px}}
 .mobile-collapsible .section-header,.mobile-collapsible .card-header {{cursor:pointer;user-select:none}}
 .collapse-arrow {{display:block}}
 .mobile-collapsible.collapsed .collapsible-content {{display:none}}
 .mobile-collapsible.collapsed .section-header,.mobile-collapsible.collapsed .card-header {{border-bottom:0}}
 .mobile-collapsible:not(.collapsed) .collapse-arrow {{transform:rotate(180deg)}}
 .mobile-collapsible .toggle {{margin-left:auto;margin-right:10px}}
}}
        </style>
    </head>

    <body>
        <header>
            <div class="header-inner">
                <a class="brand" href="/picks">SPORTS <span>/ PREDICTION ENGINE</span></a>
                <nav class="nav" aria-label="Main navigation">
                    <a href="/picks">Picks</a>
                    <a href="/nfl/trends">NFL Trends</a>
                    <a href="/performance">Performance</a>
</nav>
            </div>
        </header>
        <main class="container">
            <div class="eyebrow">Prediction Engine / NFL</div>
            <h1>Game Prediction</h1>
            <p class="intro">Model projections and sportsbook comparisons.</p>
            <a
                class="back-button"
                href="/picks?date={game_date.date().isoformat()}"
            >
                ← Back to Picks
            </a>

            <div class="matchup-card">
                <div class="team">
                    <img
                        class="team-logo"
                        src="{away_logo}"
                        alt="{result["away_team"]}"
                    >

                    <div>
                        <div class="team-name">
                            {result["away_team"]}
                        </div>

                        <div class="team-label">
                            Away
                        </div>
                    </div>
                </div>

                <div class="at">
                    AT
                </div>

                <div class="team home">
                    <img
                        class="team-logo"
                        src="{home_logo}"
                        alt="{result["home_team"]}"
                    >

                    <div>
                        <div class="team-name">
                            {result["home_team"]}
                        </div>

                        <div class="team-label">
                            Home
                        </div>
                    </div>
                </div>
            </div>

            <div class="game-info">
                <div class="game-date">
                    {game_date_display}
                </div>

                <div class="game-id">
                    ESPN Game ID: {result["game_id"]}
                </div>
            </div>

            <div class="card mobile-collapsible">
                <div
                    class="card-header"
                    onclick="toggleMobileCard(this)"
                >
                    <h2>WINNER PREDICTION</h2>

                    <div class="toggle">
                        <button
                            id="odds-button"
                            class="active"
                            onclick="event.stopPropagation(); showOdds()"
                        >
                            Odds
                        </button>

                        <button
                            id="percent-button"
                            onclick="event.stopPropagation(); showPercent()"
                        >
                            %
                        </button>
                    </div>

                    <span class="collapse-arrow">
                        ▾
                    </span>
                </div>

                <div class="collapsible-content">
                    <div class="card-body">
                        <div class="winner-pick">
                            {winner["pick"]}
                        </div>

                        <div class="winner-probability percent">
                            {winner["probability"]:.1%}
                        </div>

                        <div class="probability-label percent">
                            Win Probability
                        </div>
                    </div>

                    <div class="row">
                        <span class="label">
                            Model Fair Odds
                        </span>

                        <span class="value odds">
                            {winner["fair_odds"]:+d}
                        </span>

                        <span class="value percent">
                            {winner["probability"]:.1%}
                        </span>
                    </div>

                    <div class="row">
                        <span class="label">
                            Market Moneyline
                        </span>

                        <span class="value odds">
                            {winner_market_odds}
                        </span>

                        <span class="value percent">
                            {winner_breakeven}
                        </span>
                    </div>
                </div>
            </div>

            <div class="prediction-grid">
                <div class="card mobile-collapsible">
                    <div
                        class="section-header"
                        onclick="toggleMobileCard(this)"
                    >
                        <h2>SPREAD PREDICTION</h2>

                        <span class="collapse-arrow">
                            ▾
                        </span>
                    </div>

                    <div class="collapsible-content">
                        <div class="row">
                            <span class="label">
                                Model Prediction
                            </span>

                            <span class="value">
                                {spread["model_team"]}
                                {spread["model_line"]:+.1f}
                            </span>
                        </div>

                        <div class="row">
                            <span class="label">
                                Market Spread
                            </span>

                            <span class="value">
                                {spread_market}
                            </span>
                        </div>

                        <div class="row">
                            <span class="label">
                                Model Edge
                            </span>

                            <span class="value">
                                {spread_edge}
                            </span>
                        </div>

                        <div class="explanation">
                            Model sees {spread_edge}
                            versus the current market.
                        </div>
                    </div>
                </div>

                <div class="card mobile-collapsible">
                    <div
                        class="section-header"
                        onclick="toggleMobileCard(this)"
                    >
                        <h2>TOTAL PREDICTION</h2>

                        <span class="collapse-arrow">
                            ▾
                        </span>
                    </div>

                    <div class="collapsible-content">
                        <div class="row">
                            <span class="label">
                                Model Prediction
                            </span>

                            <span class="value">
                                {total_lean.upper()}
                                {total["model_total"]:.1f}
                            </span>
                        </div>

                        <div class="row">
                            <span class="label">
                                Market Total
                            </span>

                            <span class="value">
                                {total_market}
                            </span>
                        </div>

                        <div class="row">
                            <span class="label">
                                Model Edge
                            </span>

                            <span class="value">
                                {total_edge}
                            </span>
                        </div>

                        <div class="explanation">
                            Model projects {total_edge}
                            from the current market total.
                        </div>
                    </div>
                </div>
            </div>

            <div class="card mobile-collapsible">
                <div
                    class="section-header"
                    onclick="toggleMobileCard(this)"
                >
                    <h2>MONEYLINE VALUE</h2>

                    <span class="collapse-arrow">
                        ▾
                    </span>
                </div>

                <div class="collapsible-content">
                    <div class="card-body">
                        <div class="pick">
                            {value_pick} {value_market_odds}
                        </div>
                    </div>

                    <div class="row">
                        <span class="label">
                            Model Probability
                        </span>

                        <span class="value">
                            {value_model_probability}
                        </span>
                    </div>

                    <div class="row">
                        <span class="label">
                            Model Fair Odds
                        </span>

                        <span class="value">
                            {winner["fair_odds"]:+d}
                        </span>
                    </div>

                    <div class="row">
                        <span class="label">
                            Market Moneyline
                        </span>

                        <span class="value">
                            {value_market_odds}
                        </span>
                    </div>

                    <div class="row">
                        <span class="label">
                            Breakeven Probability
                        </span>

                        <span class="value">
                            {value_breakeven}
                        </span>
                    </div>

                    <div class="row">
                        <span class="label">
                            Model Edge
                        </span>

                        <span class="value">
                            {value_edge}
                        </span>
                    </div>

                    <div class="row">
                        <span class="label">
                            Expected Value
                        </span>

                        <span class="value">
                            {expected_value}
                        </span>
                    </div>
                </div>
            </div>
        </main>

        <script>
            function showOdds() {{
                document
                    .querySelectorAll(".odds")
                    .forEach(element => {{
                        element.style.display = "inline";
                    }});

                document
                    .querySelectorAll(".percent")
                    .forEach(element => {{
                        element.style.display = "none";
                    }});

                document
                    .getElementById("odds-button")
                    .classList.add("active");

                document
                    .getElementById("percent-button")
                    .classList.remove("active");
            }}

            function showPercent() {{
                document
                    .querySelectorAll(".odds")
                    .forEach(element => {{
                        element.style.display = "none";
                    }});

                document
                    .querySelectorAll(".percent")
                    .forEach(element => {{
                        element.style.display = "inline";
                    }});

                document
                    .getElementById("percent-button")
                    .classList.add("active");

                document
                    .getElementById("odds-button")
                    .classList.remove("active");
            }}

            function toggleMobileCard(header) {{
                if (
                    window.matchMedia(
                        "(max-width: 650px)"
                    ).matches
                ) {{
                    header
                        .closest(".mobile-collapsible")
                        .classList.toggle("collapsed");
                }}
            }}

            function setMobileCollapseState() {{
                const isMobile = window.matchMedia(
                    "(max-width: 650px)"
                ).matches;

                document
                    .querySelectorAll(
                        ".mobile-collapsible"
                    )
                    .forEach(card => {{
                        if (isMobile) {{
                            card.classList.add(
                                "collapsed"
                            );
                        }} else {{
                            card.classList.remove(
                                "collapsed"
                            );
                        }}
                    }});
            }}

            setMobileCollapseState();

            window.addEventListener(
                "resize",
                setMobileCollapseState
            );
        </script>
    </body>
    </html>
    """