
from html import escape


NAV_ITEMS = [
    ("Picks", "/picks"),
    ("NFL Trends", "/nfl/trends"),
    ("NHL Trends", "/nhl/trends"),
    ("Performance", "/performance"),
    ("NHL Research", "/nhl/teams"),
]


NAVBAR_CSS = """
/* SHARED SITE NAVIGATION — COMPACT PICKS STYLE */

.topbar {
    width: 100%;
    background: #ffffff;
    border-bottom: 1px solid #dce0e5;
}

.topbar-inner {
    width: calc(100% - 64px);
    max-width: 1440px;
    margin: 0 auto;
    padding: 19px 0;

    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 24px;
}

.brand {
    color: #202633;
    font-size: 17px;
    font-weight: 800;
    letter-spacing: -0.6px;
    text-decoration: none;
    white-space: nowrap;
}

.brand strong {
    color: #202633;
}

.brand span {
    color: #7d8595;
}

.nav-links {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 25px;
}

.nav-links a {
    color: #304b76;
    font-size: 15px;
    font-weight: 750;
    text-decoration: none;
    white-space: nowrap;
}

.nav-links a:hover {
    color: #202633;
}

.nav-links a.active {
    color: #202633;
    text-decoration: underline;
    text-decoration-color: #304b76;
    text-decoration-thickness: 2px;
    text-underline-offset: 7px;
}

@media (max-width: 950px) {
    .topbar-inner {
        flex-wrap: wrap;
        gap: 14px;
    }

    .nav-links {
        gap: 18px;
    }
}

@media (max-width: 650px) {
    .topbar-inner {
        width: calc(100% - 28px);
        padding: 16px 0;
    }

    .brand {
        font-size: 16px;
    }

    .nav-links {
        gap: 14px;
    }

    .nav-links a {
        font-size: 13px;
    }
}
"""


def get_navbar_css():
    """Return the shared navbar styling."""
    return NAVBAR_CSS


def build_navbar(active_page=""):
    """Generate the shared navigation HTML."""

    # Team Research and League Rankings are both NHL Research.
    if active_page in ("/nhl/teams", "/nhl/rankings"):
        active_page = "/nhl/teams"

    links = []

    for label, url in NAV_ITEMS:
        active_class = (
            ' class="active"'
            if active_page == url
            else ""
        )

        aria_current = (
            ' aria-current="page"'
            if active_page == url
            else ""
        )

        links.append(
            f'<a href="{escape(url, quote=True)}"'
            f'{active_class}{aria_current}>'
            f'{escape(label)}</a>'
        )

    links_html = "\n".join(links)

    return f"""
    <header class="topbar">
        <div class="topbar-inner">

            <a class="brand" href="/picks">
                <strong>SPORTS</strong>
                <span>/ PREDICTION ENGINE</span>
            </a>

            <nav class="nav-links" aria-label="Main navigation">
                {links_html}
            </nav>

        </div>
    </header>
    """


if __name__ == "__main__":
    print(build_navbar("/nhl/rankings"))
