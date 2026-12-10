#!/usr/bin/env python3
"""Build the BaseKeep static section under bb/."""
from __future__ import annotations

import html
import json
import re
import sys
import unicodedata
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
from datetime import date as _date
UPDATED = _date.today().strftime("%B %-d, %Y")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from bb_snake import room_body, room_dot_html, snake_board_from_universe  # noqa: E402
from bb_data import (  # noqa: E402
    BB_BULLPEN_SOURCES,
    BB_KEEP_SOURCES,
    BB_SOURCES,
    DYNASTY_WAIVERS,
    REDRAFT_WAIVERS,
    bk_value,
    load_universe,
)
from bb_prospects import FARM_SOURCES, load_farm  # noqa: E402
from deepbase import (  # noqa: E402
    DEEP_HEADERS,
    DEEPBASE_FAQ,
    FARM_HEADERS,
    board_body,
    deep_cell,
    farm_cell,
    lineup_body,
    load_boards as load_deepbase_boards,
    write_deepbase_copy,
)
from news_algo import (  # noqa: E402
    CATEGORY_LABEL,
    build_player_index,
    load_news_stories,
    news_when,
    rematch_stories,
)
from x_tape import cards_html as x_cards  # noqa: E402
from seo import (  # noqa: E402
    CHROME_VER,
    also_on_desk,
    article_jsonld,
    board_tools_html,
    breadcrumb_jsonld,
    breadcrumbs,
    canon,
    card_alt,
    clip,
    face_alt,
    faq_html,
    faq_jsonld,
    footer_nav,
    grafs_html,
    grouped_nav,
    head_tags,
    legal_links,
    outbound_pills,
    person_jsonld,
    rank_card,
    rank_list_jsonld,
    rank_search_bar,
    rank_search_key,
    rank_spread_graph,
    related_players_html,
    related_stories_html,
    slim_banner,
    sport_header_nav,
    sports_footer,
    sports_top,
    sr_h1,
    strip_em,
    theme_boot,
    value_bars,
    website_jsonld,
    hub_search_bar,
    hub_search_js,
)


def esc(s):
    return html.escape(str(s), quote=True)


def desk_block(kind, kicker, heading, note, tiles, extra=""):
    cards = "".join(f'<a class="tile" href="{h}"><h3>{esc(t)}</h3><p>{esc(p)}</p></a>' for h, t, p in tiles)
    cols = "grid" if len(tiles) <= 2 else "grid-3"
    return (
        f'<section class="desk-block {kind}">'
        f'<p class="kicker">{esc(kicker)}</p>'
        f"<h2>{esc(heading)}</h2>"
        f'<p class="note">{note}</p>'
        f'<div class="{cols}">{cards}</div>'
        f"{extra}"
        "</section>"
    )


def slugify(name: str) -> str:
    s = unicodedata.normalize("NFKD", name or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9]+", "-", s.lower())
    return s.strip("-")


def write(path, doc):
    dest = ROOT / path.lstrip("/")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(strip_em(doc))


BB_NAV = [
    ("index.html", "Home"),
    ("the-keep.html", "The Keep"),
    ("the-diamond.html", "The Diamond"),
    ("deep-dynasty.html", "Deep Dynasty"),
    ("deep-farm.html", "Deep Farm"),
    ("majors.html", "Majors"),
    ("lineups.html", "Lineups"),
    ("the-farm.html", "The Farm"),
    ("news.html", "News"),
    ("the-x.html", "The X"),
    ("the-lineup.html", "The Lineup"),
    ("pitchers.html", "BK's Pitchers"),
    ("bullpen.html", "Bullpen SV"),
    ("bullpen-holds.html", "SV + Holds"),
    ("trade.html", "Trade"),
    ("players/index.html", "Players"),
    ("more.html", "More"),
]

BB_NAV_GROUPS = [
    ("rankings", "Rankings", [
        ("index.html", "Home"),
        ("the-keep.html", "The Keep"),
        ("the-diamond.html", "The Diamond"),
        ("deep-dynasty.html", "Deep Dynasty"),
        ("deep-farm.html", "Deep Farm"),
        ("majors.html", "Majors"),
        ("lineups.html", "Lineups"),
        ("the-farm.html", "The Farm"),
        ("the-lineup.html", "The Lineup"),
        ("pitchers.html", "Pitchers"),
    ]),
    ("week", "This Week", [
        ("news.html", "News"),
    ]),
    ("tools", "Tools", [
        ("trade.html", "Trade"),
        ("bullpen.html", "Bullpen SV"),
        ("bullpen-holds.html", "SV + Holds"),
    ]),
    ("mine", "My Team", [
        ("players/index.html", "Players"),
    ]),
    ("more", "More", [
        ("more.html", "More"),
        ("the-x.html", "The X"),
        ("../deepbase/index.html", "DeepBase"),
    ]),
]


def wordmark():
    return '<span class="word-base">BASE</span> <span class="word-keep">KEEP</span>'


def masthead(kicker, mark, sub, url="ballkeep.com/bb"):
    return (
        f'<section class="hero masthead" aria-label="{esc(kicker)}">'
        f'<div class="hero-card">'
        f'<div class="mast-row">'
        f'<img class="mast-mark" src="../img/bb-logo.jpg" alt="BaseKeep circular baseball logo" />'
        f'<div class="mast-copy">'
        f"{sr_h1('Fantasy Baseball Dynasty Rankings')}"
        f'<p class="mast-kicker">{esc(kicker)}</p>'
        f'<p class="mast-title">{mark}</p>'
        f'<span class="mast-rule" aria-hidden="true"></span>'
        f'<p class="mast-sub">{esc(sub)}</p>'
        f'<p class="mast-url">{esc(url)}</p>'
        f"</div>"
        f'<div class="mast-art" aria-hidden="true"><img src="../img/mast-ballkeep.jpg" alt="" /></div>'
        f"</div></div></section>"
    )


def bb_nav_target(href: str, path: str, depth: int) -> str:
    if depth < 2:
        return href
    here = path.split("/")[0] + "/" if "/" in path else ""
    if here and href.startswith(here):
        return href[len(here):]
    return "../" + href


def bb_nav_current(href: str, path: str) -> bool:
    if href == path:
        return True
    if href == "news.html" and (path == "news.html" or path.startswith("news/")):
        return True
    if href == "the-diamond.html" and path in ("the-diamond.html", "redraft.html"):
        return True
    if href == "the-farm.html" and path == "the-farm.html":
        return True
    return False


BB_SEO = {
    "index.html": (
        "Fantasy Baseball Dynasty Rankings | BaseKeep",
        "2026 dynasty baseball full ranked tape, redraft, prospects, and BK Value. The Keep, The Diamond, The Farm, and hourly baseball news.",
        "img/bb-logo.jpg",
    ),
    "more.html": (
        "More | BaseKeep",
        "The rest of BaseKeep: position boards, tools, The X, method, and the other sports.",
        "img/bb-logo.jpg",
    ),
    "deep-dynasty.html": (
        "Deep Dynasty Baseball Rankings | BaseKeep",
        "Deep dynasty baseball full tape: major leaguers and prospects from RotoGraphs, The Dynasty Guru, and FantasyPros.",
        "img/bb-logo.jpg",
    ),
    "deep-farm.html": (
        "Deep Farm MLB Prospect Rankings | BaseKeep",
        "Deep MLB prospect rankings beyond the top 100. Pipeline, Baseball America, ESPN, SI, and FanGraphs.",
        "img/bb-logo.jpg",
    ),
    "majors.html": (
        "MLB Majors Dynasty Rankings | BaseKeep",
        "Dynasty baseball rankings for major-league names only. Prospects live on Deep Farm.",
        "img/bb-logo.jpg",
    ),
    "lineups.html": (
        "Fantasy Baseball Lineup Rankings | BaseKeep",
        "Everyday hitter rankings for fantasy lineups. Catcher through outfield, majors only.",
        "img/bb-logo.jpg",
    ),
    "deep-dynasty-research.html": (
        "Deep Dynasty Baseball Board - Source Research | BaseKeep",
        "Research report on publicly accessible deep dynasty baseball ranking boards (hundreds of players including prospects and minor leaguers). Sources audited November 2026.",
        "img/bb-logo.jpg",
    ),
    "the-keep.html": (
        "2026 Dynasty Baseball Rankings (Full Tape) | BaseKeep",
        f"Overall dynasty baseball full ranked tape, rebuilt {UPDATED}. 6 independently sourced boards (RotoGraphs, TDG Points, TDG OBP, FantasyPros, FantraxHQ, Harry Knows Ball) plus derived slices. HKB ELO values overweight young, highly valued names. BK Value starts at 12,000.",
        "img/bb-logo.jpg",
    ),
    "the-lineup.html": (
        "The Lineup - Dynasty Hitter Rankings | BaseKeep",
        f"Dynasty hitters only. The bats you keep, re-ranked from The Keep. Ranked on the same 3-board core. Updated {UPDATED}.",
        "img/bb-logo.jpg",
    ),
    "pitchers.html": (
        "BK's Pitchers - Dynasty SP and Two-Way Rankings | BaseKeep",
        "Top 150 dynasty arms, starters plus the two-way unicorn. Same BK Value curve as The Keep.",
        "img/bb-logo.jpg",
    ),
    "bullpen.html": (
        "Bullpen Saves Rankings - Top 100 Relievers | BaseKeep",
        "Top 100 relief pitchers for saves leagues. FantasyPros closer report plus ESPN reliever depth.",
        "img/bb-logo.jpg",
    ),
    "bullpen-holds.html": (
        "Saves Plus Holds Rankings | BaseKeep",
        "Same bullpen, holds counted. FantasyPros Week 21 SV+H board plus setup men the ESPN chart uses.",
        "img/bb-logo.jpg",
    ),
    "the-diamond.html": (
        "The Diamond - 2026 Redraft Baseball Rankings | BaseKeep",
        "The Diamond is BaseKeep's redraft ranking. This-year baseball, the full ranked tape.",
        "img/bb-logo.jpg",
    ),
    "the-farm.html": (
        "Top 100 MLB Prospects 2026 | Fantasy Baseball | BaseKeep",
        "BaseKeep's top 100 prospects. MLB Pipeline, Baseball America, ESPN, Sports Illustrated, and FanGraphs. Minors or rookies with 142 MLB games or fewer. Arrival date and path to playtime on every name.",
        "img/bb-logo.jpg",
    ),
    "redraft.html": (
        "The Diamond - 2026 Redraft Baseball Rankings | BaseKeep",
        "The Diamond is BaseKeep's redraft ranking. This-year baseball, the full ranked tape.",
        "img/bb-logo.jpg",
    ),
    "trade.html": (
        "Dynasty Baseball Trade Calculator | BaseKeep",
        "Keep, Lineup, Pitchers, The Diamond (redraft), Saves, SV+H. Rank becomes BK Value. Fair is within 8%.",
        "img/bb-logo.jpg",
    ),
    "news.html": (
        "BK News Baseball - IL, Roster, and Manager Tape | BaseKeep",
        "Hourly baseball IL, roster, and manager reports clustered with links back to Keep player files.",
        "img/bb-logo.jpg",
    ),
    "players/index.html": (
        "MLB Dynasty Player Files | BaseKeep",
        "The full Keep tape, one cream card each: 2026/2025 line, every board, tape.",
        "img/bb-logo.jpg",
    ),
    "the-x.html": (
        "The X - Baseball Memes from X | BaseKeep",
        "Fun tape, not news. MLB memes and shitposts pulled from X via Google News.",
        "img/bb-logo.jpg",
    ),
    "trade-keep.html": (
        "Dynasty Baseball Overall Trade Calculator | BaseKeep",
        "Trade calculator on The Keep overall ranks. Rank becomes BK Value (12,000 at 1.01). Fair is within 8%.",
        "img/bb-logo.jpg",
    ),
    "trade-lineup.html": (
        "Dynasty Hitter Trade Calculator | BaseKeep",
        "Trade calculator on The Lineup. Hitters only. Rank becomes BK Value. Fair is within 8%.",
        "img/bb-logo.jpg",
    ),
    "trade-pitchers.html": (
        "Dynasty Pitcher Trade Calculator | BaseKeep",
        "Trade calculator on BK's Pitchers. Rank becomes BK Value. Fair is within 8%.",
        "img/bb-logo.jpg",
    ),
    "trade-redraft.html": (
        "The Diamond Trade Calculator | BaseKeep",
        "Trade calculator on The Diamond, BaseKeep's redraft ranking. No future picks. Rank becomes BK Value. Fair is within 8%.",
        "img/bb-logo.jpg",
    ),
    "trade-saves.html": (
        "Saves League Trade Calculator | BaseKeep",
        "Bullpen saves board as BK Value. Fair is within 8%.",
        "img/bb-logo.jpg",
    ),
    "trade-svh.html": (
        "Saves Plus Holds Trade Calculator | BaseKeep",
        "SV+H bullpen board as BK Value. Fair is within 8%.",
        "img/bb-logo.jpg",
    ),
}

BB_ALSO = {
    "the-keep.html": [
        ("the-diamond.html", "The Diamond", "Redraft ranking, this year."),
        ("the-farm.html", "The Farm", "Top 100 prospects."),
        ("the-lineup.html", "The Lineup", "Hitters only."),
        ("pitchers.html", "BK's Pitchers", "Top 150 arms."),
        ("trade-keep.html", "Keep Calculator", "Overall dynasty values."),
        ("players/index.html", "Player Files", "Every Keep 400 name."),
        ("news.html", "BK News", "IL, roster, managers."),
    ],
    "the-diamond.html": [
        ("the-keep.html", "The Keep", "Dynasty overall 400."),
        ("the-farm.html", "The Farm", "Top 100 prospects."),
        ("trade-redraft.html", "Diamond Calculator", "This-year values."),
        ("players/index.html", "Player Files", "Keep files."),
        ("news.html", "BK News", "September tape."),
    ],
    "the-farm.html": [
        ("the-keep.html", "The Keep", "Dynasty overall 400."),
        ("the-diamond.html", "The Diamond", "Redraft, this year."),
        ("players/index.html", "Player Files", "Photos and paths."),
        ("news.html", "BK News", "Call-up tape."),
    ],
    "the-lineup.html": [
        ("the-keep.html", "The Keep", "Overall dynasty."),
        ("pitchers.html", "BK's Pitchers", "The arms."),
        ("trade-lineup.html", "Lineup Calculator", "Hitters only."),
        ("players/index.html", "Player Files", "Keep 400."),
    ],
    "pitchers.html": [
        ("the-keep.html", "The Keep", "Overall dynasty."),
        ("bullpen.html", "Bullpen Saves", "Relievers."),
        ("trade-pitchers.html", "Pitcher Calculator", "Arms as BK Value."),
        ("the-lineup.html", "The Lineup", "Hitters only."),
    ],
    "bullpen.html": [
        ("bullpen-holds.html", "SV+H", "Holds counted."),
        ("pitchers.html", "BK's Pitchers", "Starters and two-way."),
        ("trade-saves.html", "Saves Calculator", "RP values."),
        ("the-keep.html", "The Keep", "Overall dynasty."),
    ],
    "bullpen-holds.html": [
        ("bullpen.html", "Saves", "Traditional closer board."),
        ("pitchers.html", "BK's Pitchers", "Starters."),
        ("trade-svh.html", "SV+H Calculator", "Holds counted."),
        ("the-keep.html", "The Keep", "Overall dynasty."),
    ],
    "news.html": [
        ("the-keep.html", "The Keep", "The ranks the wire moves."),
        ("players/index.html", "Player Files", "Named in the tape."),
        ("../news.html", "Football BK News", "NFL injury tape."),
        ("the-x.html", "The X", "MLB memes."),
    ],
    "players/index.html": [
        ("the-keep.html", "The Keep", "Dynasty 400."),
        ("the-diamond.html", "The Diamond", "Redraft."),
        ("the-farm.html", "The Farm", "Top 100 prospects."),
        ("news.html", "BK News", "Hourly wire."),
        ("trade.html", "Trade Calculators", "Price any name."),
    ],
    "the-x.html": [
        ("news.html", "BK News", "The actual wire."),
        ("../the-x.html", "Football The X", "NFL memes."),
        ("../pl/the-x.html", "PitchKeep The X", "PL memes."),
    ],
    "trade.html": [
        ("the-keep.html", "The Keep", "Overall dynasty ranks."),
        ("the-diamond.html", "The Diamond", "Redraft ranks."),
        ("players/index.html", "Player Files", "Every name in the calc."),
    ],
}

BB_HOME_FAQ = [
    ("What is BaseKeep?", "BaseKeep is baseball on Ball Keep. The Keep is dynasty overall Super Aggregate of RotoGraphs, TDG Points, TDG OBP, FantasyPros, FantraxHQ, and Harry Knows Ball versus every other board that ranked the name. Harry Knows Ball ELO values plus age overweight young, highly valued players. The Diamond is this-year redraft. The Farm is the top 100 prospects. Same BK Value curve as football."),
    ("How is The Keep ranked?", "Super Aggregate of the six independently sourced long boards versus every other board that ranked the name. Harry Knows Ball publishes ELO crowd values, not just ordinal ranks. Those values and age pull young, highly valued names toward their best long-core ranks so a single cold board cannot pin them."),
    ("Where is the MLB news?", "BK News on this board clusters IL, roster, DFA, and manager tape. The banner on the news page says when the last scrape landed."),
]
BB_FARM_FAQ = [
    ("What is The Farm?", "BaseKeep's top 100 prospects. Five boards: MLB Pipeline in-season 100, Baseball America August 100, ESPN Kiley McDaniel, Sports Illustrated midseason 50, and FanGraphs The Board."),
    ("Who qualifies?", "Minor-league names and MLB rookies with 142 career games or fewer. Graduates over that cap drop off."),
    ("What is arrival and path?", "Estimated arrival is the year the name is most likely to stick. Path is the cleanest route to everyday playtime: the job, the blocker, and the level in front of them."),
]
BB_KEEP_FAQ = [
    ("What is The Keep on BaseKeep?", f"Dynasty baseball Super Aggregate, rebuilt {UPDATED}. Six independently sourced boards (RotoGraphs, TDG Points, TDG OBP, FantasyPros Dynasty ECR, FantraxHQ Dynasty, Harry Knows Ball) versus every other board that ranked the name. HKB ELO values plus age overweight young, highly valued players."),
    ("How does BK Value work here?", "Keep rank becomes BK Value. Rank 1 is 12,000. Fair is within 8%."),
    ("Where are hitters and pitchers split?", "The Lineup is bats. BK's Pitchers is arms. Ohtani lives on both sides of that split."),
]
BB_TRADE_FAQ = [
    ("How does the baseball calculator work?", "Rank becomes BK Value the same way it does on football. Rank 1 is 12,000. Fair is within 8%."),
    ("Which calc should I use?", "Keep for overall dynasty. Lineup or Pitchers when the deal is bats or arms. The Diamond for this-year redraft."),
]
BB_NEWS_FAQ = [
    ("Where does BaseKeep news come from?", "Hourly clusters from MLB RSS, Google News, X, and YouTube, linked to Keep player files."),
    ("How often does it refresh?", "The scrape runs every hour with the rest of Ball Keep."),
]


def bb_page(title, path, body, extra_js="", depth=1, description=None, image=None, doc_title=None,
            crumbs=None, extra_jsonld=None, og_type="website", published=None, modified=None,
            robots=None, canonical=None, schema_type=None, body_class=""):
    prefix = "../" * depth
    packed = BB_SEO.get(path)
    full_title = doc_title or (packed[0] if packed else f"{title} | BaseKeep")
    desc = description or (packed[1] if packed else f"{title} on BaseKeep. Dynasty baseball rankings, BK Value, and BK News. Updated {UPDATED}.")
    img = image or (packed[2] if packed else "img/bb-logo.jpg")
    head_nav = sport_header_nav(
        BB_NAV_GROUPS,
        path,
        lambda h: bb_nav_target(h, path, depth),
        lambda h: bb_nav_current(h, path),
        bb_nav_target("players/index.html", path, depth),
    )
    foot = grouped_nav(
        BB_NAV_GROUPS,
        lambda h: bb_nav_target(h, path, depth),
        lambda h: bb_nav_current(h, path),
        skip_home=True,
        skip_current=True,
        nav_class="footer-nav site-nav",
        aria_label="On this board",
        limit_per_group=2,
    )
    crumb_html = crumbs or ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
{head_tags(title=full_title, description=desc, canonical=canonical or canon(path, "bb/"), image=img, brand="BaseKeep", brand_url="https://ballkeep.com/bb/", extra_jsonld=extra_jsonld, og_type=og_type, published=published, modified=modified, robots=robots, schema_type=schema_type)}
  <link rel="stylesheet" href="{prefix}css/bb.css?v={CHROME_VER}" />
  <link rel="stylesheet" href="{prefix}css/chrome.css?v={CHROME_VER}" />
  <link rel="icon" href="{prefix}img/bb-logo.jpg" />
  {theme_boot()}
</head>
<body{f' class="{esc(body_class)}"' if body_class else ""}>
  <div class="wrap">
    <header class="site">
      <a class="brand" href="{'index.html' if depth == 1 else '../index.html'}">
        <img src="{prefix}img/bb-logo.jpg" alt="BaseKeep circular baseball logo" width="56" height="56" />
        <div>
          <p class="brand-title">{wordmark()}</p>
          <p>The Keep · The Diamond · The Farm</p>
        </div>
      </a>
      {sports_top("bb", depth)}
      {head_nav}
    </header>
    {crumb_html}
    {body}
    <footer>
      <div class="footer-mast">
        <p class="footer-mark">{wordmark()}</p>
        <p>© {date.today().year} BaseKeep · ballkeep.com/bb · Rankings aggregated {UPDATED}. Not affiliated with MLB.</p>
      </div>
      <div class="footer-cols">{foot}</div>
      {legal_links(depth)}
      {sports_footer("bb", depth)}
    </footer>
  </div>
  <script src="{prefix}js/theme.js?v={CHROME_VER}" defer></script>
  {extra_js}
</body>
</html>
"""


def bb_board_page(title, path, body, extra_js="", depth=1, extra_jsonld=None):
    extra = also_on_desk(BB_ALSO.get(path) or [])
    home = "index.html" if depth == 1 else "../index.html"
    ld = [breadcrumb_jsonld([
        ("BaseKeep", "https://ballkeep.com/bb/"),
        (title, canon(path, "bb/")),
    ])]
    for blob in extra_jsonld or []:
        if blob:
            ld.append(blob)
    prefix = "../" * depth
    board_tag = f'<script src="{prefix}js/board.js?v={CHROME_VER}" defer></script>'
    if "js/board.js" not in (extra_js or ""):
        extra_js = (extra_js or "") + board_tag
    return bb_page(
        title, path, body + extra, extra_js, depth=depth,
        crumbs=breadcrumbs([("BaseKeep", home), (title, None)]),
        extra_jsonld=ld,
        schema_type="CollectionPage",
    )


def _rank_th(label):
    cls = ""
    src = {"RG", "TDG", "FP ECR", "Avg", "# Boards", "Adj.", "Pipeline", "Boards", "BA", "ESPN"}
    if label == "BK Value":
        cls = "c-val"
    elif label == "Age":
        cls = "c-age"
    elif label in ("Arrival", "ETA"):
        cls = "c-eta"
    elif label == "Path":
        cls = "c-path"
    elif label == "Pos/Team":
        cls = "c-pos-team"
    elif label in src:
        cls = "src-col"
    elif label in ("AB", "IP"):
        cls = "c-ab" if label == "AB" else "c-ip"
    elif label not in ("BK", "Player", "Pos", "Team", "Level", "MLB G"):
        cls = "desk-only"
    attr = f' class="{cls}"' if cls else ""
    return f"<th{attr}>{esc(label)}</th>"


def face_src(r, media, depth=1):
    key = r.get("key") or ""
    slug = slugify(r.get("name") or "")
    m = (media or {}).get(key) or (media or {}).get(slug) or {}
    img = m.get("image") or "img/bb-logo.jpg"
    return "../" * depth + img


def fmt_val(n):
    try:
        return f"{int(n):,}"
    except (TypeError, ValueError):
        return ""


def home_rank_preview(rows, media, n=16):
    items = []
    for r in rows[:n]:
        name = r.get("name") or ""
        href = f"players/{slugify(name)}.html" if name else ""
        pos = r.get("pos") or ""
        team = r.get("team") or ""
        val = fmt_val(r.get("value"))
        face = (
            f'<img class="face" src="{esc(face_src(r, media))}" '
            f'alt="{esc(face_alt(name))}" width="40" height="40" loading="lazy" />'
        )
        name_html = (
            f'<a class="player-link" href="{esc(href)}"><strong>{esc(name)}</strong></a>'
            if href else f"<strong>{esc(name)}</strong>"
        )
        items.append(
            "<li>"
            f'<div class="home-rank-row">'
            f'<span class="home-rk">{esc(r.get("bk") or "")}</span>'
            f"{face}"
            f'<span class="home-rank-meta">{name_html}'
            f'<span>{esc(pos)} · {esc(team)}</span></span>'
            f'<span class="home-val">{esc(val)}</span>'
            "</div></li>"
        )
    return f'<ol class="home-rank-list">{"".join(items)}</ol>'


def rank_table(rows, extra_headers=None, extra_cells=None, player_prefix="", media=None, faces=False, show_age=False, depth=1, show_all=False):
    extra_headers = extra_headers or []
    extra_cells = extra_cells or (lambda r: "")
    media = media or {}
    cols = ["BK", "Player", "Pos/Team"]
    if show_age:
        cols.append("Age")
    head = "".join(_rank_th(h) for h in cols + extra_headers)
    body = []
    for r in rows:
        pos = r.get("pos") or ""
        pos0 = pos.split("/")[0]
        team = r.get("team") or ""
        slug = slugify(r["name"])
        href = f"{player_prefix}players/{slug}.html"
        age_txt = str(r["age"]) if r.get("age") not in (None, "") else ""
        if show_age and not age_txt:
            age_txt = str((media.get(r.get("key") or "") or {}).get("age") or "")
        extra_meta = ""
        if r.get("ab") not in (None, "") or r.get("ip") not in (None, ""):
            ip_v = r.get("ip")
            if ip_v in (None, ""):
                ip_txt = "0"
            else:
                ip_txt = f"{float(ip_v):.1f}".rstrip("0").rstrip(".")
            extra_meta = f" · {int(r.get('ab') or 0)} AB · {esc(ip_txt)} IP"
        meta = (
            f'<div class="row-meta"><span class="pos {esc(pos0)}">{esc(pos)}</span>'
            f" · {esc(team)}{extra_meta}</div>"
        )
        pos_team = (
            f'<span class="pos {esc(pos0)}">{esc(pos)}</span>'
            + (f'<span class="team-tag">{esc(team)}</span>' if team else "")
        )
        face = ""
        if faces:
            face = (
                f'<img class="face pos-{esc(pos0)}" src="{esc(face_src(r, media, depth))}" '
                f'alt="{esc(face_alt(r.get("name")))}" width="40" height="40" loading="lazy" />'
            )
        tag = ""
        if r.get("bk_model"):
            tag = '<span class="src-tag">BK model</span>'
        stack = (
            f'<span class="name-stack"><a class="player-link" href="{esc(href)}">'
            f'<strong>{esc(r["name"])}</strong></a>{tag}{meta}</span>'
        )
        dn = rank_search_key(r.get("name"), pos, team, r.get("group"))
        age_cell = f'<td class="c-age">{esc(age_txt)}</td>' if show_age else ""
        body.append(
            f'<tr data-pos="{esc(pos0)}" data-group="{esc(r.get("group") or "")}" data-name="{dn}" '
            f'data-rank="{esc(r.get("bk") or "")}" data-age="{esc(age_txt)}" data-val="{esc(r.get("value") or "")}">'
            f'<td class="rk c-rank">{r.get("bk","")}</td>'
            f'<td class="c-name"><div class="name-cell">{face}{stack}</div></td>'
            f'<td class="c-pos-team">{pos_team}</td>'
            f"{age_cell}"
            f"{extra_cells(r)}"
            "</tr>"
        )
    has_src = any(h in {"RG", "TDG", "Avg", "# Boards", "Adj.", "Pipeline", "Boards"} for h in extra_headers)
    tools = board_tools_html(has_src)
    bits = ["rank-table", "compact"]
    if faces:
        bits.append("faces")
    else:
        bits.append("noface")
    show_attr = ' data-show-all="1"' if show_all else ""
    return (
        f"{tools}"
        f'<div class="table-wrap"><table class="{" ".join(bits)}"{show_attr}>'
        f"<thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table></div>"
        f'<p class="board-empty" hidden>No players match that search.</p>'
    )


def sources_panel(sources=None, heading="Boards in This Aggregate", note=None):
    rows = sources if sources is not None else BB_KEEP_SOURCES[:3]
    lis = []
    for name, url, src_note in rows:
        if url:
            lis.append(f'<li><a href="{esc(url)}">{esc(name)}</a> - {esc(src_note)}</li>')
        else:
            lis.append(f"<li><strong>{esc(name)}</strong> - {esc(src_note)}</li>")
    footer = note or "6 independently sourced boards (RotoGraphs, TDG Points, TDG OBP, FantasyPros, FantraxHQ, Harry Knows Ball)."
    return (
        '<section class="sources-box panel">'
        '<p class="kicker">Sources</p>'
        f"<h3>{esc(heading)}</h3>"
        f"<ol>{''.join(lis)}</ol>"
        f'<p class="note">{esc(footer)}</p></section>'
    )


def val_cell(r):
    ranks = r.get("ranks") or {}
    rg = ranks.get("RotoGraphs Model")
    tdg = ranks.get("TDG Points")
    return (
        f'<td class="src-col">{rg if rg not in (None, "") else "-"}</td>'
        f'<td class="src-col">{tdg if tdg not in (None, "") else "-"}</td>'
        f'<td class="src-col">{r["avg"]}</td>'
        f'<td class="src-col">{r["n"]}</td>'
        f'<td class="c-val val">{int(r["value"]):,}</td>'
    )


def filter_js(groups):
    btns = "".join(f'<button type="button" data-pos="{g}">{g}</button>' for g in groups)
    return f"""
    <div class="filters" id="posf"><button type="button" class="active" data-pos="all">All</button>{btns}</div>
    """, """<script>
    const box = document.getElementById('posf');
    if (box) box.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      box.querySelectorAll('button').forEach(x => x.classList.remove('active'));
      b.classList.add('active');
      if (window.applyRankFilter) { applyRankFilter(); return; }
      const p = b.dataset.pos;
      document.querySelectorAll('tbody tr').forEach(tr => {
        const hit = p === 'all' || tr.dataset.pos === p || tr.dataset.group === p;
        tr.style.display = hit ? '' : 'none';
      });
    });
    </script>"""


def page_label(kicker, title, sub=""):
    sub_html = f'<p class="mast-sub">{esc(sub)}</p>' if sub else ""
    return (
        f'<section class="hero page-label" aria-label="{esc(title)}">'
        f'<div class="hero-card">'
        f'<div class="mast-row">'
        f'<img class="mast-mark" src="../img/bb-logo.jpg" alt="BaseKeep circular baseball logo" />'
        f'<div class="mast-copy">'
        f'<p class="mast-kicker">{esc(kicker)}</p>'
        f"<h1>{esc(title)}</h1>"
        f'<span class="mast-rule" aria-hidden="true"></span>'
        f"{sub_html}"
        f"</div></div></div></section>"
    )


def load_bb_media():
    media = {}
    for rel in ("data/bb-media.json", "data/bb-prospect-media.json"):
        path = ROOT / rel
        if path.exists():
            media.update(json.loads(path.read_text()))
    return media


def load_bb_savant():
    path = ROOT / "data/bb-savant.json"
    if not path.exists():
        return {"batters": {}, "pitchers": {}}
    return json.loads(path.read_text())


BAT_STARCAST = [
    ("xwoba", "xwOBA"),
    ("xba", "xBA"),
    ("xslg", "xSLG"),
    ("xiso", "xISO"),
    ("xobp", "xOBP"),
    ("brl", "Barrels"),
    ("brl_percent", "Barrel %"),
    ("exit_velocity", "EV"),
    ("max_ev", "Max EV"),
    ("hard_hit_percent", "Hard Hit %"),
    ("k_percent", "K %"),
    ("bb_percent", "BB %"),
    ("whiff_percent", "Whiff %"),
    ("chase_percent", "Chase %"),
    ("sprint_speed", "Speed"),
    ("arm_strength", "Arm"),
    ("oaa", "OAA"),
    ("bat_speed", "Bat Speed"),
    ("squared_up_rate", "Squared Up"),
    ("swing_length", "Swing Len"),
]
PIT_STARCAST = [
    ("xera", "xERA"),
    ("xwoba", "xwOBA"),
    ("fb_velocity", "FB Velo"),
    ("fb_spin", "FB Spin"),
    ("curve_spin", "CU Spin"),
    ("k_percent", "K %"),
    ("bb_percent", "BB %"),
    ("whiff_percent", "Whiff %"),
    ("chase_percent", "Chase %"),
    ("brl_percent", "Barrel %"),
    ("hard_hit_percent", "Hard Hit %"),
    ("exit_velocity", "EV"),
    ("max_ev", "Max EV"),
]


def savant_color(pct: int) -> str:
    p = max(0, min(100, int(pct))) / 100.0
    if p < 0.5:
        t = p * 2
        r = int(200 + (236 - 200) * t)
        g = int(16 + (236 - 16) * t)
        b = int(46 + (236 - 46) * t)
    else:
        t = (p - 0.5) * 2
        r = int(236 + (22 - 236) * t)
        g = int(236 + (80 - 236) * t)
        b = int(236 + (160 - 236) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


def savant_player_url(name: str, mlb_id) -> str:
    return f"https://baseballsavant.mlb.com/savant-player/{slugify(name)}-{int(mlb_id)}"


def savant_roles(r, media) -> list[str]:
    g = (r.get("group") or "").upper()
    hit = bool((media.get("hit") or {}).get("g") or (media.get("hit_2025") or {}).get("g"))
    pit = bool(
        (media.get("pit") or {}).get("ip")
        or (media.get("pit") or {}).get("g")
        or (media.get("pit_2025") or {}).get("ip")
    )
    if g == "UT" or (hit and pit):
        return ["batter", "pitcher"]
    if g in ("SP", "RP"):
        return ["pitcher"]
    return ["batter"]


def starcast_html(title: str, rec: dict, metrics) -> str:
    rows = []
    for key, label in metrics:
        val = rec.get(key)
        if val in (None, ""):
            continue
        try:
            pct = int(val)
        except (TypeError, ValueError):
            continue
        pct = max(0, min(100, pct))
        color = savant_color(pct)
        rows.append(
            f'<div class="starcast-row">'
            f'<span class="sc-lab">{esc(label)}</span>'
            f'<div class="sc-track"><i class="sc-fill" style="width:{pct}%;background:{color}"></i></div>'
            f'<span class="sc-pct">{pct}</span></div>'
        )
    if not rows:
        return ""
    year = rec.get("year") or ""
    return (
        f'<div class="starcast-pane">'
        f'<h3>{esc(title)}{f" · {year}" if year else ""}</h3>'
        f'{"".join(rows)}</div>'
    )


def savant_block(r, media, savant) -> str:
    mlb_id = media.get("mlb_id")
    if not mlb_id:
        return ""
    try:
        mlb_id = int(mlb_id)
    except (TypeError, ValueError):
        return ""
    href = savant_player_url(r["name"], mlb_id)
    roles = savant_roles(r, media)
    batters = (savant or {}).get("batters") or {}
    pitchers = (savant or {}).get("pitchers") or {}
    panes = []
    if "batter" in roles:
        panes.append(starcast_html("Batter", batters.get(str(mlb_id)) or {}, BAT_STARCAST))
    if "pitcher" in roles:
        panes.append(starcast_html("Pitcher", pitchers.get(str(mlb_id)) or {}, PIT_STARCAST))
    panes = [p for p in panes if p]
    starcast = f'<div class="starcast-grid">{"".join(panes)}</div>' if panes else (
        '<p class="note">No 2026 Savant percentile sample yet. The spray and pitch charts below still load from Baseball Savant.</p>'
    )
    frames = []
    if "batter" in roles:
        spray = (
            "https://baseballsavant.mlb.com/player-comparison"
            f"?playerIds={mlb_id}&seasons=2026&ddlChartType=spray"
        )
        frames.append(
            f'<div class="savant-chart">'
            f"<h3>Hits spray chart</h3>"
            f'<iframe class="savant-embed" title="{esc(r["name"])} spray chart" '
            f'src="{esc(spray)}" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>'
            f'<p class="note"><a href="{esc(spray)}" target="_blank" rel="noopener">Open spray chart on Baseball Savant</a></p>'
            f"</div>"
        )
    if "pitcher" in roles:
        pitch = (
            "https://baseballsavant.mlb.com/player-comparison"
            f"?playerIds={mlb_id}&seasons=2026&ddlChartType=pitch"
        )
        frames.append(
            f'<div class="savant-chart">'
            f"<h3>Pitch chart</h3>"
            f'<iframe class="savant-embed" title="{esc(r["name"])} pitch chart" '
            f'src="{esc(pitch)}" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>'
            f'<p class="note"><a href="{esc(pitch)}" target="_blank" rel="noopener">Open pitch chart on Baseball Savant</a></p>'
            f"</div>"
        )
    return f"""
    <section class="panel savant-panel">
      <p class="kicker">Baseball Savant</p>
      <h3>Starcast · spray · pitch</h3>
      <p class="note">Percentile ranks (Starcast) plus the official Savant spray chart for bats and pitch chart for arms. <a href="{esc(href)}" target="_blank" rel="noopener">Open the full Baseball Savant page</a>.</p>
      {starcast}
      {"".join(frames)}
    </section>
    """


def nz(v, dash="-"):
    if v in (None, "", []):
        return dash
    return v


def stat_pills(media, group):
    pills = []
    hit = (media or {}).get("hit") or {}
    pit = (media or {}).get("pit") or {}
    if group in ("HIT", "UT") and hit.get("g"):
        pills.extend([
            ("AVG", hit.get("avg")),
            ("HR", hit.get("hr")),
            ("SB", hit.get("sb")),
            ("OPS", hit.get("ops")),
            ("R", hit.get("r")),
            ("RBI", hit.get("rbi")),
            ("G", hit.get("g")),
            ("BB", hit.get("bb")),
        ])
    if group in ("SP", "RP", "UT") and (pit.get("g") or pit.get("ip")):
        pills.extend([
            ("ERA", pit.get("era")),
            ("WHIP", pit.get("whip")),
            ("K", pit.get("so")),
            ("IP", pit.get("ip")),
            ("W", pit.get("w")),
            ("SV", pit.get("sv")),
            ("HLD", pit.get("hld")),
            ("K/9", pit.get("k9")),
        ])
    pills = [(k, v) for k, v in pills if v not in (None, "", 0, "0", ".000") or k in ("AVG", "ERA", "SV")]
    if not pills:
        return ""
    cells = "".join(
        f'<div class="stat-pill"><small>{esc(k)}</small><strong>{esc(v)}</strong></div>'
        for k, v in pills[:8]
    )
    return f'<div class="stat-strip">{cells}</div>'


def bio_line(media, r):
    bits = []
    if media.get("number"):
        bits.append(f"#{media['number']}")
    pos = r.get("pos") or media.get("pos") or ""
    team = r.get("team") or media.get("team") or ""
    if pos:
        bits.append(pos)
    if team or media.get("team_name"):
        bits.append(media.get("team_name") or team)
    age = r.get("age") or media.get("age") or ""
    if age:
        bits.append(f"age {age}")
    if media.get("bats") or media.get("throws"):
        bits.append(f"B/T {media.get('bats') or '-'}{media.get('throws') or ''}")
    if media.get("height"):
        ht = media["height"]
        if media.get("weight"):
            ht += f" / {media['weight']} lbs"
        bits.append(ht)
    if media.get("debut"):
        bits.append(f"MLB debut {media['debut'][:4]}")
    elif media.get("draft"):
        bits.append(f"Draft {media['draft']}")
    home = ", ".join(x for x in (media.get("birth_city"), media.get("birth_country")) if x)
    if home:
        bits.append(home)
    return " · ".join(str(b) for b in bits)


def plusminus_html(plus, minus):
    if not plus and not minus:
        return ""
    left = (
        f'<div class="pm"><h3>Plus</h3><ul>{"".join(f"<li>{esc(x)}</li>" for x in plus)}</ul></div>'
        if plus else ""
    )
    right = (
        f'<div class="pm"><h3>Minus</h3><ul>{"".join(f"<li>{esc(x)}</li>" for x in minus)}</ul></div>'
        if minus else ""
    )
    return f'<div class="plusminus">{left}{right}</div>'


def facts_table(media, r):
    media = media or {}
    items = []
    if r.get("avg") is not None:
        items.append(("Keep avg", r["avg"]))
    if r.get("n"):
        items.append(("# Boards", r["n"]))
    if r.get("value"):
        items.append(("BK Value", f"{int(r['value']):,}"))
    ranks = r.get("ranks") or {}
    if ranks:
        items.append(("Spread", f"{min(ranks.values())}-{max(ranks.values())}"))
    if not items:
        return ""
    cells = "".join(
        f'<div class="fact"><small>{esc(k)}</small><strong>{esc(v)}</strong></div>'
        for k, v in items
    )
    return f'<div class="facts">{cells}</div>'


def _hit_row(year, st):
    if not st or not st.get("g"):
        return ""
    label = year
    if st.get("level") and st.get("level") != "MLB":
        label = f"{year} {st['level']}"
    cells = [
        label, st.get("g"), st.get("ab"), st.get("r"), st.get("h"), st.get("2b"),
        st.get("hr"), st.get("rbi"), st.get("sb"), st.get("bb"), st.get("so"),
        st.get("avg"), st.get("obp"), st.get("slg"), st.get("ops"),
    ]
    return "<tr>" + "".join(f"<td>{esc(nz(c))}</td>" for c in cells) + "</tr>"


def _pit_row(year, st):
    if not st or not (st.get("g") or st.get("ip")):
        return ""
    label = year
    if st.get("level") and st.get("level") != "MLB":
        label = f"{year} {st['level']}"
    cells = [
        label, st.get("g"), st.get("gs"), st.get("w"), st.get("l"), st.get("sv"),
        st.get("hld"), st.get("ip"), st.get("so"), st.get("bb"), st.get("hr"),
        st.get("era"), st.get("whip"), st.get("k9"),
    ]
    return "<tr>" + "".join(f"<td>{esc(nz(c))}</td>" for c in cells) + "</tr>"


def season_box(media):
    media = media or {}
    hit_rows = _hit_row("2026", media.get("hit")) + _hit_row("2025", media.get("hit_2025"))
    pit_rows = _pit_row("2026", media.get("pit")) + _pit_row("2025", media.get("pit_2025"))
    parts = []
    if hit_rows:
        parts.append(
        '<div class="panel season">'
            '<p class="kicker">Hitting</p>'
            '<div class="table-wrap"><table><thead><tr>'
            "<th>Year</th><th>G</th><th>AB</th><th>R</th><th>H</th><th>2B</th>"
            "<th>HR</th><th>RBI</th><th>SB</th><th>BB</th><th>SO</th>"
            "<th>AVG</th><th>OBP</th><th>SLG</th><th>OPS</th>"
            "</tr></thead><tbody>"
            f"{hit_rows}</tbody></table></div></div>"
        )
    if pit_rows:
        parts.append(
            '<div class="panel season">'
            '<p class="kicker">Pitching</p>'
            '<div class="table-wrap"><table><thead><tr>'
            "<th>Year</th><th>G</th><th>GS</th><th>W</th><th>L</th><th>SV</th>"
            "<th>HLD</th><th>IP</th><th>K</th><th>BB</th><th>HR</th>"
            "<th>ERA</th><th>WHIP</th><th>K/9</th>"
            "</tr></thead><tbody>"
            f"{pit_rows}</tbody></table></div></div>"
        )
    if not parts:
        return (
            '<p class="note">No MLB box score yet - prospect file. '
            "The Keep rank is the projection, not a 2026 line.</p>"
        )
    return "".join(parts)


def list_cards(lists, r):
    items = [
        ("The Keep", lists.get("BB Keep"), r.get("value"), "../the-keep.html"),
        ("The Farm", lists.get("The Farm"), None, "../the-farm.html"),
        ("The Lineup", lists.get("The Lineup"), None, "../the-lineup.html"),
        ("BK's Pitchers", lists.get("BK Pitchers"), None, "../pitchers.html"),
        ("The Diamond", lists.get("BB Redraft"), None, "../the-diamond.html"),
        ("Saves", lists.get("Saves"), None, "../bullpen.html"),
        ("SV+H", lists.get("SVH"), None, "../bullpen-holds.html"),
    ]
    cards = []
    for label, rank, val, href in items:
        if not rank:
            continue
        value = val if val else bk_value(rank)
        cards.append(rank_card(label, rank, value, href))
    return f'<div class="rank-grid">{"".join(cards)}</div>' if cards else ""


def farm_path_block(fr):
    if not fr:
        return ""
    games = fr.get("mlb_g")
    games_txt = "0" if games in (None, "") else str(games)
    return (
        '<section class="panel farm-path">'
        '<p class="kicker">The Farm</p>'
        f'<h3>Arrival {esc(fr.get("eta") or "")}</h3>'
        f'<p class="path-note">{esc(fr.get("path") or "")}</p>'
        f'<p class="note">{esc(fr.get("level") or "")} · {esc(games_txt)} MLB games · '
        f'{esc(fr.get("n") or 0)} boards · avg {esc(fr.get("avg") or "")}</p>'
        "</section>"
    )


def farm_extra(r):
    ranks = r.get("ranks") or {}
    pipe = ranks.get("MLB Pipeline")
    games = r.get("mlb_g")
    games_txt = "0" if games in (None, "") else str(games)
    return (
        f'<td class="desk-only">{esc(r.get("level") or "")}</td>'
        f'<td class="desk-only">{esc(games_txt)}</td>'
        f'<td class="c-eta">{esc(r.get("eta") or "")}</td>'
        f'<td class="c-path path-note">{esc(r.get("path") or "")}</td>'
        f'<td class="src-col">{pipe if pipe not in (None, "") else "-"}</td>'
        f'<td class="src-col">{r.get("n") or 0}</td>'
        f'<td class="c-val val">{int(r.get("value") or 0):,}</td>'
    )


def boards_table(ranks):
    if not ranks:
        return ""
    rows = sorted(ranks.items(), key=lambda kv: kv[1])
    vals = [v for _s, v in rows]
    lo, hi = min(vals), max(vals)
    body = []
    for src, rk in rows:
        cls = "hi" if rk == lo else ("lo" if rk == hi and hi != lo else "")
        body.append(f'<tr class="{cls}"><td>{esc(src)}</td><td class="rk">{rk}</td></tr>')
    return (
        '<section class="panel">'
        '<p class="kicker">Every Board</p>'
        f"<h3>Spread {lo}-{hi} · {len(rows)} sources</h3>"
        f'<div class="table-wrap"><table class="boards"><thead><tr><th>Source</th><th>Rank</th></tr></thead>'
        f"<tbody>{''.join(body)}</tbody></table></div></section>"
    )


def neighbors(keep, idx):
    return related_players_html(
        keep,
        keep[idx] if 0 <= idx < len(keep) else {},
        lambda p: f"{slugify(p['name'])}.html",
        nearby_label="On The Keep nearby",
        pos_label="Same position on the 400",
        team_label="Same club",
    )


def same_pos(keep, r, limit=6):
    pos = (r.get("pos") or "").split("/")[0]
    others = [p for p in keep if p["key"] != r["key"] and (p.get("pos") or "").split("/")[0] == pos][:limit]
    if not others:
        return ""
    links = " · ".join(
        f'<a class="player-link" href="{slugify(p["name"])}.html">{esc(p["name"])}</a> #{p["bk"]}'
        for p in others
    )
    return f'<p class="note"><strong>Same position on the 300</strong> - {links}</p>'


def waiver_note(name, dynasty, redraft):
    bits = []
    for w in dynasty:
        if w["name"].lower() == name.lower() or name.lower() in w["name"].lower():
            bits.append(f"Dynasty Wire P{w['pri']}: {w['why']}")
    for w in redraft:
        if w["name"].lower() == name.lower() or name.lower() in w["name"].lower():
            bits.append(f"Redraft Wire P{w['pri']}: {w['why']}")
    if not bits:
        return ""
    return (
        '<section class="panel">'
        '<p class="kicker">On the Wire</p>'
        + "".join(f"<p>{esc(b)}</p>" for b in bits)
        + "</section>"
    )


def bb_grafs(r, lists=None, media=None):
    lists = lists or {}
    media = media or {}
    keep = r.get("bk")
    n = r.get("n") or 0
    age = r.get("age") or media.get("age") or ""
    g = r.get("group") or ""
    hit = media.get("hit") or {}
    pit = media.get("pit") or {}
    ranks = r.get("ranks") or {}
    try:
        age_n = int(age) if age not in ("", None) else None
    except (TypeError, ValueError):
        age_n = None
    plus, minus = [], []
    if lists.get("BB Redraft") and keep and lists["BB Redraft"] + 20 < keep:
        plus.append(f"The Diamond #{lists['BB Redraft']} vs Keep #{keep} - helping now more than the dynasty slot.")
    if lists.get("BB Redraft") and keep and lists["BB Redraft"] > keep + 25:
        minus.append(f"The Diamond #{lists['BB Redraft']} vs Keep #{keep} - future, not a September stream.")
    if age_n and age_n >= 33:
        minus.append(f"Age {age_n} - dynasty tax.")
    if g == "RP":
        minus.append("RP: the ninth can vanish in a week.")
    if ranks:
        vals = list(ranks.values())
        spread = max(vals) - min(vals)
        if spread >= 40:
            minus.append(f"Board spread {min(vals)}-{max(vals)} ({spread} ranks).")
    if pit.get("era") and g in ("SP", "UT"):
        try:
            era = float(pit["era"])
            if era >= 4.50:
                minus.append(f"{pit['era']} ERA in {pit.get('ip') or '?'} IP.")
        except (TypeError, ValueError):
            pass
    if not media.get("mlb_id"):
        minus.append("No 2026 MLB line - prospect file. Rank is the projection.")
    bits = []
    if keep:
        bits.append(f"Keep #{keep}")
    if r.get("avg") is not None:
        bits.append(f"avg {r.get('avg')}")
    if n:
        bits.append("6 independently sourced boards")
    if hit.get("g"):
        bits.append(f"{hit.get('avg') or '-'} / {hit.get('hr') or 0} HR / {hit.get('sb') or 0} SB / {hit.get('ops') or '-'} OPS")
    elif pit.get("ip"):
        bits.append(f"{pit.get('era') or '-'} ERA, {pit.get('whip') or '-'} WHIP, {pit.get('so') or 0} K in {pit.get('ip')} IP")
    graf = " · ".join(str(b) for b in bits)
    return plus[:4], minus[:4], [graf] if graf else []


def write_player_pages(keep, lineup, pitchers, redraft, news_by_player=None, saves=None, svh=None, farm=None):
    news_by_player = news_by_player or {}
    farm = farm or []
    lu = {r["key"]: r for r in lineup}
    pit = {r["key"]: r for r in pitchers}
    rd = {r["key"]: r for r in redraft}
    sv = {r["key"]: r for r in (saves or [])}
    svh_m = {r["key"]: r for r in (svh or [])}
    farm_by = {r["key"]: r for r in farm}
    media_all = load_bb_media()
    savant = load_bb_savant()
    cards = []
    urls = []
    files = []
    keep_html = {"index.html"}
    for i, r in enumerate(keep):
        slug = slugify(r["name"])
        media = media_all.get(r["key"]) or {}
        lists = {"BB Keep": r["bk"]}
        if r["key"] in lu:
            lists["The Lineup"] = lu[r["key"]]["bk"]
        if r["key"] in pit:
            lists["BK Pitchers"] = pit[r["key"]]["bk"]
        if r["key"] in rd:
            lists["BB Redraft"] = rd[r["key"]]["bk"]
        if r["key"] in sv:
            lists["Saves"] = sv[r["key"]]["bk"]
        if r["key"] in svh_m:
            lists["SVH"] = svh_m[r["key"]]["bk"]
        if r["key"] in farm_by:
            lists["The Farm"] = farm_by[r["key"]]["bk"]
        plus, minus, grafs = bb_grafs(r, lists, media)
        img = media.get("image") or "img/bb-logo.jpg"
        img_src = "../../" + img
        news_hits = news_by_player.get(r["key"]) or []
        news_block = ""
        if news_hits:
            lis = "".join(
                f'<li><a href="../news/{esc(s["slug"])}.html">{esc(s.get("headline") or "Update")}</a> '
                f'<span class="news-meta">{esc(CATEGORY_LABEL.get(s.get("category") or "", ""))} · '
                f'{esc(news_when(s.get("updated") or s.get("published") or ""))}</span></li>'
                for s in news_hits[:10] if s.get("slug")
            )
            news_block = (
                '<p class="kicker" style="margin-top:22px">BK News</p>'
                f'<ul class="source-list">{lis}</ul>'
            )
        body = f"""
    <p class="kicker">Player File · {esc(r.get("pos") or media.get("pos") or "")} {esc(r.get("team") or media.get("team") or "")}</p>
    <div class="player-hero">
      <img src="{esc(img_src)}" alt="{esc(face_alt(r['name']))}" />
      <div>
        <h1>{esc(r["name"])}</h1>
        <p class="note">{esc(bio_line(media, r))}</p>
      </div>
    </div>
    {facts_table(media, r)}
    {season_box(media)}
    {list_cards(lists, r)}
    {farm_path_block(farm_by.get(r["key"]))}
    {grafs_html("The 2026 line", grafs, 2)}
    {savant_block(r, media, savant)}
    {plusminus_html(plus, minus)}
    {rank_spread_graph(r.get("ranks") or {}, fill="#1f6b3a", kicker="Board graph")}
    {boards_table(r.get("ranks") or {})}
    {news_block}
    {neighbors(keep, i)}
    <p class="note" style="margin-top:18px"><a href="index.html">All players</a> · <a href="../the-keep.html">The Keep</a> · <a href="../the-farm.html">The Farm</a> · <a href="../the-diamond.html">The Diamond</a> · <a href="../news.html">BK News</a> · <a href="../the-lineup.html">The Lineup</a> · <a href="../pitchers.html">Pitchers</a> · <a href="../trade-keep.html">Calculator</a></p>
    """
        seo_title = f"{r['name']} Fantasy Baseball Rankings (#{r['bk']} {r.get('pos') or ''} {r.get('team') or media.get('team') or ''})".strip()
        seo_desc = clip(
            f"{r['name']} is BaseKeep #{r['bk']}, {r.get('pos') or ''} "
            f"{r.get('team') or media.get('team') or ''}. Average {r.get('avg')} across 6 independently sourced boards. "
            f"BK Value {int(r.get('value') or 0):,}. Updated {UPDATED}."
        )
        player_abs = f"https://ballkeep.com/bb/players/{slug}.html"
        write(
            f"bb/players/{slug}.html",
            bb_page(
                r["name"], f"players/{slug}.html", body, depth=2,
                doc_title=seo_title, description=seo_desc, image=img,
                crumbs=breadcrumbs([
                    ("BaseKeep", "../index.html"),
                    ("Players", "index.html"),
                    (r["name"], None),
                ]),
                extra_jsonld=[
                    breadcrumb_jsonld([
                        ("BaseKeep", "https://ballkeep.com/bb/"),
                        ("Players", "https://ballkeep.com/bb/players/"),
                        (r["name"], player_abs),
                    ]),
                    person_jsonld(
                        r["name"], player_abs,
                        pos=r.get("pos") or "",
                        team=r.get("team") or media.get("team") or "",
                        image=img,
                        description=seo_desc,
                        sport="Baseball",
                    ),
                ],
            ),
        )
        keep_html.add(f"{slug}.html")
        cards.append(
            f'<a class="tile player-card" href="{slug}.html" data-pos="{esc((r.get("pos") or "").split("/")[0])}" data-group="{esc(r.get("group") or "")}" data-name="{esc((r.get("name") or "").lower())}">'
            f'<img src="../../{esc(img)}" alt="{esc(face_alt(r["name"]))}" />'
            f'<h3>{esc(r["name"])}</h3>'
            f'<p>{esc(r.get("pos") or "")} {esc(r.get("team") or media.get("team") or "")} · Keep #{r["bk"]}</p></a>'
        )
        urls.append(f"https://ballkeep.com/bb/players/{slug}.html")
        files.append({
            "key": r["key"],
            "slug": slug,
            "name": r["name"],
            "pos": r.get("pos") or "",
            "team": r.get("team") or media.get("team") or "",
            "age": r.get("age") or media.get("age") or "",
            "group": r.get("group") or "",
            "lists": lists,
            "plus": plus,
            "minus": minus,
            "grafs": grafs,
            "sport": "baseball",
            "url": f"https://ballkeep.com/bb/players/{slug}.html",
            "value": r.get("value"),
            "bk": r["bk"],
            "keep_avg": r.get("avg"),
            "keep_n": r.get("n"),
            "image": img,
            "mlb_id": media.get("mlb_id") or "",
            "number": media.get("number") or "",
            "bats": media.get("bats") or "",
            "throws": media.get("throws") or "",
            "height": media.get("height") or "",
            "weight": media.get("weight") or "",
            "debut": media.get("debut") or "",
            "draft": media.get("draft") or "",
            "birth": media.get("birth") or "",
            "birth_city": media.get("birth_city") or "",
            "birth_country": media.get("birth_country") or "",
            "team_name": media.get("team_name") or "",
            "hit": media.get("hit") or {},
            "pit": media.get("pit") or {},
            "hit_2025": media.get("hit_2025") or {},
            "pit_2025": media.get("pit_2025") or {},
            "savant": savant_player_url(r["name"], media["mlb_id"]) if media.get("mlb_id") else "",
        })
    keep_keys = {r["key"] for r in keep}
    for fr in farm:
        if fr["key"] in keep_keys:
            continue
        slug = slugify(fr["name"])
        media = media_all.get(fr["key"]) or {}
        lists = {"The Farm": fr["bk"]}
        plus = [fr.get("path")] if fr.get("path") else []
        minus = []
        if (fr.get("mlb_g") or 0) == 0:
            minus.append("No MLB games yet. The rank is a prospect board, not a big-league line.")
        grafs = [
            f"Farm #{fr['bk']}. Estimated arrival {fr.get('eta') or ''}. {fr.get('level') or ''} now.",
            f"{fr.get('mlb_g') or 0} career MLB games. Cap is 142 for this list.",
            fr.get("path") or "",
        ]
        grafs = [g for g in grafs if g]
        img = media.get("image") or "img/bb-logo.jpg"
        img_src = "../../" + img
        body = f"""
    <p class="kicker">Prospect File · {esc(fr.get("pos") or "")} {esc(fr.get("team") or "")}</p>
    <div class="player-hero">
      <img src="{esc(img_src)}" alt="{esc(face_alt(fr['name']))}" />
      <div>
        <h1>{esc(fr["name"])}</h1>
        <p class="note">{esc(fr.get("pos") or "")} · {esc(fr.get("team") or "")} · age {esc(fr.get("age") or "")} · {esc(fr.get("level") or "")}</p>
      </div>
    </div>
    {list_cards(lists, fr)}
    {farm_path_block(fr)}
    {grafs_html("The path", grafs, 2)}
    {rank_spread_graph(fr.get("ranks") or {}, fill="#1f6b3a", kicker="Prospect boards")}
    {boards_table(fr.get("ranks") or {})}
    <p class="note" style="margin-top:18px"><a href="index.html">All players</a> · <a href="../the-farm.html">The Farm</a> · <a href="../the-keep.html">The Keep</a> · <a href="../the-diamond.html">The Diamond</a></p>
    """
        seo_title = f"{fr['name']} MLB Prospect Rankings (#{fr['bk']} {fr.get('pos') or ''} {fr.get('team') or ''})".strip()
        seo_desc = clip(
            f"{fr['name']} is BaseKeep Farm #{fr['bk']}, {fr.get('pos') or ''} {fr.get('team') or ''}. "
            f"Arrival {fr.get('eta') or ''}. {fr.get('path') or ''} Updated {UPDATED}."
        )
        player_abs = f"https://ballkeep.com/bb/players/{slug}.html"
        write(
            f"bb/players/{slug}.html",
            bb_page(
                fr["name"], f"players/{slug}.html", body, depth=2,
                doc_title=seo_title, description=seo_desc, image=img,
                crumbs=breadcrumbs([
                    ("BaseKeep", "../index.html"),
                    ("The Farm", "../the-farm.html"),
                    (fr["name"], None),
                ]),
                extra_jsonld=[
                    breadcrumb_jsonld([
                        ("BaseKeep", "https://ballkeep.com/bb/"),
                        ("The Farm", "https://ballkeep.com/bb/the-farm.html"),
                        (fr["name"], player_abs),
                    ]),
                    person_jsonld(
                        fr["name"], player_abs,
                        pos=fr.get("pos") or "",
                        team=fr.get("team") or "",
                        image=img,
                        description=seo_desc,
                        sport="Baseball",
                    ),
                ],
            ),
        )
        keep_html.add(f"{slug}.html")
        cards.append(
            f'<a class="tile player-card" href="{slug}.html" data-pos="{esc((fr.get("pos") or "").split("/")[0])}" data-group="{esc(fr.get("group") or "")}" data-name="{esc((fr.get("name") or "").lower())}">'
            f'<img src="../../{esc(img)}" alt="{esc(face_alt(fr["name"]))}" />'
            f'<h3>{esc(fr["name"])}</h3>'
            f'<p>{esc(fr.get("pos") or "")} {esc(fr.get("team") or "")} · Farm #{fr["bk"]}</p></a>'
        )
        urls.append(player_abs)
        files.append({
            "key": fr["key"],
            "slug": slug,
            "name": fr["name"],
            "pos": fr.get("pos") or "",
            "team": fr.get("team") or "",
            "age": fr.get("age") or "",
            "group": fr.get("group") or "",
            "lists": lists,
            "plus": plus,
            "minus": minus,
            "grafs": grafs,
            "sport": "baseball",
            "url": player_abs,
            "value": fr.get("value"),
            "bk": fr["bk"],
            "farm_avg": fr.get("avg"),
            "farm_n": fr.get("n"),
            "eta": fr.get("eta") or "",
            "path": fr.get("path") or "",
            "level": fr.get("level") or "",
            "mlb_g": fr.get("mlb_g") or 0,
            "image": img,
        })
    flt, js = filter_js(["HIT", "SP", "RP", "UT", "C", "SS", "OF", "1B", "2B", "3B"])
    hub = f"""
    <p class="kicker">Player Files</p>
    <h1>The Keep, one name at a time</h1>
    <p class="note">The full Keep tape plus Farm names who are not on it. Headshot, ranks, arrival, and path. Filter the grid.</p>
    {hub_search_bar()}
    {flt}
    <div class="player-grid" id="bb-cards">{''.join(cards)}</div>
    {also_on_desk([
        ("../the-keep.html", "The Keep", "Dynasty 400."),
        ("../the-farm.html", "The Farm", "Top 100 prospects."),
        ("../the-diamond.html", "The Diamond", "Redraft."),
        ("../news.html", "BK News", "Hourly wire."),
        ("../trade.html", "Trade Calculators", "Price any name."),
    ])}
    """
    hub_js = hub_search_js()
    write("bb/players/index.html", bb_page(
        "Players", "players/index.html", hub, hub_js, depth=2,
        crumbs=breadcrumbs([("BaseKeep", "../index.html"), ("Players", None)]),
        extra_jsonld=[breadcrumb_jsonld([
            ("BaseKeep", "https://ballkeep.com/bb/"),
            ("Players", "https://ballkeep.com/bb/players/"),
        ])],
    ))
    dest = ROOT / "bb" / "players"
    for old in dest.glob("*.html"):
        if old.name not in keep_html:
            old.unlink()
    return urls, files



def trade_payload(label, file, blurb, rows, picks):
    players = []
    for r in rows:
        players.append({
            "id": slugify(r["name"]),
            "name": r["name"],
            "pos": r.get("pos") or "",
            "team": r.get("team") or "",
            "rank": r["bk"],
            "value": r.get("value") or bk_value(r["bk"]),
            "href": f"players/{slugify(r['name'])}.html",
        })
    return {
        "id": file.replace(".html", ""),
        "file": file,
        "label": label,
        "blurb": blurb,
        "players": players,
        "picks": picks if picks else [],
    }


def write_trade(payload, depth=1):
    body = f"""
    <p class="kicker">Trade Calculator</p>
    <h1>{esc(payload["label"])}</h1>
    <p class="note">{esc(payload["blurb"])} Fair is within 8%. Same BK Value curve as football: rank 1 = 12,000.</p>
    <p class="filters">
      <a href="trade.html">All calculators</a>
      <a href="trade-keep.html">Keep</a>
      <a href="trade-lineup.html">Lineup</a>
      <a href="trade-pitchers.html">Pitchers</a>
      <a href="trade-redraft.html">The Diamond</a>
      <a href="trade-saves.html">Saves</a>
      <a href="trade-svh.html">SV+H</a>
    </p>
    <div id="trade-app" class="trade-app"></div>
    """
    blob = json.dumps(payload, ensure_ascii=False)
    extra = f"<script>window.BK_TRADE = {blob};</script>\n<script src=\"../js/trade.js\"></script>"
    write("bb/" + payload["file"], bb_page(payload["label"], payload["file"], body, extra, depth=1))


def waiver_page(title, path, kicker, note, items, hot=False):
    cards = []
    for x in items:
        cards.append(
            f'<article class="tile waiver{" hot" if hot and x["pri"] <= 10 else ""}">'
            f'<p class="bb-pri">P{x["pri"]}</p>'
            f'<h3>{esc(x["name"])} <span class="pos {esc(x["pos"])}">{esc(x["pos"])}</span> {esc(x["team"])}</h3>'
            f'<p>{esc(x["why"])}</p></article>'
        )
    body = f"""
    <p class="kicker">{esc(kicker)}</p>
    <h1>{esc(title)}</h1>
    <p class="note">{esc(note)}</p>
    <div class="grid">{''.join(cards)}</div>
    """
    write("bb/" + path, bb_page(title, path, body))


def keep_as_roster(keep: list[dict]) -> list[dict]:
    rows = []
    for r in keep:
        rows.append({
            "key": r.get("key") or "",
            "name": r.get("name") or "",
            "slug": slugify(r.get("name") or ""),
            "pos": r.get("pos") or "",
            "team": r.get("team") or "",
            "lists": {"The Keep": r.get("bk")},
        })
    return rows


def bb_news_card(story: dict, prefix: str = "") -> str:
    cat = story.get("category") or "wire"
    label = CATEGORY_LABEL.get(cat, cat.title())
    href = f"{prefix}news/{esc(story['slug'])}.html"
    players = " ".join(
        f'<span class="chip">{esc(p.get("name") or "")}</span>'
        for p in (story.get("players") or [])[:6]
    )
    nsrc = len(story.get("sources") or [])
    kinds = {s.get("kind") for s in story.get("sources") or []}
    bits = [f"{nsrc} source" + ("s" if nsrc != 1 else "")]
    if "x" in kinds:
        bits.append("X")
    if "video" in kinds:
        bits.append("video")
    return (
        f'<a class="news-item tile" href="{href}">'
        f'<div class="news-meta"><span class="kind {esc(cat)}">{esc(label)}</span> '
        f'{esc(news_when(story.get("updated") or story.get("published") or ""))} · {esc(" · ".join(bits))}</div>'
        f'<h3>{esc(story.get("headline") or "Update")}</h3>'
        f'<p>{esc(story.get("blurb") or "")}</p>'
        f'<div class="news-players">{players}</div>'
        f"</a>"
    )


def bb_player_href(player: dict, depth: int) -> str | None:
    slug = player.get("slug") or slugify(player.get("name") or "")
    if not slug:
        return None
    prefix = "../" if depth >= 2 else ""
    return f"{prefix}players/{slug}.html"


def render_bb_news_pages(stories: list[dict]) -> list[str]:
    dest = ROOT / "bb" / "news"
    dest.mkdir(parents=True, exist_ok=True)
    keep = {f"{s['slug']}.html" for s in stories if s.get("slug")}
    for old in dest.glob("*.html"):
        if old.name not in keep:
            old.unlink()

    cards = "".join(bb_news_card(s) for s in stories) or (
        '<p class="note">The baseball wire is warming up. The hourly scrape will fill this board.</p>'
    )
    chips = []
    for k, lab in (
        ("all", "All"),
        ("injury", "Injuries"),
        ("roster", "Roster"),
        ("coach", "Coach"),
        ("trade", "Trades"),
        ("practice", "Practice"),
        ("wire", "Wire"),
    ):
        cls = ' class="active"' if k == "all" else ""
        chips.append(f'<button type="button" data-cat="{esc(k)}"{cls}>{esc(lab)}</button>')
    updated = stories[0].get("updated") if stories else ""
    items_json = json.dumps([
        {
            "slug": s.get("slug"),
            "cat": s.get("category") or "wire",
            "html": bb_news_card(s),
        }
        for s in stories
    ]).replace("<", "\\u003c")
    extra = f"""<script>
    const NEWS = {items_json};
    const box = document.getElementById('news-list');
    function show(cat) {{
      const rows = NEWS.filter(s => cat === 'all' || s.cat === cat);
      box.innerHTML = rows.map(s => s.html).join('') || '<p class="note">No stories in this bucket yet.</p>';
    }}
    document.getElementById('news-filters').addEventListener('click', e => {{
      const b = e.target.closest('button'); if (!b) return;
      document.querySelectorAll('#news-filters button').forEach(x => x.classList.remove('active'));
      b.classList.add('active'); show(b.dataset.cat);
    }});
    </script>"""
    body = f"""
    <p class="kicker">BK News · Baseball · Hourly wire</p>
    <h1>BK News</h1>
    <p class="note">Injuries, IL stints, roster moves, and manager reports pulled from search and X, then clustered into short stories. Click a row for the aggregate summary, the original articles / X posts / video, and links back to every BaseKeep player page named in the tape. The scrape repeats on its own every hour. Football BK News lives on <a href="../news.html">Ball Keep</a>.</p>
    <p class="note">{f"Last cluster {esc(news_when(updated))}." if updated else "Awaiting first successful pull."}</p>
    <div class="filters" id="news-filters">{''.join(chips)}</div>
    <div class="news-list" id="news-list">{cards}</div>
    {faq_html(BB_NEWS_FAQ, heading="How the baseball wire works.")}
    {also_on_desk(BB_ALSO["news.html"])}
    """
    write("bb/news.html", bb_page(
        "BK News", "news.html", body, extra,
        crumbs=breadcrumbs([("BaseKeep", "index.html"), ("BK News", None)]),
        extra_jsonld=[
            breadcrumb_jsonld([
                ("BaseKeep", "https://ballkeep.com/bb/"),
                ("BK News", "https://ballkeep.com/bb/news.html"),
            ]),
            faq_jsonld(BB_NEWS_FAQ),
        ],
    ))

    urls = ["https://ballkeep.com/bb/news.html"]
    for s in stories:
        slug = s.get("slug")
        if not slug:
            continue
        cat = s.get("category") or "wire"
        label = CATEGORY_LABEL.get(cat, cat.title())
        sources = s.get("sources") or []
        groups = [("article", "Articles"), ("x", "X"), ("video", "Video")]
        blocks = []
        for kind, heading in groups:
            rows = [src for src in sources if src.get("kind") == kind]
            if not rows:
                continue
            lis = []
            for src in rows:
                pub = src.get("publisher") or ""
                when = news_when(src.get("published") or "")
                snip = src.get("snippet") or ""
                lis.append(
                    "<li class=\"source-row\">"
                    f'<a href="{esc(src.get("url") or "#")}" rel="noopener noreferrer">{esc(src.get("title") or pub or "Source")}</a>'
                    f'<span class="news-meta">{esc(pub)}{" · " + esc(when) if when else ""}</span>'
                    f'{f"<p class=\"note\">{esc(snip)}</p>" if snip else ""}'
                    "</li>"
                )
            blocks.append(f"<h3>{esc(heading)}</h3><ul class=\"source-list\">{''.join(lis)}</ul>")
        source_html = "".join(blocks) or "<p class=\"note\">Sources attached on the next hourly pass.</p>"
        people = s.get("players") or []
        if people:
            plist = "".join(
                f'<a class="tile" href="{esc(bb_player_href(p, 2) or "#")}"><h3>{esc(p.get("name") or "")}</h3>'
                f'<p class="note">{esc(p.get("pos") or "")} {esc(p.get("team") or "")}</p></a>'
                for p in people
                if bb_player_href(p, 2)
            )
            named = f'<p class="kicker" style="margin-top:22px">Players on this story</p><div class="grid-3">{plist}</div>'
        else:
            named = '<p class="note" style="margin-top:18px">No BaseKeep player page matched this cluster yet.</p>'
        nsrc = len(sources)
        related = related_stories_html(stories, s, lambda st: f"{st['slug']}.html")
        story_body = f"""
    <p class="kicker">BK News · {esc(label)}</p>
    <p class="news-meta">{esc(news_when(s.get("updated") or s.get("published") or ""))} · {nsrc} source{"s" if nsrc != 1 else ""}</p>
    <h1>{esc(s.get("headline") or "Update")}</h1>
    <section class="panel">
      <p class="kicker">Aggregate</p>
      <p>{esc(s.get("summary") or s.get("blurb") or "")}</p>
    </section>
    {named}
    <section class="sources-box panel" style="margin-top:18px">
      <p class="kicker">Tape</p>
      <h3>Links back to the boards</h3>
      {source_html}
    </section>
    {related}
    <p class="note" style="margin-top:18px"><a href="../news.html">All BK News</a> · <a href="../players/index.html">Player pages</a> · <a href="../the-keep.html">The Keep</a></p>
    """
        story_url = f"https://ballkeep.com/bb/news/{slug}.html"
        story_desc = clip(s.get("summary") or s.get("blurb") or s.get("headline") or "BaseKeep baseball story.")
        write(
            f"bb/news/{slug}.html",
            bb_page(
                s.get("headline") or "BK News", f"news/{slug}.html", story_body, depth=2,
                description=story_desc,
                crumbs=breadcrumbs([
                    ("BaseKeep", "../index.html"),
                    ("BK News", "../news.html"),
                    (s.get("headline") or "Update", None),
                ]),
                extra_jsonld=[
                    breadcrumb_jsonld([
                        ("BaseKeep", "https://ballkeep.com/bb/"),
                        ("BK News", "https://ballkeep.com/bb/news.html"),
                        (s.get("headline") or "Update", story_url),
                    ]),
                    article_jsonld(
                        s.get("headline") or "BK News", story_url, story_desc,
                        published=s.get("published") or "",
                        modified=s.get("updated") or "",
                        image="img/bb-logo.jpg",
                        brand="BaseKeep",
                        brand_url="https://ballkeep.com/bb/",
                        section=label,
                    ),
                ],
                og_type="article",
                published=s.get("published"),
                modified=s.get("updated"),
            ),
        )
        urls.append(f"https://ballkeep.com/bb/news/{slug}.html")
    return urls


def write_deep_dynasty_page() -> str:
    """Research page for the Deep Dynasty board.

    We audited candidate sources for a deep dynasty board (hundreds of
    players including prospects and minor leaguers). Five independently
    sourced deep boards are now live on Deep Dynasty and The Keep.
    """
    confirmed_sources = [
        (
            "RotoGraphs Dynasty Model",
            "https://fantasy.fangraphs.com/rotographs-dynasty-rankings/",
            "500 players",
            "August 14, 2026",
            "Yes — includes major leaguers and top minor league prospects",
            "FanGraphs robots.txt: Allow all. Freely accessible.",
            "INCLUDED",
        ),
        (
            "The Dynasty Guru (TDG) — Points",
            "https://thedynastyguru.com/2026/08/10/the-tdg-top-500-for-points-leagues-2026-mid-season-updates/",
            "500 players",
            "August 10, 2026",
            "Yes — includes major leaguers and top prospects",
            "robots.txt behind Cloudflare captcha; article is publicly linked and cited on the site.",
            "INCLUDED",
        ),
        (
            "The Dynasty Guru (TDG) — OBP",
            "https://thedynastyguru.com/2026/08/13/the-tdg-top-500-for-obp-leagues-2026-mid-season-updates/",
            "500 players",
            "August 13, 2026",
            "Yes — OBP-format Top 500 with prospects",
            "Same TDG public article path as Points.",
            "INCLUDED",
        ),
        (
            "FantasyPros Dynasty ECR",
            "https://www.fantasypros.com/mlb/rankings/dynasty-overall.php",
            "591 players",
            "August 26, 2026",
            "Yes — includes top prospects (Jesus Made #46, Leo De Vries #51)",
            "robots.txt: Allow all scrapers.",
            "INCLUDED",
        ),
        (
            "FantraxHQ Dynasty Top 500",
            "https://www.fantraxhq.com/fantasy-baseball-dynasty-rankings/",
            "500 players",
            "September 8, 2026",
            "Yes — full Top 500 with prospects and breakouts",
            "Public FantraxHQ article with a scrapeable HTML table.",
            "INCLUDED",
        ),
        (
            "Harry Knows Ball",
            "https://harryknowsball.com/rankings",
            "592 players",
            "December 2, 2026",
            "Yes — crowd dynasty values with MLB and prospects",
            "Public Next.js rankings page with __NEXT_DATA__ player payload.",
            "INCLUDED",
        ),
    ]
    excluded_sources = [
        (
            "KeepTradeCut Baseball",
            "https://keeptradecut.com/",
            "~1,000+ dynasty values",
            "Unknown",
            "Yes",
            "robots.txt: Allow all",
            "EXCLUDED — baseball-rankings URL returns HTTP 404. KTC does not currently publish a baseball dynasty page at the known URL.",
            "Email ktcsupport@keeptradecut.com to request permission and URL.",
        ),
        (
            "FanGraphs The Board",
            "https://www.fangraphs.com/fantasy/the-board/",
            "Full dynasty board",
            "Ongoing",
            "Yes — includes FV grades for prospects",
            "robots.txt: Allow all",
            "EXCLUDED — URL returns HTTP 404; Cloudflare blocks all automated fetches to fangraphs.com API endpoints.",
            "Could use the FanGraphs live board if FG provides a data API or CSV export.",
        ),
        (
            "Baseball America Top 100",
            "https://www.baseballamerica.com/",
            "~100 prospects",
            "August 5, 2026",
            "Prospects only — no MLB veterans",
            "Paywalled; HTTP 403 for automated fetch",
            "EXCLUDED — Paywalled. Not a full dynasty board (prospects only, not hundreds including veterans).",
            "Purchase a Baseball America subscription and request API access.",
        ),
        (
            "RotoWire Dynasty Top 500",
            "https://www.rotowire.com/baseball/dynasty-rankings.php",
            "~500 players",
            "2026 season",
            "Likely — title says 'Top 500 Prospects'",
            "robots.txt: Allow general crawlers, LLMs policy present",
            "EXCLUDED — Rankings are rendered client-side (JavaScript framework). Static HTML fetch returns 391 KB with no player names in the markup. Structured ranking data is not accessible without a headless browser.",
            "Contact RotoWire at info@rotowire.com to request a data feed.",
        ),
        (
            "MLB Pipeline Top 100",
            "https://www.mlb.com/prospects/2026",
            "~100 prospects",
            "Midseason 2026",
            "Prospects only — no MLB veterans",
            "robots.txt: Disallows /api/; page is 1.5 MB of React bundle",
            "EXCLUDED — Only top ~100 prospects (no veterans), player names in HTML but no structured ranking table accessible without JS rendering.",
            "Official MLB data — contact mlb.com/official-information/contact to request API access.",
        ),
        (
            "Dynasty League Baseball (DLB)",
            "https://www.dynastyleaguebaseball.com/",
            "Unknown — deep (platform for deep leagues)",
            "Ongoing",
            "Yes",
            "robots.txt returns 404 (no file)",
            "EXCLUDED — Site returns 149 bytes with no player data. Likely a login-gated platform.",
            "Contact DLB directly to ask about public rankings or data export.",
        ),
        (
            "Razzball Dynasty Baseball",
            "https://razzball.com/",
            "Unknown",
            "Unknown",
            "Unknown",
            "robots.txt returns empty",
            "EXCLUDED — Automated fetch returns 0 bytes. Content appears to require JavaScript rendering or login.",
            "Contact razzball.com for a data partnership.",
        ),
        (
            "Pitcher List Dynasty",
            "https://www.pitcherlist.com/",
            "Unknown",
            "Unknown",
            "Pitching-focused",
            "Unknown — URL returns 0 bytes",
            "EXCLUDED — Site returns 0 bytes for dynasty rankings URL. Not accessible.",
            "Contact info@pitcherlist.com to ask about data sharing.",
        ),
        (
            "Dynasty Nerds Baseball",
            "https://www.dynastynerds.com/",
            "Unknown",
            "Unknown",
            "Yes",
            "Unknown",
            "EXCLUDED — MLB dynasty rankings URL returns HTTP 404.",
            "Contact dynastynerds.com to verify their MLB rankings URL.",
        ),
        (
            "RotoBaller Dynasty Baseball",
            "https://www.rotoballer.com/",
            "Unknown",
            "Unknown",
            "Unknown",
            "robots.txt: some paths allowed",
            "EXCLUDED — Dynasty baseball URL returns HTTP 404.",
            "Contact RotoBaller via their website.",
        ),
        (
            "Four-Seam Fantasy (Martin Sekulski)",
            "https://msekulskifantasy.substack.com/",
            "600+ (dynasty 600 list)",
            "August 10, 2026",
            "Yes — includes prospects",
            "Substack: no robots.txt restrictions",
            "EXCLUDED — Content is accessible (121 KB) but structured ranking data is locked behind Substack's paywall/rendering. Numbers are not parsed from the article HTML.",
            "Purchase a Four-Seam Fantasy subscription or request the author's permission to re-aggregate.",
        ),
        (
            "Baseball Prospectus PECOTA",
            "https://www.baseballprospectus.com/",
            "Full MLB + prospects",
            "Ongoing",
            "Yes",
            "HTTP 404 for prospect boards URL",
            "EXCLUDED — Paywalled. URL returns 404. PECOTA projections require a BP subscription.",
            "Purchase a Baseball Prospectus subscription or contact them for data licensing.",
        ),
    ]

    rows_confirmed = ""
    for name, url, count, updated, offseason, terms, status in confirmed_sources:
        rows_confirmed += f"""
        <tr class="source-row">
          <td><a href="{esc(url)}" rel="noopener noreferrer nofollow" target="_blank">{esc(name)}</a></td>
          <td>{esc(count)}</td>
          <td>{esc(updated)}</td>
          <td>{esc(offseason)}</td>
          <td>{esc(terms)}</td>
          <td class="status-ok">{esc(status)}</td>
        </tr>"""

    rows_excluded = ""
    for name, url, count, updated, offseason, terms, reason, ask in excluded_sources:
        rows_excluded += f"""
        <tr class="source-row">
          <td><a href="{esc(url)}" rel="noopener noreferrer nofollow" target="_blank">{esc(name)}</a></td>
          <td>{esc(count)}</td>
          <td>{esc(updated)}</td>
          <td>{esc(offseason)}</td>
          <td>{esc(terms)}</td>
          <td>{esc(reason)}</td>
          <td>{esc(ask)}</td>
        </tr>"""

    body = f"""
    <p class="kicker">BaseKeep · Research</p>
    <h1>Deep Dynasty Baseball Board</h1>
    <p class="note">
      A Deep Dynasty baseball board aggregates hundreds of players — major leaguers, top prospects, and minor leaguers — the same way the football boards aggregate expert rankings. We audited candidate sources through December 2026.
      <strong>Result: 6 independently sourced deep dynasty boards are live.</strong> That clears the old five-board publish bar.
    </p>
    <p class="note">
      The 6 confirmed boards power <a href="the-keep.html">The Keep</a> long core and <a href="deep-dynasty.html">Deep Dynasty</a>. Each runs 500–591 players deep, including top prospects.
    </p>

    <h2>Confirmed Usable Sources (6 live)</h2>
    <p>These six boards were fetched, verified, and power The Keep / Deep Dynasty.</p>
    <div class="panel" style="overflow-x:auto">
      <table class="rank-table">
        <thead><tr>
          <th>Source</th><th>Player Count</th><th>Last Updated</th><th>Prospects Included</th><th>Terms / Robots</th><th>Status</th>
        </tr></thead>
        <tbody>{rows_confirmed}</tbody>
      </table>
    </div>

    <h2>Excluded Sources (11 checked)</h2>
    <p>These sources were checked and excluded. The "How to Request" column lists the contact path for each site.</p>
    <div class="panel" style="overflow-x:auto">
      <table class="rank-table">
        <thead><tr>
          <th>Source</th><th>Est. Player Count</th><th>Last Updated</th><th>Prospects</th><th>Terms</th><th>Why Excluded</th><th>How to Request</th>
        </tr></thead>
        <tbody>{rows_excluded}</tbody>
      </table>
    </div>

    <h2>What Would Unlock This Board</h2>
    <p>The highest-value additions would be:</p>
    <ul>
      <li><strong>KeepTradeCut Baseball</strong> — KTC is the gold standard for dynasty trade values in NFL and has deep basketball; a baseball equivalent with 1,000+ players would immediately count as a primary source.</li>
      <li><strong>FanGraphs The Board / Steamer</strong> — FG publishes both FV grades and Steamer/ZiPS projections for the full minor league pipeline. A public CSV API would add 1–2 boards instantly.</li>
      <li><strong>RotoWire Dynasty Top 500</strong> — RotoWire titles their page "Top 500 Prospects" which suggests full pipeline coverage, but the data requires JavaScript rendering. A static endpoint or data license would add this.</li>
      <li><strong>Four-Seam Fantasy (Martin Sekulski)</strong> — The Dynasty 600 list is exactly the right depth. Requesting the author's permission to scrape and attribute the rankings is likely the easiest path to a 4th board.</li>
      <li><strong>Dynasty League Baseball</strong> — If DLB publishes a public rankings page, it would add a platform-native deep dynasty signal.</li>
    </ul>

    <p class="note" style="margin-top:24px">
      The live board uses the 5 confirmed deep lists. Open <a href="deep-dynasty.html">Deep Dynasty</a> for the ranked tape.
    </p>
    """

    return bb_board_page(
        "Deep Dynasty Baseball Board - Source Research",
        "deep-dynasty-research.html",
        body,
    )


def write_baseball_site():
    u = load_universe()
    keep, lineup, pitchers = u["keep"], u["lineup"], u["pitchers"]
    saves, svh, redraft = u["saves"], u["svh"], u["redraft"]
    picks = [{"id": slugify(p["name"]), **p} for p in u["picks"]]
    media = load_bb_media()
    for r in keep + lineup + pitchers + redraft:
        if r.get("age") in (None, "") and media.get(r.get("key") or ""):
            r["age"] = media[r["key"]].get("age") or ""
    roster = keep_as_roster(keep)
    stories = rematch_stories(load_news_stories("baseball"), build_player_index(roster))
    news_by_player = defaultdict(list)
    for story in stories:
        for pl in story.get("players") or []:
            key = pl.get("key")
            if key:
                news_by_player[key].append(story)

    latest_news = stories[:10]
    extra_news = ""
    if latest_news:
        extra_news = (
            '<div class="news-list">'
            + "".join(bb_news_card(s) for s in latest_news)
            + "</div>"
            '<p class="note" style="margin-top:12px"><a href="news.html">All BK News</a></p>'
        )
    keep_n = 3
    deep = load_deepbase_boards()
    home = f"""
    {sr_h1("Fantasy Baseball Dynasty Rankings")}
    {slim_banner("BaseKeep", UPDATED, "../img/bb-logo.jpg", "BaseKeep logo", "Dynasty baseball")}
    {outbound_pills("bb")}
    <p class="note"><a href="players/index.html">My Team · Player files</a></p>
    <section class="home-snapshot" aria-label="Top of the boards">
      <article class="home-snap keep">
        <header class="home-snap-head">
          <p class="kicker">The Keep</p>
          <h2>Overall dynasty</h2>
          <p>Top 10 · {keep_n} boards · {UPDATED}</p>
          <a class="home-snap-link" href="the-keep.html">Full board</a>
        </header>
        {home_rank_preview(keep, media, 10)}
      </article>
      <article class="home-snap board">
        <header class="home-snap-head">
          <p class="kicker">The Diamond</p>
          <h2>Redraft ranking</h2>
          <p>Top 10 · this year only</p>
          <a class="home-snap-link" href="the-diamond.html">Full board</a>
        </header>
        {home_rank_preview(redraft, media, 10)}
      </article>
    </section>
    <section class="home-snapshot deepbase-grid" aria-label="DeepBase boards">
      {"".join(
        f'<article><a class="tile deepbase-card" href="{esc(p["file"])}">'
        f'<p class="kicker">{esc(p["kicker"])}</p>'
        f'<h3>{esc(p["title"])}</h3>'
        f'<p>{esc(p["blurb"])}</p>'
        f'<p class="deepbase-count"><strong>{p["count"]}</strong> players</p>'
        f"</a></article>"
        for p in deep["pages"]
      )}
    </section>
    <section class="desk-block tape home-wire">
      <p class="kicker">News</p>
      <h2>The wire.</h2>
      {extra_news or '<p class="note">News lands when published.</p>'}
    </section>
    <p class="note"><a href="more.html">More of the site</a></p>
    {room_dot_html()}
    """
    write("bb/index.html", bb_page(
        "Home", "index.html", home,
        extra_jsonld=[website_jsonld("BaseKeep", "https://ballkeep.com/bb/"), faq_jsonld(BB_HOME_FAQ)],
        body_class="home",
    ))
    snake, snake_pool = snake_board_from_universe(u)
    write("bb/n.html", bb_page(
        ".",
        "n.html",
        room_body(snake, snake_pool),
        extra_js='<script src="../js/bb-snake.js?v=98" defer></script>',
        robots="noindex, nofollow",
        doc_title="BaseKeep",
        description="BaseKeep",
        body_class="room",
        canonical="https://ballkeep.com/bb/",
    ))
    more = f"""
    <p class="kicker">The rest of the site</p>
    <h1>More</h1>
    <p class="note">Everything that used to sit on Home.</p>
    {desk_block("lists", "More ranks", "Lineup, arms, and the Farm.", "Hitters, pitchers, prospects, and the bullpen.", [
        ("the-lineup.html", "The Lineup", "Hitters only."),
        ("pitchers.html", "BK's Pitchers", "Top 150 arms."),
        ("the-farm.html", "The Farm", "Top 100 prospects. Arrival and path."),
        ("bullpen.html", "Bullpen - Saves", "Top 100 relievers."),
        ("bullpen-holds.html", "Bullpen - SV+H", "Holds counted."),
    ])}
    {desk_block("tools", "Tools", "Calculators and files.", "Price a deal or open a player file.", [
        ("trade.html", "Trade Calculators", "Keep, Lineup, Pitchers, The Diamond."),
        ("players/index.html", "Player Files", "The full Keep tape."),
        ("deep-dynasty.html", "Deep Dynasty", "Full tape, majors and farm."),
        ("deep-farm.html", "Deep Farm", "Prospects past the top 100."),
        ("majors.html", "Majors", "Big-league dynasty only."),
        ("lineups.html", "Lineups", "Everyday bats."),
        ("deep-dynasty-research.html", "Deep Dynasty research", "Source audit."),
        ("../deepbase/index.html", "DeepBase", "The four deep boards."),
    ])}
    {desk_block("tape", "Tape", "News and The X.", "Memes and the wire.", [
        ("the-x.html", "The X", "MLB memes. Pictures on the card."),
        ("news.html", "BK News", "IL, roster, managers."),
    ])}
    <ul class="home-proof">
      <li><strong>{keep_n}</strong><span>dynasty boards</span></li>
      <li><strong>400</strong><span>Keep names</span></li>
      <li><strong>100</strong><span>Farm names</span></li>
      <li><strong>Hourly</strong><span>BK News</span></li>
    </ul>
    <section class="home-method" aria-label="How BaseKeep ranks">
      <p class="kicker">Method</p>
      <h2>How the ranks are built.</h2>
      <ol class="home-steps">
        <li><strong>Every board that ranked the name votes.</strong> Two of them go 500 names deep.</li>
        <li><strong>Rank 1 is 12,000 BK Value.</strong> Same curve as football. Fair is within 8%.</li>
      </ol>
    </section>
    <section class="home-network" aria-label="Other sports">
      <p class="kicker">The other boards</p>
      <h2>Same curve, separate palettes.</h2>
      <p class="note">Football, basketball, and the Premier League use the same rank-to-value idea. Baseball stays here.</p>
      <div class="home-network-grid">
        <a class="home-net fb" href="../index.html"><span>Ball Keep</span><span>Superflex dynasty. The Keep and The Board.</span></a>
        <a class="home-net bk" href="../bk/index.html"><span>BasketKeep</span><span>Dynasty basketball. The Keep and The Board.</span></a>
        <a class="home-net pl" href="../pl/index.html"><span>PitchKeep</span><span>Premier League. The Premier and The Pitch.</span></a>
      </div>
    </section>
    {faq_html(BB_HOME_FAQ, heading="How BaseKeep works.")}
    """
    write("bb/more.html", bb_page("More", "more.html", more))

    flt, js = filter_js(["HIT", "SP", "RP", "UT", "C", "SS", "OF", "1B", "2B", "3B"])
    keep_body = f"""
    <p class="kicker">Keystone · Overall Dynasty</p>
    <h1>The Keep</h1>
    <p class="note">{len(keep)} names, rebuilt {UPDATED}. Super Aggregate of the 6 independently sourced long boards (RotoGraphs, TDG Points, TDG OBP, FantasyPros Dynasty ECR, FantraxHQ Dynasty, Harry Knows Ball) versus every other board that ranked the name. Harry Knows Ball ELO values plus age give extra weight to young, highly valued names. BK Value uses the same decaying curve as football (12,000 at 1.01).</p>
    {rank_search_bar(flt)}
    <div class="panel">{rank_table(keep, ["RG", "TDG", "Avg", "# Boards", "BK Value"], val_cell, media=media, faces=True, show_age=True)}</div>
    {value_bars(keep, 12, "#1f6b3a", "Keep value graph")}
    {sources_panel()}
    {faq_html(BB_KEEP_FAQ, heading="How The Keep is built.")}
    """
    write("bb/the-keep.html", bb_board_page(
        "The Keep", "the-keep.html", keep_body, js,
        extra_jsonld=[
            rank_list_jsonld(
                "The Keep 2026 Dynasty Baseball Rankings",
                "https://ballkeep.com/bb/the-keep.html",
                keep,
                lambda r: f"https://ballkeep.com/bb/players/{slugify(r['name'])}.html",
                description="Dynasty baseball full ranked tape from 6 independently sourced boards.",
            ),
            faq_jsonld(BB_KEEP_FAQ),
        ],
    ))

    lu_body = f"""
    {page_label("BaseKeep", "The Lineup", "Hitters only")}
    <p class="note">Every hitter we could pin to a dynasty board, re-ranked among bats only. Ohtani lives here as a DH. Pitchers have their own building.</p>
    {rank_search_bar()}
    <div class="panel">{rank_table(lineup, ["RG", "TDG", "Avg", "# Boards", "BK Value"], val_cell, media=media, faces=True, show_age=True)}</div>
    {value_bars(lineup, 12, "#1f6b3a", "Lineup value graph")}
    {sources_panel()}
    """
    write("bb/the-lineup.html", bb_board_page("The Lineup", "the-lineup.html", lu_body))

    pit_body = f"""
    {page_label("BaseKeep", "BK's Pitchers", "Dynasty arms")}
    <p class="note">Top 150 overall dynasty pitchers. Starting pitchers plus the two-way unicorn. Relievers who crack the overall pitcher board sneak in; the full bullpen lives next door.</p>
    {rank_search_bar()}
    <div class="panel">{rank_table(pitchers, ["RG", "TDG", "Avg", "# Boards", "BK Value"], val_cell, media=media, faces=True, show_age=True)}</div>
    {value_bars(pitchers, 12, "#1f6b3a", "Pitcher value graph")}
    {sources_panel()}
    """
    write("bb/pitchers.html", bb_board_page("BK's Pitchers", "pitchers.html", pit_body))

    sv_body = f"""
    {page_label("BaseKeep", "BK's Bullpen - Saves", "Relief · Saves")}
    <p class="note">Top 100 relief pitchers for traditional saves leagues. Chart mix: FantasyPros closer report (Aug 20), ESPN reliever depth chart, and RPs who survive the overall Keep. Bryan Baker has the MLB lead. Diaz is leaking. Scott is the add.</p>
    {rank_search_bar()}
    <div class="panel">{rank_table(saves, ["BK Value"], lambda r: f'<td class="c-val val">{int(r["value"]):,}</td>')}</div>
    {value_bars(saves, 12, "#1f6b3a", "Saves value graph")}
    {sources_panel(BB_BULLPEN_SOURCES)}
    """
    write("bb/bullpen.html", bb_board_page("Bullpen Saves", "bullpen.html", sv_body))

    svh_body = f"""
    {page_label("BaseKeep", "BK's Bullpen - SV+H", "Relief · Saves + Holds")}
    <p class="note">Same bullpen, different sport. FantasyPros Week 21 SV+H board (Baker / Miller / Varland) plus setup men the ESPN chart actually uses. If your league counts holds, this is the page. The saves board is next door.</p>
    {rank_search_bar()}
    <div class="panel">{rank_table(svh, ["BK Value"], lambda r: f'<td class="c-val val">{int(r["value"]):,}</td>')}</div>
    {value_bars(svh, 12, "#1f6b3a", "SV+H value graph")}
    {sources_panel(BB_BULLPEN_SOURCES)}
    """
    write("bb/bullpen-holds.html", bb_board_page("Bullpen SV+H", "bullpen-holds.html", svh_body))

    rd_flt, rd_js = filter_js(["HIT", "SP", "RP", "UT"])
    rd_body = f"""
    <p class="kicker">Redraft ranking · this year</p>
    <h1>The Diamond</h1>
    <p class="note">This is the redraft list. One-year baseball, {len(redraft)} names. Use this board for 2026 rest-of-season and redraft startups.</p>
    {rank_search_bar(rd_flt)}
    <div class="panel">{rank_table(redraft, ["Adj.", "BK Value"], lambda r: f'<td class="src-col">{r["avg"]}</td><td class="c-val val">{int(r["value"]):,}</td>', media=media, faces=True, show_age=True)}</div>
    {value_bars(redraft, 12, "#1f6b3a", "The Diamond value graph")}
    {sources_panel()}
    """
    write("bb/the-diamond.html", bb_board_page("The Diamond", "the-diamond.html", rd_body, rd_js))

    farm = load_farm()
    for r in farm:
        med = media.get(r.get("key") or "") or {}
        if r.get("age") in (None, "") and med.get("age"):
            r["age"] = med.get("age")
    farm_flt, farm_js = filter_js(["HIT", "SP", "SS", "OF", "C", "1B", "2B", "3B"])
    farm_body = f"""
    <p class="kicker">Prospects · top 100</p>
    <h1>The Farm</h1>
    <p class="note">Top 100 names still on a prospect clock: minor-league or MLB rookies with 142 career games or fewer. Mean of MLB Pipeline, Baseball America, ESPN Kiley McDaniel, Sports Illustrated, and FanGraphs. Every row has a photo, an estimated arrival year, and the best path to playtime.</p>
    {rank_search_bar(farm_flt)}
    <div class="panel">{rank_table(farm, ["Level", "MLB G", "Arrival", "Path", "Pipeline", "Boards", "BK Value"], farm_extra, media=media, faces=True, show_age=True)}</div>
    {value_bars(farm, 12, "#1f6b3a", "Farm value graph")}
    {sources_panel(FARM_SOURCES, heading="Prospect boards in this aggregate", note="Five public prospect lists, midseason / August 2026. Eligibility is 142 MLB games or fewer.")}
    {faq_html(BB_FARM_FAQ, heading="How The Farm is built.")}
    """
    write("bb/the-farm.html", bb_board_page(
        "The Farm", "the-farm.html", farm_body, farm_js,
        extra_jsonld=[
            rank_list_jsonld(
                "The Farm 2026 Top 100 MLB Prospects",
                "https://ballkeep.com/bb/the-farm.html",
                farm,
                lambda r: f"https://ballkeep.com/bb/players/{slugify(r['name'])}.html",
                description="Top 100 MLB prospects from Pipeline, Baseball America, ESPN, SI, and FanGraphs.",
            ),
            faq_jsonld(BB_FARM_FAQ),
        ],
    ))
    write("bb/redraft.html", bb_page(
        "The Diamond",
        "redraft.html",
        '<p class="kicker">Moved</p><h1>The Diamond</h1>'
        '<p class="note">The redraft ranking now lives on <a href="the-diamond.html">The Diamond</a>.</p>'
        '<p><a class="cta" href="the-diamond.html">The Diamond · Redraft</a></p>',
        robots="noindex, follow",
        canonical="https://ballkeep.com/bb/the-diamond.html",
    ))

    write("bb/deep-dynasty-research.html", write_deep_dynasty_page())
    flt_deep, js_deep = filter_js(["HIT", "SP", "RP", "UT", "C", "SS", "OF", "1B", "2B", "3B"])
    for page in deep["pages"]:
        if page["id"] == "lineups":
            body = lineup_body(deep.get("lineup_blocks") or page["rows"], home_href="index.html", brand="BaseKeep")
            extra = ""
        else:
            farmish = page["id"] == "deep-farm"
            table = rank_table(
                page["rows"],
                FARM_HEADERS if farmish else DEEP_HEADERS,
                farm_cell if farmish else deep_cell,
                media=None,
                faces=False,
                show_age=True,
                show_all=True,
            )
            body = board_body(page, table, home_href="index.html", brand="BaseKeep")
            extra = js_deep
        write(f"bb/{page['file']}", bb_board_page(
            page["title"],
            page["file"],
            body,
            extra,
            extra_jsonld=[faq_jsonld(DEEPBASE_FAQ)],
        ))
    db_urls = write_deepbase_copy(
        deep,
        rank_table,
        f'<script src="../js/board.js?v={CHROME_VER}" defer></script>',
    )
    modes = [
        trade_payload("Dynasty Overall", "trade-keep.html", "Uses The Keep overall ranks.", keep, picks),
        trade_payload("Dynasty Lineup", "trade-lineup.html", "Hitters only, The Lineup ranks.", lineup, picks),
        trade_payload("Dynasty Pitchers", "trade-pitchers.html", "BK's Pitchers ranks. Ohtani is here.", pitchers, picks),
        trade_payload("The Diamond", "trade-redraft.html", "The Diamond redraft ranking. This year only. No future picks.", redraft, []),
        trade_payload("Bullpen Saves", "trade-saves.html", "Saves-only RP board.", saves, []),
        trade_payload("Bullpen SV+H", "trade-svh.html", "Saves plus holds.", svh, []),
    ]
    for m in modes:
        write_trade(m)
    hub_tiles = [(m["file"], m["label"], m["blurb"]) for m in modes]
    trade_hub = f"""
    <p class="kicker">Trade Calculators</p>
    <h1>Six Calculators, One Curve</h1>
    <p class="note">Rank becomes BK Value the same way it does on the football boards. Rank 1 is 12,000. Fair is within 8%. Dynasty calcs include 2027/2028 pick chips mapped to equivalent ranks.</p>
    <div class="grid">{''.join(f'<a class="tile" href="{h}"><h3>{esc(t)}</h3><p>{esc(p)}</p></a>' for h,t,p in hub_tiles)}</div>
    {faq_html(BB_TRADE_FAQ, heading="How BK Value prices a baseball trade.")}
    """
    write("bb/trade.html", bb_board_page(
        "Trade Calculators", "trade.html", trade_hub,
        extra_jsonld=[faq_jsonld(BB_TRADE_FAQ)],
    ))

    player_urls, player_files = write_player_pages(keep, lineup, pitchers, redraft, news_by_player, saves, svh, farm)
    news_urls = render_bb_news_pages(stories)
    x_body = f"""
    <p class="kicker">Fun tape · not news</p>
    <h1>The X</h1>
    <p class="note">MLB memes and shitposts pulled from X. Pictures when the wire carries them.</p>
    {x_cards("baseball", 1, esc)}
    <p class="note" style="margin-top:16px"><a href="../the-x.html">Football The X</a> · <a href="../pl/the-x.html">PitchKeep The X</a></p>
    """
    write("bb/the-x.html", bb_board_page("The X", "the-x.html", x_body))
    (ROOT / "data/bb-keep.json").write_text(json.dumps({
        "updated": UPDATED,
        "keep": keep,
        "lineup": lineup,
        "pitchers": pitchers,
        "saves": saves,
        "svh": svh,
        "redraft": redraft,
        "farm": farm,
    }, indent=2, default=str))
    return {
        "keep": keep,
        "lineup": lineup,
        "pitchers": pitchers,
        "saves": saves,
        "svh": svh,
        "redraft": redraft,
        "farm": farm,
        "picks": picks,
        "files": player_files,
        "dynasty_waivers": DYNASTY_WAIVERS,
        "redraft_waivers": REDRAFT_WAIVERS,
        "source_names": [name for name, _u, _n in BB_SOURCES],
        "news": stories,
        "urls": ["https://ballkeep.com/bb/"] + [
            "https://ballkeep.com/bb/" + p
            for p in [
                "the-keep.html", "news.html", "the-x.html", "more.html",
                "deep-dynasty.html", "deep-farm.html", "majors.html", "lineups.html",
                "deep-dynasty-research.html",
                "the-lineup.html", "pitchers.html", "bullpen.html",
                "bullpen-holds.html", "the-diamond.html", "the-farm.html", "trade.html",
                "trade-keep.html", "trade-lineup.html", "trade-pitchers.html",
                "trade-redraft.html", "trade-saves.html", "trade-svh.html",
                "players/",
            ]
        ] + news_urls + player_urls + db_urls,
        "n_keep": len(keep),
        "n_players": len(keep),
        "n_saves": len(saves),
        "n_svh": len(svh),
        "n_lineup": len(lineup),
        "n_pitchers": len(pitchers),
        "n_farm": len(farm),
        "n_news": max(0, len(news_urls) - 1),
    }
