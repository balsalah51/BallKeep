#!/usr/bin/env python3
"""30-team 3RR snake board: pick math, windows, roster fill, hidden page."""
from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bb_snake import (  # noqa: E402
    PINK_SLOT,
    RED_SLOT,
    ROSTER_SLOTS,
    TEAMS,
    adjacent_lock,
    annotate,
    board_players,
    eligibility,
    fill_roster,
    overall_pick,
    pick_label,
    place_clicks,
    room_body,
    room_dot_html,
    slot_picks,
    window_ranks,
)


def test_pick_labels_and_3rr():
    assert pick_label(10) == "1.10"
    assert pick_label(28) == "1.28"
    assert pick_label(33) == "2.03"
    assert overall_pick(RED_SLOT, 1) == 10
    assert overall_pick(PINK_SLOT, 1) == 28
    assert overall_pick(PINK_SLOT, 2) == 33
    # 3RR: round 3 runs 30 → 1, same as round 2.
    assert overall_pick(PINK_SLOT, 3) == 63
    assert pick_label(63) == "3.03"
    assert overall_pick(RED_SLOT, 3) == 81
    assert pick_label(81) == "3.21"
    assert overall_pick(1, 3) == 90
    assert overall_pick(1, 4) == 91
    assert overall_pick(TEAMS, 4) == 120
    pink = slot_picks(PINK_SLOT)
    assert pink[:3] == [28, 33, 63]
    red = slot_picks(RED_SLOT)
    assert red[0] == 10
    assert red[1] == 51


def test_windows_and_locks():
    red_r1 = window_ranks([10], hi=570)
    assert red_r1 == set(range(7, 14))
    pink_turn = window_ranks([28, 33], hi=570)
    assert 28 in pink_turn and 33 in pink_turn
    assert 25 in pink_turn and 36 in pink_turn
    locks = adjacent_lock(10, hi=570)
    assert 10 not in locks
    assert {7, 8, 9, 11, 12, 13} <= locks
    assert 6 not in locks


def test_eligibility_and_fill():
    ohtani = eligibility({"pos": "DH/SP", "pos_full": "DH/SP", "group": "UT"})
    assert "SP" in ohtani and "UTIL" in ohtani
    catch = eligibility({"pos": "C", "pos_full": "C/1B", "group": "HIT"})
    assert "C" in catch and "1B" in catch and "UTIL" in catch
    ofp = eligibility({"pos": "OF", "group": "HIT"})
    assert "OF" in ofp and "C" not in ofp
    rp = eligibility({"pos": "RP", "group": "RP"})
    assert "RP" in rp and "UTIL" not in rp
    pool = []
    for i, slot in enumerate(ROSTER_SLOTS):
        pos = "OF" if slot in {"OF", "UTIL"} else slot
        group = "RP" if slot == "RP" else ("SP" if slot == "SP" else "HIT")
        pool.append({
            "key": f"p{i}",
            "name": f"Name {i}",
            "pos": pos,
            "pos_full": pos,
            "group": group,
            "elig": eligibility({"pos": pos, "pos_full": pos, "group": group}),
        })
    roster = fill_roster(pool, rng=random.Random(1))
    assert [r["slot"] for r in roster] == list(ROSTER_SLOTS)
    assert all(r["player"] for r in roster)
    clicks = place_clicks(pool[:3])
    assert clicks[0]["player"]


def test_annotate_hues_and_html():
    rows = []
    for i in range(570):
        rows.append({
            "key": f"p{i}",
            "name": f"Player {i}",
            "pos": "OF",
            "pos_full": "OF",
            "group": "HIT",
            "team": "NYY",
        })
    players = annotate(board_players(rows))
    assert len(players) == 570
    by_i = {p["i"]: p for p in players}
    assert by_i[10]["hue"] == "red"
    assert by_i[7]["hue"] == "red"
    assert by_i[13]["hue"] == "red"
    assert by_i[6]["hue"] == ""
    assert by_i[28]["hue"] == "pink"
    assert by_i[33]["hue"] == "pink"
    assert by_i[33]["team"] == PINK_SLOT
    assert by_i[10]["team"] == RED_SLOT
    body = room_body(players)
    assert 'data-board="ink"' in body
    assert 'data-board="hue"' in body
    assert "hue-red" in body
    assert "hue-pink" in body
    assert 'id="snake-roll"' in body
    assert 'id="snake-click"' in body
    assert "Roll 1.10 / 1.28" in body
    ink, _, rest = body.partition('data-board="hue"')
    assert "hue-red" not in ink
    assert "hue-red" in rest
    dot = room_dot_html()
    assert "n.html" in dot
    assert "room-dot" in dot
    assert "thirty" in dot


def test_hidden_files_when_built():
    root = Path(__file__).resolve().parents[1]
    home = root / "bb" / "index.html"
    room = root / "bb" / "n.html"
    if not home.exists() or not room.exists():
        return
    home_html = home.read_text()
    room_html = room.read_text()
    assert 'class="room-dot"' in home_html
    assert 'href="n.html"' in home_html
    assert ">thirty</a>" in home_html
    assert "Roll 1.10" not in home_html
    assert "noindex" in room_html
    assert "js/bb-snake.js" in room_html
    assert 'href="n.html"' not in room_html.split("<header", 1)[-1].split("</header>", 1)[0]
    sm = root / "sitemap.xml"
    if sm.exists():
        assert "bb/n.html" not in sm.read_text()


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    for fn in tests:
        fn()
        print("ok", fn.__name__)
    print(f"{len(tests)} tests passed")
