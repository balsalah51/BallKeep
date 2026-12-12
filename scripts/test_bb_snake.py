#!/usr/bin/env python3
"""30-team 3RR snake board: pick math, windows, roster fill, hidden page."""
from __future__ import annotations

import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bb_snake import (  # noqa: E402
    PINK_SLOT,
    RED_SLOT,
    ROSTER_SLOTS,
    TEAMS,
    adjacent_lock,
    annotate,
    board_eligible,
    board_players,
    eligibility,
    fill_roster,
    is_pure_pitcher,
    jitter_ranks,
    majors_pool,
    overall_pick,
    pick_label,
    place_clicks,
    primary_hit_pos,
    room_body,
    room_dot_html,
    slot_picks,
    smart_place,
    snake_board_from_universe,
    youth_score,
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
    assert "snake-shuffle" in body
    assert "Shuffle ranks" in body
    assert "lower 30+" in body
    assert "33+ extra" in body
    assert "youth all ranks" in body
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
    assert "snake-shuffle" in room_html
    assert 'href="n.html"' not in room_html.split("<header", 1)[-1].split("</header>", 1)[0]
    sm = root / "sitemap.xml"
    if sm.exists():
        assert "bb/n.html" not in sm.read_text()


def _player(i, pos, group, age=27, ab=400, ip=0, name=None):
    return {
        "key": f"p{i}",
        "name": name or f"Player {i}",
        "pos": pos,
        "pos_full": pos,
        "group": group,
        "age": age,
        "ab": ab,
        "ip": ip,
        "rank": i,
        "elig": eligibility({"pos": pos, "pos_full": pos, "group": group}),
    }


def test_board_eligible_ab_cutoff():
    hitter = _player(1, "OF", "HIT", ab=129)
    assert not board_eligible(hitter)
    hitter["ab"] = 130
    assert board_eligible(hitter)
    farm_arm = _player(2, "SP", "SP", ab=0, ip=35)
    assert not board_eligible(farm_arm)
    ace = _player(3, "SP", "SP", ab=0, ip=80)
    assert board_eligible(ace)
    ohtani = _player(4, "DH/SP", "UT", ab=4000, ip=600)
    assert board_eligible(ohtani)
    assert primary_hit_pos(ohtani) == "DH"
    pool = majors_pool([hitter, farm_arm, ace, ohtani, _player(9, "SS", "HIT", ab=80)])
    keys = {p["key"] for p in pool}
    assert "p3" in keys and "p4" in keys
    assert "p2" not in keys and "p9" not in keys


def test_smart_place_caps_same_hitter_pos():
    rows = []
    for i in range(1, 80):
        rows.append(_player(i, "SS", "HIT", age=28, ab=500))
    for i in range(80, 200):
        pos = "OF" if i % 2 == 0 else "SP"
        group = "HIT" if pos == "OF" else "SP"
        rows.append(_player(i, pos, group, age=28, ab=500 if pos == "OF" else 0, ip=0 if pos == "OF" else 90))
    board = annotate(smart_place(majors_pool(rows)))
    for team in range(1, TEAMS + 1):
        first10 = [p for p in board if p["team"] == team and p["round"] <= 10 and p["name"]]
        counts = Counter(primary_hit_pos(p) for p in first10 if primary_hit_pos(p))
        for pos, n in counts.items():
            assert n <= 2, (team, pos, n)


def test_smart_place_allows_third_after_pick_10():
    rows = [_player(i, "SS", "HIT", age=28, ab=500) for i in range(1, 100)]
    for i in range(100, 400):
        rows.append(_player(i, "OF", "HIT", age=28, ab=400))
    board = annotate(smart_place(majors_pool(rows)))
    team1 = [p for p in board if p["team"] == 1 and p["name"]]
    ss = [p for p in team1 if primary_hit_pos(p) == "SS"]
    later = [p for p in ss if p["round"] > 10]
    assert len([p for p in ss if p["round"] <= 10]) <= 2
    assert later, "third SS should be legal after pick 10"


def test_youth_boost_and_jitter():
    assert youth_score(50, 22, 50) < youth_score(50, 30, 50)
    assert youth_score(50, 22, 50) < 45
    assert youth_score(200, 21, 200) < 200
    assert youth_score(50, 34, 50) > 50
    assert youth_score(50, 34, 50) > youth_score(50, 28, 50)
    assert youth_score(50, 33, 50) > youth_score(50, 32, 50)
    assert youth_score(200, 35, 200) > 200
    rows = []
    for i in range(1, 40):
        if i == 8:
            rows.append(_player(8, "OF", "HIT", age=35, ab=400, name="Old"))
        elif i == 10:
            rows.append(_player(10, "OF", "HIT", age=27, ab=400, name="Prime"))
        elif i == 12:
            rows.append(_player(12, "OF", "HIT", age=21, ab=400, name="Kid"))
        else:
            rows.append(_player(i, "OF", "HIT", age=28, ab=400))
    board = annotate(smart_place(majors_pool(rows)))
    by_name = {p["name"]: p for p in board if p["name"]}
    assert by_name["Kid"]["i"] < by_name["Prime"]["i"] < by_name["Old"]["i"]
    deep = []
    for i in range(1, 220):
        if i == 165:
            deep.append(_player(165, "OF", "HIT", age=32, ab=400, name="DeepOld"))
        elif i == 180:
            deep.append(_player(180, "OF", "HIT", age=22, ab=400, name="DeepKid"))
        else:
            deep.append(_player(i, "OF", "HIT", age=28, ab=400))
    deep_board = annotate(smart_place(majors_pool(deep)))
    deep_names = {p["name"]: p for p in deep_board if p["name"]}
    assert deep_names["DeepKid"]["i"] < deep_names["DeepOld"]["i"]
    rows = [_player(i, "OF", "HIT", age=24, ab=400) for i in range(1, 40)]
    jittered = jitter_ranks(rows, rng=random.Random(3))
    assert len(jittered) == 39
    moved = sum(1 for score, p in jittered if abs(score - p["rank"]) > 0.05)
    assert moved >= 20


def test_live_board_ab_cutoff_and_caps():
    from bb_data import load_universe
    snake, pool = snake_board_from_universe(load_universe())
    names = {p["name"] for p in pool}
    assert "Shohei Ohtani" in names
    assert "Jesús Made" not in names
    assert "Walker Jenkins" not in names
    for p in pool:
        if is_pure_pitcher(p):
            assert float(p.get("ip") or 0) > 50, p["name"]
        else:
            assert int(p.get("ab") or 0) >= 130, p["name"]
    for team in range(1, TEAMS + 1):
        first10 = [p for p in snake if p["team"] == team and p["round"] <= 10 and p["name"]]
        counts = Counter(primary_hit_pos(p) for p in first10 if primary_hit_pos(p))
        for pos, n in counts.items():
            assert n <= 2, (team, pos, n)
    by_name = {p["name"]: p for p in snake if p.get("name")}
    # Youth + old: Chourio and Skubal draft before Judge (34).
    if "Jackson Chourio" in by_name and "Aaron Judge" in by_name:
        assert by_name["Jackson Chourio"]["i"] < by_name["Aaron Judge"]["i"]
    if "Tarik Skubal" in by_name and "Aaron Judge" in by_name:
        assert by_name["Tarik Skubal"]["i"] < by_name["Aaron Judge"]["i"]
    if "Aaron Judge" in by_name:
        assert by_name["Aaron Judge"]["i"] >= 16


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    for fn in tests:
        fn()
        print("ok", fn.__name__)
    print(f"{len(tests)} tests passed")
