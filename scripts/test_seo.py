#!/usr/bin/env python3
"""SEO helper checks - related links, breadcrumbs, titles, sitemap."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from seo import (  # noqa: E402
    also_on_desk,
    article_jsonld,
    breadcrumb_jsonld,
    breadcrumbs,
    branded,
    clip,
    face_alt,
    faq_html,
    faq_jsonld,
    flatten_nav_groups,
    footer_nav,
    grouped_nav,
    head_tags,
    item_list_jsonld,
    news_sitemap_xml,
    related_players_html,
    related_stories_html,
    robots_txt,
    rss_xml,
    rank_search_bar,
    rank_search_key,
    draft_check_js,
    matchup_copy_js,
    strip_em,
    sitemap_xml,
    video_jsonld,
    website_jsonld,
    clip_meta,
    howto_jsonld,
    hub_search_bar,
    hub_search_js,
    llms_txt,
    rank_card,
    sr_h1,
)


def test_branded_titles():
    assert branded("The Keep", "Ball Keep") == "The Keep | Ball Keep"
    assert branded("Home", "Ball Keep") != "Home"
    assert "Untitled" not in branded("The Keep 2026 Superflex Dynasty Rankings (Top 400)", "Ball Keep")


def test_face_alt():
    assert face_alt("Zay Flowers") == "Zay Flowers headshot"
    assert face_alt("") == "Player headshot"


def test_related_players():
    rows = [
        {"key": "a", "name": "A", "pos": "WR", "team": "BAL", "bk": 1},
        {"key": "b", "name": "B", "pos": "RB", "team": "KC", "bk": 2},
        {"key": "c", "name": "C", "pos": "TE", "team": "SF", "bk": 3},
        {"key": "d", "name": "D", "pos": "WR", "team": "CIN", "bk": 4},
        {"key": "e", "name": "E", "pos": "QB", "team": "BAL", "bk": 40},
    ]
    html = related_players_html(rows, rows[0], lambda r: f"{r['key']}.html")
    assert "related-players" in html
    assert "b.html" in html
    assert "Same club" in html
    assert "e.html" in html
    assert "Same position" in html
    assert "d.html" in html
    assert "a.html" not in html


def test_related_stories():
    stories = [
        {"slug": "one", "headline": "Chase injury", "category": "injury", "players": [{"key": "chase"}], "updated": "2026-08-26"},
        {"slug": "two", "headline": "Chase practice", "category": "practice", "players": [{"key": "chase"}], "updated": "2026-08-27"},
        {"slug": "three", "headline": "Unrelated", "category": "wire", "players": [{"key": "other"}], "updated": "2026-08-25"},
    ]
    html = related_stories_html(stories, stories[0], lambda s: f"{s['slug']}.html")
    assert "two.html" in html
    assert "one.html" not in html
    assert "Chase practice" in html


def test_football_nav_skips_rotating_news():
    from pathlib import Path
    from build_site import is_football_nav_target
    assert is_football_nav_target(Path("board.html"))
    assert is_football_nav_target(Path("news.html"))
    assert is_football_nav_target(Path("players/jahmyr-gibbs.html"))
    assert not is_football_nav_target(Path("news/some-story.html"))
    assert not is_football_nav_target(Path("bb/news.html"))
    assert not is_football_nav_target(Path("bb/the-keep.html"))
    assert not is_football_nav_target(Path("bk/news/nba-story.html"))
    assert not is_football_nav_target(Path("pl/news/pl-story.html"))


def test_grouped_nav_sections():
    groups = [
        ("leads", "Boards", [("index.html", "Home"), ("the-keep.html", "The Keep")]),
        ("week", "Week 1", [("weekly.html", "Weekly"), ("waiver.html", "Week 1 Waivers")]),
        ("empty", "Skip", []),
    ]
    html = grouped_nav(
        groups,
        lambda href: href,
        lambda href: href == "weekly.html",
        nav_class="site-nav",
        aria_label="Ball Keep",
    )
    assert 'class="site-nav"' in html
    assert 'aria-label="Ball Keep"' in html
    assert 'class="nav-group nav-leads"' in html
    assert 'class="nav-group nav-week is-here"' in html
    assert "nav-empty" not in html
    assert 'aria-current="page">Weekly</a>' in html
    assert ">Home</a>" in html
    assert "Skip" not in html
    flat = flatten_nav_groups(groups)
    assert flat[0] == ("index.html", "Home")
    assert ("weekly.html", "Weekly") in flat
    foot = grouped_nav(
        groups,
        lambda href: href,
        lambda href: href == "weekly.html",
        skip_home=True,
        skip_current=True,
        nav_class="footer-nav site-nav",
        aria_label="On this board",
    )
    assert "Home" not in foot
    assert "Weekly</a>" not in foot
    assert "Week 1 Waivers" in foot
    assert "The Keep" in foot


def test_football_nav_keeps_every_link():
    from build_site import NAV, NAV_GROUPS, fb_header_nav, fb_footer_nav
    from nfl_week import week_href, week_label
    w = week_label()
    assert [lab for _h, lab in NAV] == [
        "Home", "Keep · Dynasty SF", "Board · Redraft PPR",
        "Classic · Half-PPR", "Redraft Superflex",
        "The D", "ROS Defenses", "Kickers", "The Fence",
        "Weekly", f"{w} DST", f"{w} K", f"{w} Predictions", "Waivers", "Injuries",
        "Trade", "The Handcuff", "ADP", "Method",
        "My Team",
        "More", "BaseKeep", "BasketKeep", "PitchKeep", "DeepBase",
    ]
    assert week_href("dst") == "week-dst.html"
    keys = [k for k, _lab, _items in NAV_GROUPS]
    assert keys == ["rankings", "week", "tools", "mine", "more"]
    header = fb_header_nav("weekly.html", 0)
    assert 'href="/">Home</a>' in header
    assert 'aria-current="page">Weekly</a>' in header
    assert 'class="nav-group nav-week is-here"' in header
    assert "head-search" in header
    assert "theme-toggle" in header
    assert "../" not in header
    assert 'class="nav-drawer"' in header
    assert header.count("nav-drawer") == 1
    assert "<summary>Menu</summary>" in header
    assert 'class="site-nav nav-wide"' in header
    assert header.count("nav-wide") == 1
    assert header.count('href="the-keep.html"') == 1
    assert 'class="nav-sub"' in header
    assert "Season projections" in header
    assert "Rest of season" in header
    assert 'href="ros-defenses.html"' in header
    arts = fb_header_nav("the-long-game.html", 0)
    assert "More" in arts
    nested = fb_header_nav("players/zay-flowers.html", 1)
    assert 'href="../the-keep.html"' in nested
    assert 'action="index.html"' in nested or "Search players" in nested
    foot = fb_footer_nav("the-keep.html", 0)
    assert "Home" not in foot
    assert "Keep · Dynasty SF</a>" not in foot
    assert "Board · Redraft PPR" in foot


def test_breadcrumbs_and_footer():
    html = breadcrumbs([("Ball Keep", "index.html"), ("Players", "players/index.html"), ("Zay Flowers", None)])
    assert "crumbs" in html
    assert 'href="index.html"' in html
    assert "Zay Flowers" in html
    ld = breadcrumb_jsonld([
        ("Ball Keep", "https://ballkeep.com/"),
        ("Players", "https://ballkeep.com/players/"),
    ])
    assert ld["@type"] == "BreadcrumbList"
    nav = footer_nav([("index.html", "Home"), ("the-keep.html", "The Keep")], "index.html")
    assert "The Keep" in nav
    assert "Home" not in nav


def test_also_on_desk_and_sitemap():
    html = also_on_desk([("board.html", "The Board", "Redraft PPR.")])
    assert "board.html" in html
    assert "Also on this board" in html
    assert "this desk" not in html
    assert strip_em("The Board \u2014 2026") == "The Board - 2026"
    assert strip_em("40\u201380 names") == "40-80 names"
    assert strip_em("Keep &mdash; Board") == "Keep - Board"
    assert strip_em("Keep &ndash; Board") == "Keep - Board"
    xml = sitemap_xml(["https://ballkeep.com/", "https://ballkeep.com/the-keep.html"], "2026-08-27")
    assert "<lastmod>2026-08-27</lastmod>" in xml
    assert xml.count("<url>") == 2


def test_article_schema():
    obj = article_jsonld("Chase injured", "https://ballkeep.com/news/x.html", "Summary here", published="2026-08-26", section="Injury")
    assert obj["@type"] == "NewsArticle"
    assert obj["datePublished"] == "2026-08-26"
    assert obj["inLanguage"] == "en-US"
    assert obj["isAccessibleForFree"] is True
    assert obj["articleSection"] == "Injury"
    assert obj["publisher"]["logo"]["url"] == "https://ballkeep.com/img/logo.jpg"


def test_google_head_tags():
    html = head_tags(
        title="The Keep",
        description="Superflex dynasty top 400.",
        canonical="https://ballkeep.com/the-keep.html",
        image="img/logo.jpg",
        brand="Ball Keep",
    )
    assert "max-image-preview:large" in html
    assert 'name="googlebot"' in html
    assert 'property="og:locale"' in html
    assert "fonts.googleapis.com" in html
    assert "application/rss+xml" in html
    assert "https://ballkeep.com/feed.xml" in html
    assert "img/logo.jpg" in html
    assert "ca-pub-1074015774205047" in html
    assert "pagead2.googlesyndication.com" in html
    assert "adsbygoogle.js" in html
    from seo import ads_txt, ADSENSE_CLIENT
    assert ADSENSE_CLIENT == "ca-pub-1074015774205047"
    assert ads_txt().startswith("google.com, pub-1074015774205047, DIRECT,")


def test_item_list_faq_video():
    ld = item_list_jsonld("The Keep", "https://ballkeep.com/the-keep.html", [
        ("Josh Allen", "https://ballkeep.com/players/josh-allen.html"),
        ("Drake Maye", "https://ballkeep.com/players/drake-maye.html"),
        ("Bijan Robinson", "https://ballkeep.com/players/bijan-robinson.html"),
    ])
    assert ld["@type"] == "ItemList"
    assert ld["numberOfItems"] == 3
    faq = faq_jsonld([("What is BK Value?", "Rank 1 is 12,000."), ("What is fair?", "Within 8%.")])
    assert faq["@type"] == "FAQPage"
    html = faq_html([("What is BK Value?", "Rank 1 is 12,000.")])
    assert "<details>" in html
    vid = video_jsonld("Josh Allen highlights", "2kwY6ve5E88")
    assert vid["@type"] == "VideoObject"
    assert "2kwY6ve5E88" in vid["embedUrl"]


def test_news_sitemap_rss_robots():
    xml = news_sitemap_xml([{
        "loc": "https://ballkeep.com/news/chase.html",
        "title": "Chase injured",
        "date": "2026-08-26T13:21:21Z",
        "publication": "Ball Keep",
    }])
    assert "xmlns:news=" in xml
    assert "Chase injured" in xml
    rss = rss_xml(
        title="BK News",
        link="https://ballkeep.com/news.html",
        description="Hourly wire",
        items=[{"title": "Chase", "link": "https://ballkeep.com/news/chase.html", "description": "Knee", "date": "2026-08-26T13:21:21Z"}],
        self_url="https://ballkeep.com/feed.xml",
    )
    assert "<rss version=" in rss
    assert "Chase" in rss
    bots = robots_txt(["https://ballkeep.com/sitemap.xml", "https://ballkeep.com/sitemap-news.xml"])
    assert "Googlebot" in bots
    assert "sitemap-news.xml" in bots


def test_sitemap_images_and_website():
    xml = sitemap_xml([
        "https://ballkeep.com/",
        {"loc": "https://ballkeep.com/players/josh-allen.html", "image": "https://ballkeep.com/img/players/josh-allen.png", "image_title": "Josh Allen"},
        {"loc": "https://ballkeep.com/news/chase.html", "lastmod": "2026-09-10"},
    ], "2026-08-27")
    assert "xmlns:image=" in xml
    assert "josh-allen.png" in xml
    assert "<lastmod>2026-09-10</lastmod>" in xml
    site = website_jsonld("Ball Keep")
    assert site["@type"] == "WebSite"
    assert site["url"] == "https://ballkeep.com"
    assert site["potentialAction"]["@type"] == "SearchAction"


def test_clip():
    assert len(clip("word " * 80, 168)) <= 168


def test_clip_meta_no_ellipsis():
    short = clip_meta("Short description.")
    assert short == "Short description."
    long = clip_meta("The Board is Ball Keep's redraft PPR Super Aggregate. Full-PPR, 1QB, 200 skill players. 50% Yates, FantasyPros ECR, and Karabell, 50% every other board that ranked the name. Kickers and DST omitted.")
    assert "…" not in long
    assert len(long) <= 155
    assert long.endswith(".") or " " in long


def test_searchaction_and_schema():
    site = website_jsonld("Ball Keep")
    assert site["potentialAction"]["@type"] == "SearchAction"
    assert "{search_term_string}" in site["potentialAction"]["target"]["urlTemplate"]
    html = head_tags(
        title="The Keep",
        description="Superflex dynasty top 400.",
        canonical="https://ballkeep.com/the-keep.html",
        image="img/logo.jpg",
        brand="Ball Keep",
        schema_type="CollectionPage",
    )
    assert "CollectionPage" in html
    assert "twitter:image:alt" in html
    assert "sameAs" in html
    howto = howto_jsonld(
        "How to price a trade",
        "Add both sides.",
        [("Pick a board", "Choose Superflex or PPR."), ("Add both sides", "Rank becomes BK Value.")],
        url="https://ballkeep.com/trade.html",
    )
    assert howto["@type"] == "HowTo"
    assert len(howto["step"]) == 2
    txt = llms_txt()
    assert "https://ballkeep.com/the-keep.html" in txt
    assert "https://ballkeep.com/best-ball.html" in txt
    assert "https://ballkeep.com/the-method.html" in txt
    assert "https://ballkeep.com/articles.html" in txt
    assert "https://ballkeep.com/the-long-game.html" in txt
    assert "https://ballkeep.com/two-clocks.html" in txt
    assert "https://ballkeep.com/the-split.html" not in txt
    assert "https://ballkeep.com/the-handcuff.html" in txt
    assert "https://ballkeep.com/next-chair.html" not in txt
    assert "https://ballkeep.com/the-inheritance.html" not in txt
    assert "https://ballkeep.com/week2-tape.html" in txt
    assert "https://ballkeep.com/week2-ledger.html" in txt
    assert "https://ballkeep.com/week6-matchups.html" in txt
    assert "https://ballkeep.com/bb/" in txt
    card = rank_card("The Keep", 4, 9769, "../the-keep.html")
    assert 'href="../the-keep.html"' in card
    assert "class=\"rank-card\"" in card
    assert sr_h1("Fantasy Football Superflex Dynasty Rankings").startswith('<h1 class="sr-only">')
    bar = hub_search_bar()
    assert "hub-search-input" in bar
    js = hub_search_js()
    assert "search_term_string" not in js
    assert "applyHubFilter" in js
    bots = robots_txt(["https://ballkeep.com/sitemap.xml"])
    assert "GPTBot" in bots
    assert "ClaudeBot" in bots


def test_rank_search_bar():
    html = rank_search_bar('<div class="filters" id="keep-pos"></div>')
    assert 'class="rank-bar"' in html
    assert 'class="rank-search-input"' in html
    assert 'type="search"' in html
    assert "Find a player" in html
    assert "applyRankFilter" in html
    assert ".touch-row" in html
    assert "keep-pos" in html
    assert rank_search_key("Josh Allen", "QB", "BUF") == "josh allen qb buf"
    assert "&#x27;" in rank_search_key("Ja'Marr Chase")


def test_ppr_extra_boards():
    from ppr_boards import PPR_EXTRA_SOURCES, extra_ppr_maps
    from build_site import PPR_SOURCES
    from aggregate_protocol import KEEP_SOURCES
    spine = ["Ja'Marr Chase", "Jahmyr Gibbs", "Puka Nacua", "Bijan Robinson"]
    maps = extra_ppr_maps(spine)
    assert len(KEEP_SOURCES) == 40
    assert len(PPR_EXTRA_SOURCES) == 37
    assert len(PPR_SOURCES) == 40
    assert len(maps) == 37
    for label, _url, _note in PPR_EXTRA_SOURCES:
        assert label in maps
        assert maps[label]


def test_best_ball_boards():
    from best_ball_boards import (
        BEST_BALL_EXTRA_SOURCES,
        BEST_BALL_LONG,
        BEST_BALL_SOURCES,
        extra_best_ball_maps,
        load_espn_ranks,
        load_ud_ranks,
    )
    spine = ["Ja'Marr Chase", "Jahmyr Gibbs", "Puka Nacua", "Bijan Robinson"]
    pos_of = {
        "ja marr chase": "WR",
        "jahmyr gibbs": "RB",
        "puka nacua": "WR",
        "bijan robinson": "RB",
    }
    maps = extra_best_ball_maps(spine, pos_of)
    assert len(BEST_BALL_LONG) == 3
    assert len(BEST_BALL_EXTRA_SOURCES) == 37
    assert len(BEST_BALL_SOURCES) == 40
    assert len(maps) == 37
    for label, _url, _note in BEST_BALL_EXTRA_SOURCES:
        assert label in maps
        assert maps[label]
    ud = load_ud_ranks()
    espn = load_espn_ranks()
    assert ud
    assert espn
    assert ud.get("jahmyr gibbs") == 1 or espn.get("jahmyr gibbs") == 1


def test_best_ball_mash():
    from build_site import best_ball_list
    rows = best_ball_list()
    # In-season spine is FantasyPros ROS PPR (~400), not the draft cheatsheet.
    assert len(rows) >= 300
    assert rows[0]["name"] in {
        "Ja'Marr Chase", "Jahmyr Gibbs", "Puka Nacua", "Bijan Robinson",
        "Jaxon Smith-Njigba", "Amon-Ra St. Brown", "Christian McCaffrey",
        "Kenneth Walker",
    }
    maye = next(r for r in rows if r["name"] == "Drake Maye")
    assert maye["bk"] >= 6
    assert all(r.get("pos") in {"QB", "RB", "WR", "TE"} for r in rows)
    assert all(r.get("n") for r in rows)


def test_baseball_keep_boards():
    from bb_data import (
        BB_BULLPEN_SOURCES,
        BB_KEEP_SOURCES,
        BB_LONG_CORE,
        build_meta,
        build_sources,
        load_raw,
        load_universe,
    )
    assert len(BB_KEEP_SOURCES) == 40
    assert len(BB_BULLPEN_SOURCES) == 3
    assert BB_LONG_CORE == (
        "RotoGraphs Model",
        "TDG Points",
        "TDG OBP",
        "FantasyPros Dynasty ECR",
        "FantraxHQ Dynasty",
        "Harry Knows Ball",
    )
    rg, tdg = load_raw()
    sources = build_sources(rg, tdg, build_meta(rg, tdg))
    assert len(sources) == 40
    assert "TDG OBP" in sources and "FantraxHQ Dynasty" in sources
    assert "Harry Knows Ball" in sources
    assert "FantasyPros ROS" in sources
    keep = load_universe()["keep"]
    assert keep[0]["name"] in {"Bobby Witt Jr.", "Junior Caminero", "Shohei Ohtani"}
    assert keep[0]["n"] >= 6
    # Super Aggregate plus HKB/youth: Witt and Caminero can sit above Ohtani.
    caminero = next(r for r in keep if r["name"] == "Junior Caminero")
    witt = next(r for r in keep if r["name"] == "Bobby Witt Jr.")
    ohtani = next(r for r in keep if r["name"] == "Shohei Ohtani")
    assert witt["bk"] <= 3
    assert caminero["bk"] <= 3
    assert ohtani["bk"] <= 4
    pca = next(r for r in keep if "Crow-Armstrong" in r["name"])
    # HKB has him inside the top five; youth keeps him well above overall 10.
    assert pca["bk"] <= 6
    assert pca["bk"] > witt["bk"]
    assert pca["ranks"].get("FantraxHQ Dynasty", 99) <= 10
    assert pca["ranks"].get("Harry Knows Ball", 99) <= 5
    chourio = next(r for r in keep if r["name"] == "Jackson Chourio")
    assert chourio["bk"] <= 16
    griffin = next(r for r in keep if r["name"] == "Konnor Griffin")
    assert griffin["bk"] <= 20
    judge = next(r for r in keep if r["name"] == "Aaron Judge")
    assert pca["bk"] < judge["bk"]


def test_draft_check_js():
    html = draft_check_js()
    assert "draft-check" in html
    assert "crossed-off" in html
    assert "localStorage" not in html
    assert "sessionStorage" not in html


def test_matchup_copy_js():
    html = matchup_copy_js()
    assert "data-matchup-copy" in html
    assert "navigator.clipboard" in html
    assert "localStorage" not in html
    assert "sessionStorage" not in html


def test_matchup_copy_winners():
    from build_site import matchup_table, matchup_winners_text
    from week1_boards import week1_matchups
    rows = week1_matchups()
    winners = matchup_winners_text(rows)
    html = matchup_table(rows)
    kickoff = [
        "SEA", "LAR", "CHI", "CIN", "DET", "BUF", "BAL", "JAX",
        "PIT", "TEN", "LAC", "LV", "GB", "PHI", "DAL", "KC",
    ]
    assert winners.splitlines() == kickoff
    assert rows[2]["pick"] == "JAX"
    assert winners.splitlines()[2] == "CHI"
    assert 'data-matchup-copy' in html
    assert 'class="sr-only matchup-winners"' in html
    assert ">Copy</button>" in html
    assert "navigator.clipboard" in html
    assert "localStorage" not in html
    assert "sessionStorage" not in html
    for pick in (r["pick"] for r in rows):
        assert pick in winners
    later = matchup_table([
        {"bk": 1, "key": "BUF@MIA", "away": "BUF", "home": "MIA", "day": "Sun",
         "tv": "CBS", "spread": "BUF -3", "pick": "BUF", "n": 12, "away_n": 10, "home_n": 2},
        {"bk": 2, "key": "KC@DEN", "away": "KC", "home": "DEN", "day": "Mon",
         "tv": "ABC", "spread": "KC -2.5", "pick": "KC", "n": 12, "away_n": 8, "home_n": 4},
    ])
    assert matchup_winners_text([
        {"pick": "BUF"}, {"pick": "KC"},
    ]) == "BUF\nKC"
    assert matchup_winners_text([
        {"pick": "DAL", "day": "Sun", "time": "8:20p", "key": "DAL@NYG"},
        {"pick": "CHI", "day": "Sun", "time": "1:00p", "key": "CHI@CAR"},
        {"pick": "SEA", "day": "Wed", "time": "8:20p", "key": "NE@SEA"},
    ]) == "SEA\nCHI\nDAL"
    assert ">Copy</button>" in later
    assert "BUF\nKC" in later
    assert 'class="c-pick"' in html
    assert 'class="c-pick"' in later
    assert "desk-only\">Pick</th>" not in html
    assert "<th>Pick</th>" in html or ">Pick</th>" in html
    assert "Pick BUF" in later


def test_classic_draft_check_table():
    from build_site import rank_table
    rows = [{"name": "Jahmyr Gibbs", "pos": "RB", "team": "DET", "bk": 1}]
    on = rank_table(rows, draft_check=True)
    off = rank_table(rows)
    assert 'class="draft-check"' in on
    assert "Crossed off" in on
    assert "has-draft" in on
    assert 'aria-label="Cross off Jahmyr Gibbs"' in on
    assert 'class="draft-check"' not in off
    assert "has-draft" not in off


def test_pos_filter_chips():
    from build_site import pos_filter
    chips, js = pos_filter("board-pos")
    assert 'id="board-pos"' in chips
    assert 'data-pos="QB"' in chips
    assert 'data-pos="RB"' in chips
    idp, _ = pos_filter("fence-pos", ["QB", "RB", "WR", "TE", "DL", "LB", "DB"])
    assert 'data-pos="DL"' in idp
    assert 'data-pos="QB"' in idp
    assert "applyRankFilter" in js


def test_drop_player():
    from aggregate_protocol import drop_player
    rows = [{"name": n, "bk": i} for i, n in enumerate(["A", "Drake Maye", "C", "D", "E", "F", "G"], 1)]
    drop_player(rows, "Drake Maye", 4)
    assert [r["name"] for r in rows] == ["A", "C", "D", "E", "F", "Drake Maye", "G"]
    assert next(r for r in rows if r["name"] == "Drake Maye")["bk"] == 6


def test_keep_maye_drop():
    from pathlib import Path
    from build_site import ROOT, aggregate, parse_pfn
    keep, _, _ = aggregate(parse_pfn(ROOT / "data/pfn-dynasty.txt"))
    maye = next(r for r in keep if r["name"] == "Drake Maye")
    assert maye["bk"] >= 2
    assert keep[0]["name"] == "Jaxon Smith-Njigba"


def test_min_ten_ranks():
    from build_site import (
        ROOT, aggregate, apply_media_ages, best_ball_list, collect_profiles,
        load_age_bank, load_player_media, parse_pfn, publish_aged, redraft_lists,
        superflex_redraft,
    )
    keep, _, _ = aggregate(parse_pfn(ROOT / "data/pfn-dynasty.txt"))
    assert keep[0]["name"] == "Jaxon Smith-Njigba"
    assert keep[0]["n"] == 40
    assert min(r["n"] for r in keep) >= 10
    ppr, std, classic = redraft_lists()
    for rows in (ppr, std, classic):
        assert min(r["n"] for r in rows) >= 10
    assert ppr[0]["name"] == "Jahmyr Gibbs"
    bb = best_ball_list()
    assert min(r["n"] for r in bb) >= 10
    assert bb[0]["name"] == "Jahmyr Gibbs"
    media = load_player_media()
    ages = load_age_bank()
    apply_media_ages(keep, media, ages)
    published = publish_aged(keep)
    sf = superflex_redraft(published, ppr)
    profiles = collect_profiles(published, ppr, std, sf, classic, bb)
    ranked = [p for p in profiles if p.get("ranks")]
    assert ranked
    assert min(len(p["ranks"]) for p in ranked) >= 10
    assert min(p["keep_n"] for p in ranked) >= 10
    allen = next(p for p in profiles if p["name"] == "Josh Allen")
    assert allen["keep_n"] == 40
    assert "PFN (Katz/Soppe)" in allen["ranks"]
    # Board-only depth name (not on The Keep). ROS tape, not draft cheatsheet.
    deep = next(p for p in profiles if p["name"] == "Andy Dalton")
    assert "The Keep" not in deep["lists"]
    assert deep["keep_n"] >= 10
    assert len(deep["ranks"]) >= 10


def test_visible_desk_copy_removed():
    from pathlib import Path
    root = Path(__file__).resolve().parents[0]
    banned = (
        "every other desk",
        "every other mixed desk",
        "on a desk",
        "this desk",
        "Football desk",
        "Desks in This",
        '["BK", "Game", "Day", "Spread", "Pick", "Away", "Home", "Desks"]',
    )
    for name in (
        "build_site.py", "weekly_pages.py", "weekly_kit.py", "special_teams.py",
        "build_bk.py", "build_bb.py", "build_pl.py",
        "week2_boards.py", "week2_predictions.py", "week2_tape.py", "week2_ledger.py",
        "week3_boards.py", "week3_predictions.py",
        "week4_boards.py", "week4_predictions.py",
        "week5_boards.py", "week5_predictions.py",
        "week6_boards.py", "week6_predictions.py",
        "two_clocks.py", "the_handcuff.py", "the_recap.py",
    ):
        text = (root / name).read_text()
        for phrase in banned:
            assert phrase not in text, f"{name} still has {phrase!r}"


def test_skip_line_removed_from_builders():
    from pathlib import Path
    root = Path(__file__).resolve().parents[0]
    banned = ("Unranked is a skip, never 999", "Missing ranks do not dump a name")
    for name in ("build_site.py", "build_bk.py", "build_bb.py", "build_pl.py", "best_ball_boards.py"):
        text = (root / name).read_text()
        for phrase in banned:
            assert phrase not in text, f"{name} still has {phrase!r}"


def test_bb_super_avg_youth_quality():
    from bb_data import BB_LONG_CORE, bb_super_avg, load_hkb_profiles, youth_quality
    ranks = {
        "RotoGraphs Model": 2,
        "TDG Points": 26,
        "TDG OBP": 11,
        "FantasyPros Dynasty ECR": 16,
        "FantraxHQ Dynasty": 8,
        "Harry Knows Ball": 3,
        "ESPN": 13,
        "Razzball": 9,
    }
    arith = sum(ranks.values()) / len(ranks)
    young = bb_super_avg(ranks, BB_LONG_CORE, age=24.7, hkb_value=8520)
    old = bb_super_avg(ranks, BB_LONG_CORE, age=34.6, hkb_value=4376)
    assert young < arith
    assert young < old
    assert young <= 7
    y_pca, q_pca = youth_quality(24.7, 8520, 3)
    y_judge, q_judge = youth_quality(34.6, 4376, 26)
    assert y_pca * q_pca > y_judge * q_judge
    profiles = load_hkb_profiles()
    pca = profiles["pete crow-armstrong"]
    assert pca["value"] >= 8000
    assert pca["age"] < 26


def test_super_avg():
    from aggregate_protocol import super_avg
    ranks = {"Yates": 2, "FantasyPros ECR": 4, "Karabell": 6, "CBS": 20, "Yahoo": 10}
    assert super_avg(ranks, ("Yates", "FantasyPros ECR", "Karabell")) == 9.5
    assert super_avg({"Yates": 2, "Karabell": 4}, ("Yates", "Karabell")) == 3.0
    assert super_avg({"CBS": 10, "Yahoo": 20}, ("Yates",)) == 15.0
    assert super_avg({"Yates": 1}, ("Yates", "FP")) == 1.0
    assert super_avg({}, ("Yates",)) == 0.0


def test_dst_and_kicker_boards():
    from special_teams import (
        DST_ROS_SOURCES,
        DST_SOURCES,
        dst_board,
        kicker_board,
        ros_dst_board,
        ros_dst_maps,
        season_proj_maps,
    )
    season_maps = {k: v for k, v in season_proj_maps().items() if v}
    ros_maps = {k: v for k, v in ros_dst_maps().items() if v}
    assert len(season_maps) >= 15
    assert len(DST_SOURCES) >= 15
    assert len(ros_maps) >= 15
    assert len(DST_ROS_SOURCES) >= 15
    dst = dst_board()
    assert len(dst) == 32
    assert dst[0]["name"] == "Houston Texans"
    assert dst[0]["bk"] == 1
    assert dst[0]["n"] >= 10
    assert dst[0].get("proj") is not None
    ros = ros_dst_board()
    assert len(ros) == 32
    assert ros[0]["bk"] == 1
    assert ros[0]["n"] >= 10
    assert ros[0]["name"] in {
        "Minnesota Vikings", "Houston Texans", "Seattle Seahawks",
        "Denver Broncos", "Jacksonville Jaguars", "Pittsburgh Steelers",
    }
    kickers = kicker_board()
    assert len(kickers) == 25
    assert kickers[0]["name"] == "Brandon Aubrey"
    assert kickers[0]["bk"] == 1


def test_fence_idp_board():
    from idp_board import FENCE_MIXED_SOURCES, FENCE_SOURCES, fence_board, idp_only_board
    assert len(FENCE_SOURCES) == 20
    assert len(FENCE_MIXED_SOURCES) == 10
    idp = idp_only_board()
    assert len(idp) == 330
    assert idp[0]["name"] == "Aidan Hutchinson"
    assert idp[0]["pos"] == "DL"
    fence = fence_board()
    assert len(fence) >= 800
    assert fence[0]["name"] == "Josh Allen"
    assert fence[0]["bk"] == 1
    assert fence[0]["pos"] == "QB"
    maye = next(r for r in fence if r["name"] == "Drake Maye")
    assert maye["bk"] >= 2
    assert fence[0]["n"] >= 6
    assert {r["pos"] for r in fence} >= {"QB", "RB", "WR", "TE", "DL", "LB", "DB"}
    first_idp = next(r for r in fence if r["pos"] in {"DL", "LB", "DB"})
    assert first_idp["name"] == "Aidan Hutchinson"
    assert first_idp["bk"] <= 80


def test_bpl_slate():
    from bpl_schedule import CLUBS, bpl_games
    games = bpl_games()
    assert len(games) == 380
    assert len(CLUBS) == 20
    assert games[0]["home"] == "Arsenal"
    assert games[0]["score"] == "3-0"
    weeks = {g["week"] for g in games}
    assert weeks == set(range(1, 39))
    assert all(g["home_abbr"] in CLUBS and g["away_abbr"] in CLUBS for g in games)


def test_weekly_kit():
    from weekly_kit import (
        WEEK1_WAIVER_SOURCES,
        depth_rows,
        historic_waiver_board,
        injury_rows,
        meta,
        week_num,
        week1_waiver_board,
        weekly_board,
        weekly_flex,
        waiver_board,
    )
    assert week_num() == int(meta()["week"])
    qb = weekly_board("QB")
    assert qb[0]["name"] in {
        "Josh Allen", "Brock Purdy", "Drake Maye", "Jordan Love", "Joe Burrow", "Dak Prescott",
    }
    assert qb[0]["bk"] == 1
    assert qb[0]["n"] >= 3
    assert qb[0].get("fpts")
    rb = weekly_board("RB")
    assert rb[0]["name"] in {
        "Jahmyr Gibbs", "Bijan Robinson", "James Cook", "James Cook III",
        "Christian McCaffrey", "Bucky Irving",
    }
    wr = weekly_board("WR")
    assert wr[0]["name"] in {
        "Puka Nacua", "Jaxon Smith-Njigba", "Ja'Marr Chase", "Tee Higgins", "Amon-Ra St. Brown",
    }
    te = weekly_board("TE")
    assert te[0]["name"] in {"Trey McBride", "Brock Bowers", "George Kittle", "Isaiah Likely"}
    flex = weekly_flex()
    assert flex[0]["name"] in {
        "Jahmyr Gibbs", "Bijan Robinson", "Puka Nacua", "Ja'Marr Chase",
        "James Cook", "James Cook III", "Bucky Irving", "Jaxon Smith-Njigba",
    }
    assert flex[0]["n"] >= 2
    waivers = waiver_board()
    assert len(waivers) >= 20
    assert waivers[0]["name"] not in {"Jahmyr Gibbs", "Puka Nacua", "Ja'Marr Chase"}
    w1w = week1_waiver_board()
    assert len(WEEK1_WAIVER_SOURCES) >= 5
    assert 8 <= len(w1w) <= 40
    assert w1w[0]["name"] in {"Woody Marks", "Germie Bernard", "Dameon Pierce", "Brenton Strange"}
    assert w1w[0]["bk"] == 1
    assert w1w[0]["n"] >= 2
    assert all(r["n"] >= 2 for r in w1w)
    assert all(r["pos"] not in {"DST", "K"} for r in w1w)
    names = {r["name"] for r in w1w}
    assert "Dameon Pierce" in names
    assert "Germie Bernard" in names
    old = historic_waiver_board(1)
    assert old[0]["name"] == "Mike Washington Jr."
    inj = injury_rows()
    assert len(inj) >= 20
    assert any(r["status"] == "Out" for r in inj)
    depth = depth_rows()
    assert len(depth) == 32
    assert any(t["team"] == "BUF" and "Josh Allen" in t["qb"] for t in depth)


def test_week1_boards():
    from week1_boards import (
        MATCH_SOURCES,
        W1_DST_SOURCES,
        W1_K_SOURCES,
        week1_dst_board,
        week1_kicker_board,
        week1_matchups,
    )
    assert len(W1_DST_SOURCES) >= 16
    assert len(W1_K_SOURCES) >= 16
    assert len(MATCH_SOURCES) == 26
    dst = week1_dst_board()
    assert dst[0]["name"] == "Jacksonville Jaguars"
    assert dst[0]["bk"] == 1
    assert dst[0]["n"] >= 10
    kickers = week1_kicker_board()
    assert kickers[0]["name"] in {"Brandon Aubrey", "Cameron Dicker"}
    assert kickers[0]["bk"] == 1
    games = week1_matchups()
    assert len(games) == 16
    keys = {g["key"] for g in games}
    assert "NE@SEA" in keys
    assert "SF@LAR" in keys
    assert "DEN@KC" in keys
    assert all(g["pick"] in {g["away"], g["home"]} for g in games)
    assert all(g["n"] >= 10 for g in games)
    assert "win_pct" not in games[0]
    assert games[0]["day"].startswith("Wed")
    assert games[0]["key"] == "NE@SEA"


def test_week2_predictions_copy():
    from week2_predictions import HEADLINE, predictions_article_html, predictions_teaser
    html = predictions_article_html()
    teaser = predictions_teaser()
    assert HEADLINE in html
    assert "\u2014" not in html
    assert "desk" not in html.lower()
    assert "looking at" not in html
    for club in (
        "BUF", "ATL", "BAL", "CHI", "CIN", "NE", "GB", "TB",
        "PHI", "DEN", "LAC", "SEA", "DAL", "SF", "KC", "LAR",
    ):
        assert f"Pick: {club}" in html
    assert "BUF 41, DET 31" in html
    assert "week2-matchups.html" in teaser
    assert "Bills over Lions" in teaser


def test_week2_boards():
    from week2_boards import (
        MATCH_SOURCES,
        W2_DST_SOURCES,
        W2_K_SOURCES,
        week2_dst_board,
        week2_kicker_board,
        week2_matchups,
    )
    assert len(W2_DST_SOURCES) >= 6
    assert len(W2_K_SOURCES) >= 3
    assert len(MATCH_SOURCES) >= 6
    dst = week2_dst_board()
    assert dst[0]["bk"] == 1
    assert dst[0]["n"] >= 3
    assert dst[0]["name"] in {
        "San Francisco 49ers", "Philadelphia Eagles", "Seattle Seahawks",
        "Tampa Bay Buccaneers", "Los Angeles Chargers",
    }
    kickers = week2_kicker_board()
    assert kickers[0]["name"] in {"Brandon Aubrey", "Cameron Dicker", "Eddy Pineiro"}
    games = week2_matchups()
    assert len(games) == 16
    keys = {g["key"] for g in games}
    assert "DET@BUF" in keys
    assert "NYG@LAR" in keys
    assert all(g["pick"] in {g["away"], g["home"]} for g in games)
    assert games[0]["day"].startswith("Thu")
    assert games[0]["key"] == "DET@BUF"
    lar = next(g for g in games if g["key"] == "NYG@LAR")
    assert lar["final"] == "28-6"
    assert lar["final_winner"] == "LAR"


def test_week3_predictions_copy():
    from week3_predictions import HEADLINE, predictions_article_html, predictions_teaser
    html = predictions_article_html()
    teaser = predictions_teaser()
    assert HEADLINE in html
    assert "\u2014" not in html
    assert "desk" not in html.lower()
    assert "looking at" not in html
    for club in (
        "GB", "BUF", "CAR", "DET", "HOU", "JAX", "KC", "NYG",
        "CIN", "SEA", "SF", "MIN", "BAL", "NO", "LAR", "PHI",
    ):
        assert f"Pick: {club}" in html
    assert "ATL 35, GB 14" in html
    assert "week3-matchups.html" in teaser
    assert "Falcons in Lambeau" in teaser


def test_week3_boards():
    from week3_boards import (
        MATCH_SOURCES,
        W3_DST_SOURCES,
        W3_K_SOURCES,
        week3_dst_board,
        week3_kicker_board,
        week3_matchups,
    )
    assert len(W3_DST_SOURCES) >= 6
    assert len(W3_K_SOURCES) >= 3
    assert len(MATCH_SOURCES) >= 6
    dst = week3_dst_board()
    assert dst[0]["bk"] == 1
    assert dst[0]["n"] >= 3
    assert dst[0]["name"] in {
        "Seattle Seahawks", "Kansas City Chiefs", "Carolina Panthers",
        "San Francisco 49ers", "Minnesota Vikings",
    }
    kickers = week3_kicker_board()
    assert kickers[0]["name"] in {"Brandon Aubrey", "Ka'imi Fairbairn", "Eddy Pineiro"}
    games = week3_matchups()
    assert len(games) == 16
    keys = {g["key"] for g in games}
    assert "ATL@GB" in keys
    assert "PHI@CHI" in keys
    assert all(g["pick"] in {g["away"], g["home"]} for g in games)
    assert games[0]["day"].startswith("Thu")
    assert games[0]["key"] == "ATL@GB"
    thu = next(g for g in games if g["key"] == "ATL@GB")
    assert thu["final"] == "35-14"
    assert thu["final_winner"] == "ATL"
    assert thu["pick"] == "GB"


def test_week4_predictions_copy():
    from week4_predictions import HEADLINE, predictions_article_html, predictions_teaser
    html = predictions_article_html()
    teaser = predictions_teaser()
    assert HEADLINE in html
    assert "\u2014" not in html
    assert "desk" not in html.lower()
    assert "looking at" not in html
    for club in (
        "PIT", "IND", "BAL", "BUF", "CHI", "CIN", "DAL", "ARI",
        "LAR", "GB", "MIN", "KC", "SEA", "SF", "DET", "ATL",
    ):
        assert f"Pick: {club}" in html
    assert "week4-matchups.html" in teaser
    assert "Browns 27-24" in teaser
    assert "The mash closed 11-5" in teaser
    assert "Final: CLE 27-24" in html
    from nfl_week import week_href
    assert week_href("matchups") in html


def test_week4_boards():
    from week4_boards import (
        MATCH_SOURCES,
        W4_DST_SOURCES,
        W4_K_SOURCES,
        week4_dst_board,
        week4_kicker_board,
        week4_matchups,
    )
    assert len(W4_DST_SOURCES) >= 6
    assert len(W4_K_SOURCES) >= 3
    assert len(MATCH_SOURCES) >= 6
    dst = week4_dst_board()
    assert dst[0]["bk"] == 1
    assert dst[0]["n"] >= 3
    assert dst[0]["name"] in {
        "Minnesota Vikings", "Seattle Seahawks", "Baltimore Ravens",
        "Pittsburgh Steelers", "Buffalo Bills",
    }
    kickers = week4_kicker_board()
    assert kickers[0]["name"] in {"Brandon Aubrey", "Ka'imi Fairbairn", "Tyler Loop"}
    games = week4_matchups()
    assert len(games) == 16
    keys = {g["key"] for g in games}
    assert "PIT@CLE" in keys
    assert "ATL@NO" in keys
    assert all(g["pick"] in {g["away"], g["home"]} for g in games)
    assert games[0]["day"].startswith("Thu")
    assert games[0]["key"] == "PIT@CLE"
    assert games[0]["final"] == "27-24"
    assert games[0]["final_winner"] == "CLE"
    assert all(g.get("final") for g in games)


def test_week5_predictions_copy():
    from week5_predictions import HEADLINE, predictions_article_html, predictions_teaser
    html = predictions_article_html()
    teaser = predictions_teaser()
    assert HEADLINE in html
    assert "\u2014" not in html
    assert "desk" not in html.lower()
    assert "looking at" not in html
    assert "week5-matchups.html" in teaser
    assert "The mash closed 10-4-1" in teaser or "10-4-1" in html
    from nfl_week import week_href
    assert week_href("matchups") in html
    assert "Final: TB 24-16" in html


def test_week5_boards():
    from week5_boards import (
        MATCH_SOURCES,
        W5_DST_SOURCES,
        W5_K_SOURCES,
        week5_dst_board,
        week5_kicker_board,
        week5_matchups,
    )
    assert len(W5_DST_SOURCES) >= 4
    assert len(W5_K_SOURCES) >= 3
    assert len(MATCH_SOURCES) >= 6
    dst = week5_dst_board()
    assert dst[0]["bk"] == 1
    assert dst[0]["n"] >= 3
    kickers = week5_kicker_board()
    assert kickers[0]["name"]
    games = week5_matchups()
    assert len(games) == 15
    keys = {g["key"] for g in games}
    assert "TB@DAL" in keys
    assert "BUF@LAR" in keys
    assert all(g["pick"] in {g["away"], g["home"]} for g in games)
    assert games[0]["key"] == "TB@DAL"
    assert games[0]["final"] == "24-16"
    assert games[0]["final_winner"] == "TB"
    assert all(g.get("final") for g in games)


def test_week6_predictions_copy():
    from week6_predictions import HEADLINE, predictions_article_html, predictions_teaser
    html = predictions_article_html()
    teaser = predictions_teaser()
    assert HEADLINE in html
    assert "\u2014" not in html
    assert "desk" not in html.lower()
    assert "looking at" not in html
    for club in (
        "SEA", "JAX", "CHI", "BAL", "IND", "NE", "NYG",
        "CAR", "PIT", "LAR", "KC", "BUF", "GB", "SF",
    ):
        assert f"Pick: {club}" in html
    assert "week6-matchups.html" in teaser
    assert "Broncos 17-14" in teaser
    assert "Sunday is still open" in teaser
    assert "Final: DEN 17-14" in html


def test_week6_boards():
    from week6_boards import (
        MATCH_SOURCES,
        W6_DST_SOURCES,
        W6_K_SOURCES,
        week6_dst_board,
        week6_kicker_board,
        week6_matchups,
    )
    assert len(W6_DST_SOURCES) >= 4
    assert len(W6_K_SOURCES) >= 3
    assert len(MATCH_SOURCES) >= 6
    dst = week6_dst_board()
    assert dst[0]["bk"] == 1
    assert dst[0]["n"] >= 3
    assert dst[0]["name"] in {
        "Kansas City Chiefs", "New England Patriots", "Indianapolis Colts",
        "Pittsburgh Steelers", "Seattle Seahawks", "Baltimore Ravens",
    }
    kickers = week6_kicker_board()
    assert kickers[0]["name"] in {
        "Spencer Shrader", "Brandon Aubrey", "Will Lutz", "Cameron Dicker",
        "Harrison Mevis", "Eddy Pineiro", "Tyler Loop",
    }
    games = week6_matchups()
    assert len(games) == 14
    keys = {g["key"] for g in games}
    assert "SEA@DEN" in keys
    assert "WAS@SF" in keys
    assert all(g["pick"] in {g["away"], g["home"]} for g in games)
    assert games[0]["day"].startswith("Thu")
    assert games[0]["key"] == "SEA@DEN"
    assert games[0]["final"] == "17-14"
    assert games[0]["final_winner"] == "DEN"
    assert games[0]["pick"] == "SEA"


def test_attach_pos_ranks():
    from build_site import attach_pos_ranks, rank_table
    rows = [
        {"name": "Bijan Robinson", "pos": "RB", "team": "ATL", "bk": 1},
        {"name": "Ja'Marr Chase", "pos": "WR", "team": "CIN", "bk": 2},
        {"name": "Jahmyr Gibbs", "pos": "RB", "team": "DET", "bk": 3},
    ]
    attach_pos_ranks(rows)
    assert rows[0]["pos_label"] == "RB1"
    assert rows[1]["pos_label"] == "WR1"
    assert rows[2]["pos_label"] == "RB2"
    html = rank_table(rows)
    assert ">RB2<" in html
    assert ">WR1<" in html
    assert 'data-pos="RB"' in html


def test_two_clocks_article():
    from two_clocks import HEADLINE, clocks_article_html, clocks_teaser
    html = clocks_article_html()
    assert HEADLINE in html
    assert "\u2014" not in html
    assert "desk" not in html.lower()
    assert "looking at" not in html
    assert "the-split.html" not in html
    assert "The Split" not in html
    assert "2026" in html
    assert "two-clocks.html" in clocks_teaser()
    assert "A closing that sounds like a person" not in html
    assert "If you want the mash" not in html
    assert "If the year says" not in html


def test_essay_prose_avoids_if_then_slop():
    from the_long_game import long_game_article_html
    from two_clocks import clocks_article_html
    from week2_ledger import ledger_article_html
    from week2_tape import tape_article_html
    banned = (
        "A closing that sounds like a person",
        "If you want the mash",
        "If you want the stream",
        "If you want the story",
        "If you want to write us",
        "If the year says",
        "That is the whole Monday market",
        "That is the whole rebuild.",
    )
    for html in (
        clocks_article_html(),
        long_game_article_html(),
        tape_article_html(),
        ledger_article_html(),
    ):
        assert "\u2014" not in html
        assert "desk" not in html.lower()
        for phrase in banned:
            assert phrase not in html, phrase


def test_the_handcuff():
    from the_handcuff import dynasty_handcuffs, handcuff_rooms, redraft_handcuffs
    keep = [
        {"name": "Christian McCaffrey", "pos": "RB", "team": "SF", "bk": 47, "value": 4920, "pos_label": "RB12", "age": 30},
        {"name": "Bijan Robinson", "pos": "RB", "team": "ATL", "bk": 2, "value": 10873, "pos_label": "RB1", "age": 24},
        {"name": "Brian Robinson Jr.", "pos": "RB", "team": "ATL", "bk": 90, "value": 2800, "pos_label": "RB28", "age": 26},
        {"name": "Kaelon Black", "pos": "RB", "team": "SF", "bk": 180, "value": 800, "pos_label": "RB45", "age": 23},
        {"name": "Drake Maye", "pos": "QB", "team": "NE", "bk": 9, "value": 8426, "pos_label": "QB3", "age": 23},
    ]
    board = [
        {"name": "Christian McCaffrey", "pos": "RB", "team": "SF", "bk": 7, "value": 8855, "pos_label": "RB3"},
        {"name": "Bijan Robinson", "pos": "RB", "team": "ATL", "bk": 4, "value": 9769, "pos_label": "RB2"},
        {"name": "Brian Robinson Jr.", "pos": "RB", "team": "ATL", "bk": 60, "value": 4000, "pos_label": "RB22"},
        {"name": "Drake Maye", "pos": "QB", "team": "NE", "bk": 46, "value": 4976, "pos_label": "QB8"},
        {"name": "Jacoby Brissett", "pos": "QB", "team": "NE", "bk": 90, "value": 1800, "pos_label": "QB22"},
    ]
    depth = [
        {"team": "SF", "slots": {"RB": [{"name": "Christian McCaffrey"}, {"name": "Kaelon Black"}]}},
        {"team": "ATL", "slots": {"RB": [{"name": "Bijan Robinson"}, {"name": "Brian Robinson Jr."}]}},
        {"team": "NE", "slots": {"QB": [{"name": "Drake Maye"}, {"name": "Jacoby Brissett"}]}},
    ]
    rooms = handcuff_rooms(keep, board, depth=depth, injuries=[])
    assert len(rooms) == 2
    assert all(r["pos"] == "RB" for r in rooms)
    dynasty = dynasty_handcuffs(rooms)
    redraft = redraft_handcuffs(rooms)
    assert dynasty[0]["name"] == "Brian Robinson Jr."
    assert dynasty[0]["starter_name"] == "Bijan Robinson"
    assert dynasty[0]["keep_val"] == 2800
    assert redraft[0]["name"] == "Brian Robinson Jr."
    assert redraft[0]["starter_name"] == "Bijan Robinson"
    assert redraft[0]["board_val"] == 4000
    by_starter = {r["name"]: r for r in rooms}
    assert by_starter["Christian McCaffrey"]["tag"] == "Stash"
    assert by_starter["Bijan Robinson"]["tag"] == "Open work"


def test_week2_articles():
    from week2_ledger import HEADLINE as LEDGER
    from week2_ledger import ledger_article_html, ledger_teaser
    from week2_tape import HEADLINE as TAPE
    from week2_tape import tape_article_html, tape_teaser
    tape = tape_article_html()
    ledger = ledger_article_html()
    assert TAPE in tape
    assert LEDGER in ledger
    assert "\u2014" not in tape
    assert "\u2014" not in ledger
    assert "desk" not in tape.lower()
    assert "desk" not in ledger.lower()
    assert "looking at" not in tape
    assert "looking at" not in ledger
    assert "Rams 28" in tape
    assert "RB2" in ledger
    assert "week2-tape.html" in tape_teaser()
    assert "week2-ledger.html" in ledger_teaser()


def test_half_ppr_classic_tax():
    from build_site import score_from_ppr
    ppr = [
        {"name": "A", "pos": "RB", "avg": 10, "yates": 1, "fp": 1, "karabell": 1, "n": 3, "team": "BUF"},
        {"name": "B", "pos": "WR", "avg": 10, "yates": 2, "fp": 2, "karabell": 2, "n": 3, "team": "CIN"},
    ]
    classic = score_from_ppr(ppr, {"RB": -2.25, "WR": 1.5, "TE": 1.0, "QB": 0.25})
    assert classic[0]["name"] == "A"
    assert classic[0]["avg"] == 7.75
    assert classic[1]["avg"] == 11.5


def test_farm_top_100():
    from bb_prospects import FARM_SOURCES, load_farm
    farm = load_farm()
    assert len(farm) == 100
    assert len(FARM_SOURCES) == 5
    assert farm[0]["name"] == "Jesús Made"
    assert farm[0]["bk"] == 1
    assert all((r.get("mlb_g") or 0) <= 142 for r in farm)
    assert all(r.get("eta") for r in farm)
    assert all(r.get("path") for r in farm)
    assert all(r.get("ranks") for r in farm)
    keys = [r["key"] for r in farm]
    assert len(keys) == len(set(keys))


def test_league_pick_math():
    from league_hub import pick_band, pick_label
    assert pick_band(0, 12) == "Early"
    assert pick_band(5, 12) == "Mid"
    assert pick_band(11, 12) == "Late"
    assert pick_label(2027, 1, "Early") == "2027 Early 1st"
    assert pick_label(2027, 2, "Mid") == "2027 Mid 2nd"
    assert pick_label(2028, 2, "Late") == "2028 2nd"
    assert pick_label(2027, 3, "Early") == "2027 3rd"


def test_home_page_markup():
    from build_site import home_body_html, page
    keep = [{
        "name": "Josh Allen", "pos": "QB", "team": "BUF", "bk": 1,
        "value": 12000, "key": "josh allen",
    }]
    board = [{
        "name": "Jahmyr Gibbs", "pos": "RB", "team": "DET", "bk": 1, "value": 12000,
    }]
    html = home_body_html(keep, board, {}, [])
    assert "Fantasy Football Superflex Dynasty Rankings" in html
    assert "Josh Allen" in html
    assert "Jahmyr Gibbs" in html
    assert "the-keep.html" in html
    assert "board.html" in html
    assert "Open The Keep" not in html
    assert "Open The Board" not in html
    assert "Price a trade" not in html
    assert "home-snapshot" in html
    assert "picks land when published" not in html
    assert "No Week" not in html
    assert 'class="desk-block fence"' not in html
    assert "redraft desks" not in html
    doc = page("Home", "index.html", html, body_class="home")
    assert '<body class="home">' in doc
    assert "css/site.css?v=96" in doc
    assert "css/chrome.css?v=96" in doc
    assert 'id="today"' in html
    assert html.find("home-snapshot") < html.find('id="today"')
    assert html.find("more.html") < html.find('id="today"')
    assert "Your board first." in html
    assert 'href="/"' in doc
    assert "Sleeper" in html
    assert "KeepTradeCut" in html
    assert "FantasyPros" in html
    assert "ESPN Fantasy" in html
    assert 'rel="noopener"' in html
    assert "slim-banner" in html
    assert "more.html" in html
    assert 'class="sports-top"' in doc
    assert "sport-switch fb is-here" in doc
    assert "sport-switch db" in doc
    assert "DeepBase" in doc


def test_player_counting_stats():
    from weekly_kit import opponent_for, season_usage
    from weekly_pages import usage_html

    html = usage_html("Bijan Robinson", "RB")
    assert 'id="player-stats"' in html
    assert ">Yearly<" in html
    assert "Game by game" in html
    for label in ("Yards", "Touches", "Catches", "Targets", "TDs", "Snap %"):
        assert f"<small>{label}</small>" in html
    row = season_usage(2026, "Bijan Robinson")
    assert row
    yards = int(round(float(row.get("rush_yd") or 0) + float(row.get("rec_yd") or 0)))
    touches = int(round(float(row.get("rush_att") or 0) + float(row.get("rec") or 0)))
    assert f"{yards:,}" in html
    assert f"{touches:,}" in html
    assert ">2026<" in html and ">2025<" in html
    assert "@ PIT" in html
    assert opponent_for("ATL", 1) == ("@", "PIT")

    qb = usage_html("Josh Allen", "QB")
    assert "Pass yds" in qb
    assert ">INT<" in qb
    assert "Game by game" in qb
    allen = season_usage(2026, "Josh Allen")
    assert allen and allen.get("pass_yd")
    assert f"{int(round(float(allen['pass_yd']))):,}" in qb

    page = Path(__file__).resolve().parents[1] / "players" / "bijan-robinson.html"
    doc = page.read_text()
    assert 'id="player-stats"' in doc
    assert doc.find("player-hero") < doc.find('id="player-stats"') < doc.find("rank-grid")
    assert ">Yearly<" in doc and "Game by game" in doc


def test_deepbase_shared_boards():
    from deepbase import load_boards, PAGES
    from mlb_deep import FARM_AB_MAX, FARM_IP_MAX, is_farm_eligible, is_majors_eligible
    from seo import sport_pills
    payload = load_boards()
    assert [p["id"] for p in PAGES] == ["deep-dynasty", "deep-farm", "majors", "lineups"]
    by_id = payload["by_id"]
    assert by_id["deep-dynasty"]["count"] >= 600
    assert by_id["deep-farm"]["count"] >= 500
    assert by_id["majors"]["count"] >= 650
    assert by_id["lineups"].get("team_count") == 30
    farm_keys = {r["key"] for r in by_id["deep-farm"]["rows"]}
    maj_keys = {r["key"] for r in by_id["majors"]["rows"]}
    assert farm_keys.isdisjoint(maj_keys)
    for r in by_id["deep-farm"]["rows"]:
        if r.get("matched"):
            assert is_farm_eligible(r.get("ab") or 0, r.get("ip") or 0), r.get("name")
    for r in by_id["majors"]["rows"]:
        assert is_majors_eligible(r.get("ab") or 0, r.get("ip") or 0), r.get("name")
    ohtani = next(r for r in by_id["majors"]["rows"] if "ohtani" in r["name"].lower())
    assert ohtani["key"] not in farm_keys
    grads = [
        "Max Clark", "Roman Anthony", "Kristian Campbell", "JJ Wetherholt",
        "Coby Mayo", "Carson Benge", "Sal Stewart", "Jordan Lawlar",
        "Cole Young", "Jac Caglianone", "Colson Montgomery",
    ]
    farm_names = {r["name"] for r in by_id["deep-farm"]["rows"]}
    lookup = {r["name"]: r for r in by_id["deep-farm"]["rows"] + by_id["majors"]["rows"]}
    for name in grads:
        rec = lookup.get(name)
        if rec and not is_farm_eligible(rec.get("ab") or 0, rec.get("ip") or 0):
            assert name not in farm_names, name
    assert by_id["deep-dynasty"]["rows"][0]["value"] == 12000
    assert any(r.get("bk_model") for r in by_id["majors"]["rows"])
    blocks = payload["lineup_blocks"]
    assert len(blocks) == 30
    assert [b["name"] for b in blocks] == sorted(b["name"] for b in blocks)
    assert all(len(b.get("hitters") or []) == 9 for b in blocks)
    seen_ids = []
    for b in blocks:
        ids = [h.get("mlb_id") for h in b["hitters"] if h.get("mlb_id")]
        assert len(ids) == len(set(ids)), b["name"]
        seen_ids.extend(ids)
    assert len(seen_ids) == len(set(seen_ids))
    dodgers = next(b for b in blocks if b["abbr"] == "LAD")
    assert dodgers["hitters"][0]["name"] == "Shohei Ohtani"
    assert dodgers["hitters"][0]["pos"] == "DH"
    yankees = next(b for b in blocks if b["abbr"] == "NYY")
    assert any(h["name"] == "Aaron Judge" for h in yankees["hitters"])
    ari = next(b for b in blocks if b["abbr"] == "ARI")
    assert not any(h["name"] == "Ildemaro Vargas" for h in ari["hitters"])
    pills = sport_pills("db", 1)
    assert "DeepBase" in pills
    assert "is-here" in pills
    assert "../deepbase/index.html" in pills
    assert 'class="sport-switch db is-here"' in pills
    root = Path(__file__).resolve().parents[1]
    first = by_id["deep-dynasty"]["rows"][0]["name"]
    n = by_id["deep-dynasty"]["count"]
    for rel in ("bb/deep-dynasty.html", "deepbase/deep-dynasty.html"):
        doc = (root / rel).read_text()
        assert first in doc
        assert f"{n} players" in doc
        assert "sport-switch db" in doc
        assert 'data-show-all="1"' in doc
        assert "<img class=\"face" not in doc
        assert ">AB<" in doc and ">IP<" in doc
        assert "142-game" not in doc
        assert "BaseKeep" not in doc.split("<tbody>", 1)[-1].split("</tbody>", 1)[0]
        assert "DeepBase" not in doc.split("<tbody>", 1)[-1].split("</tbody>", 1)[0]
    farm_doc = (root / "deepbase" / "deep-farm.html").read_text()
    assert "<img class=\"face" not in farm_doc
    assert f'{by_id["deep-farm"]["count"]} players' in farm_doc
    lu = (root / "deepbase" / "lineups.html").read_text()
    assert "Jump to team" in lu
    assert "lineup-team" in lu
    assert "FanGraphs" in lu
    assert "Shohei Ohtani" in lu
    assert "FanGraphs Depth Charts" in lu
    assert "<img class=\"face" not in lu
    assert "hitter-ranking" not in lu.lower()
    bb_home = (root / "bb" / "index.html").read_text()
    db_home = (root / "deepbase" / "index.html").read_text()
    assert "Deep Dynasty" in bb_home and "Deep Farm" in bb_home
    assert "Majors" in bb_home and "Lineups" in bb_home
    assert 'class="room-dot"' in bb_home
    assert 'href="n.html"' in bb_home
    assert ">thirty</a>" in bb_home
    assert "Roll 1.10" not in bb_home
    assert f"<strong>{n}</strong> players" in bb_home
    assert f"<strong>{n}</strong> players" in db_home
    assert "Back to BaseKeep" in db_home
    assert 'class="db-page-nav"' in db_home
    unmatched = payload["unmatched"]
    assert isinstance(unmatched, list)
    _ = FARM_AB_MAX, FARM_IP_MAX


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    for fn in tests:
        fn()
        print("ok", fn.__name__)
    print(f"{len(tests)} tests passed")
