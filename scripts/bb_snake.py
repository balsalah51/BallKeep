"""30-team BaseKeep snake board: 3RR, 1.10 red / 1.28 pink windows."""
from __future__ import annotations

import html
import json
import random
import re

TEAMS = 30
ROUNDS = 19
WINDOW = 3
RED_SLOT = 10
PINK_SLOT = 28
REVERSAL_ROUND = 3
ROSTER_SLOTS = (
    "C", "1B", "2B", "3B", "SS", "OF", "OF", "OF", "UTIL",
    "SP", "SP", "SP", "SP", "SP",
    "RP", "RP", "RP", "RP", "RP",
)
HIT_SLOTS = {"C", "1B", "2B", "3B", "SS", "OF", "UTIL"}
ARM_SLOTS = {"SP", "RP"}
HITTER_POS = ("C", "1B", "2B", "3B", "SS", "OF", "DH")
MIN_AB = 130
MIN_IP = 50.0
YOUTH_TOP = 145
YOUTH_AGE = 26
YOUTH_PER_YEAR = 0.06
YOUTH_CAP = 0.30
OLD_AGE = 30
OLD_PER_YEAR = 0.08
OLD_CAP = 0.40
VET_AGE = 33
VET_PER_YEAR = 0.14
VET_CAP = 0.42
LINEUP_PICKS = 10
MAX_SAME_HIT = 2
JITTER_LO = 0.01
JITTER_HI = 0.10


def round_goes_forward(rnd: int, reversal_round: int = REVERSAL_ROUND) -> bool:
    """R1 forward, R2 and R3 reverse, then snake from R4."""
    if rnd <= 1:
        return True
    if rnd == 2 or rnd == reversal_round:
        return False
    return (rnd - reversal_round) % 2 == 1


def pick_in_round(slot: int, rnd: int, teams: int = TEAMS) -> int:
    if round_goes_forward(rnd):
        return slot
    return teams - slot + 1


def overall_pick(slot: int, rnd: int, teams: int = TEAMS) -> int:
    return (rnd - 1) * teams + pick_in_round(slot, rnd, teams)


def pick_label(overall: int, teams: int = TEAMS) -> str:
    rnd = (overall - 1) // teams + 1
    col = (overall - 1) % teams + 1
    return f"{rnd}.{col:02d}"


def slot_picks(slot: int, rounds: int = ROUNDS, teams: int = TEAMS) -> list[int]:
    return [overall_pick(slot, rnd, teams) for rnd in range(1, rounds + 1)]


def window_ranks(picks: list[int], window: int = WINDOW, lo: int = 1, hi: int | None = None) -> set[int]:
    out: set[int] = set()
    cap = hi if hi is not None else max(picks)
    for p in picks:
        start = max(lo, p - window)
        end = min(cap, p + window)
        out.update(range(start, end + 1))
    return out


def hue_for_overall(overall: int, red: set[int], pink: set[int]) -> str:
    if overall in red:
        return "red"
    if overall in pink:
        return "pink"
    return ""


def short_name(name: str) -> str:
    n = re.sub(r"\s+(Jr\.?|Sr\.?|III|II|IV)$", "", name or "", flags=re.I).strip()
    parts = n.split()
    return parts[-1] if parts else (name or "")


def eligibility(row: dict) -> list[str]:
    raw = (row.get("pos_full") or row.get("pos") or "").upper()
    parts = {p for p in re.split(r"[/,\s]+", raw) if p}
    group = (row.get("group") or "").upper()
    tags: set[str] = set()
    if "C" in parts:
        tags.add("C")
    if "1B" in parts:
        tags.add("1B")
    if "2B" in parts:
        tags.add("2B")
    if "3B" in parts:
        tags.add("3B")
    if "SS" in parts:
        tags.add("SS")
    if parts & {"OF", "LF", "CF", "RF"}:
        tags.add("OF")
    if "INF" in parts:
        tags.update({"1B", "2B", "3B", "SS"})
    if "SP" in parts or group in {"SP", "UT"}:
        tags.add("SP")
    if "RP" in parts or group == "RP":
        tags.add("RP")
    if "P" in parts and "SP" not in tags and "RP" not in tags:
        if group == "RP":
            tags.add("RP")
        else:
            tags.add("SP")
    if group in {"HIT", "UT"} or "DH" in parts or (tags & HIT_SLOTS):
        tags.add("UTIL")
    return sorted(tags)


def adjacent_lock(overall: int, window: int = WINDOW, lo: int = 1, hi: int = TEAMS * ROUNDS) -> set[int]:
    return window_ranks([overall], window=window, lo=lo, hi=hi) - {overall}


def can_fill(slot: str, elig: list[str] | set[str]) -> bool:
    return slot in set(elig)


def _fnum(v, default=0.0) -> float:
    try:
        if v in (None, ""):
            return default
        return float(v)
    except (TypeError, ValueError):
        return default


def is_pure_pitcher(row: dict) -> bool:
    group = (row.get("group") or "").upper()
    if group == "UT":
        return False
    if group in {"SP", "RP"}:
        return True
    raw = (row.get("pos_full") or row.get("pos") or "").upper()
    parts = {p for p in re.split(r"[/,\s]+", raw) if p}
    hit = parts & {"C", "1B", "2B", "3B", "SS", "OF", "LF", "CF", "RF", "DH", "INF"}
    arm = parts & {"SP", "RP", "P"}
    return bool(arm) and not hit


def board_eligible(row: dict) -> bool:
    """Hitters need 130 career MLB AB. Pure pitchers need 50 IP (they have no AB)."""
    ab = int(_fnum(row.get("ab")))
    ip = _fnum(row.get("ip"))
    if ab >= MIN_AB:
        return True
    if is_pure_pitcher(row) and ip > MIN_IP:
        return True
    return False


def primary_hit_pos(row: dict) -> str:
    raw = (row.get("pos_full") or row.get("pos") or "").upper()
    parts = [p for p in re.split(r"[/,\s]+", raw) if p]
    alias = {"LF": "OF", "CF": "OF", "RF": "OF"}
    for p in parts:
        tag = alias.get(p, p)
        if tag in HITTER_POS:
            return tag
    elig = row.get("elig") or eligibility(row)
    for tag in HITTER_POS:
        if tag == "DH":
            continue
        if tag in elig:
            return tag
    return ""


def youth_score(rank: float, age, board_rank: int | None = None) -> float:
    """Younger names rank better on the whole board; 30+ slide down; 33+ extra."""
    score = float(rank)
    age_n = _fnum(age, 27.0)
    young = max(0.0, YOUTH_AGE - age_n)
    bump = min(YOUTH_CAP, young * YOUTH_PER_YEAR)
    score *= 1.0 - bump
    old_years = max(0.0, age_n - (OLD_AGE - 1))
    score *= 1.0 + min(OLD_CAP, old_years * OLD_PER_YEAR)
    if age_n >= VET_AGE:
        vet_years = max(0.0, age_n - (VET_AGE - 1))
        score *= 1.0 + min(VET_CAP, vet_years * VET_PER_YEAR)
    return score


def jitter_ranks(players: list[dict], rng: random.Random | None = None) -> list[tuple[float, dict]]:
    rng = rng or random.Random()
    scored = []
    for i, p in enumerate(players, 1):
        rank = _fnum(p.get("rank"), i)
        pct = rng.uniform(JITTER_LO, JITTER_HI)
        sign = -1.0 if rng.random() < 0.5 else 1.0
        scored.append((rank * (1.0 + sign * pct), p))
    scored.sort(key=lambda kv: kv[0])
    return scored


def _new_team_state() -> dict:
    return {"n": 0, "hitters": 0, "sp": 0, "rp": 0, "pos": {}}


def _hit_ok(state: dict, row: dict, rnd: int) -> bool:
    elig = set(row.get("elig") or eligibility(row))
    hp = primary_hit_pos(row)
    is_hit = bool(elig & HIT_SLOTS) or hp in HITTER_POS
    if not (is_hit and state["hitters"] < 9):
        return False
    if rnd <= LINEUP_PICKS and hp in HITTER_POS and state["pos"].get(hp, 0) >= MAX_SAME_HIT:
        return False
    return True


def team_can_take(state: dict, row: dict, rnd: int = 1) -> bool:
    elig = set(row.get("elig") or eligibility(row))
    hit_ok = _hit_ok(state, row, rnd)
    sp_ok = "SP" in elig and state["sp"] < 5
    rp_ok = "RP" in elig and state["rp"] < 5
    return hit_ok or sp_ok or rp_ok


def team_apply(state: dict, row: dict, rnd: int = 1) -> str:
    """Record the pick. Returns the slot group used: HIT, SP, or RP."""
    elig = set(row.get("elig") or eligibility(row))
    hp = primary_hit_pos(row)
    if _hit_ok(state, row, rnd):
        state["hitters"] += 1
        if hp:
            state["pos"][hp] = state["pos"].get(hp, 0) + 1
        state["n"] += 1
        return "HIT"
    if "SP" in elig and state["sp"] < 5:
        state["sp"] += 1
        state["n"] += 1
        return "SP"
    if "RP" in elig and state["rp"] < 5:
        state["rp"] += 1
        state["n"] += 1
        return "RP"
    state["n"] += 1
    return ""


def smart_place(players: list[dict], rng: random.Random | None = None, jitter: bool = False) -> list[dict]:
    """30-team BPA snake: max 2 of a hitter pos until a 10-man lineup, youth bump in top 145."""
    if jitter:
        ordered = jitter_ranks(players, rng)
    else:
        ordered = [(_fnum(p.get("rank"), i), p) for i, p in enumerate(players, 1)]
        ordered.sort(key=lambda kv: kv[0])
    remaining = [
        {**p, "rank": p.get("rank") or i, "draft": youth_score(score, p.get("age"), int(p.get("rank") or i))}
        for i, (score, p) in enumerate(ordered, 1)
    ]
    remaining.sort(key=lambda p: (p["draft"], p.get("rank") or 0, p.get("name") or ""))
    states = {t: _new_team_state() for t in range(1, TEAMS + 1)}
    placed: list[dict] = []
    used: set[str] = set()
    total = TEAMS * ROUNDS
    for overall in range(1, total + 1):
        rnd = (overall - 1) // TEAMS + 1
        col = (overall - 1) % TEAMS + 1
        team = col if round_goes_forward(rnd) else (TEAMS - col + 1)
        pick = None
        for p in remaining:
            key = p.get("key") or p.get("name")
            if key in used:
                continue
            if team_can_take(states[team], p, rnd):
                pick = p
                break
        if pick:
            team_apply(states[team], pick, rnd)
            used.add(pick.get("key") or pick.get("name"))
            remaining = [p for p in remaining if (p.get("key") or p.get("name")) not in used]
            placed.append(pick)
        else:
            placed.append({"key": "", "name": "", "pos": "", "elig": [], "empty": True})
    return placed


def majors_pool(keep: list[dict], extra: list[dict] | None = None) -> list[dict]:
    """Keep order first, then extra majors-eligible names, ranked 1..N."""
    out = []
    seen = set()
    for r in list(keep) + list(extra or []):
        key = r.get("key") or (r.get("name") or "").lower()
        if not key or key in seen:
            continue
        rec = dict(r)
        rec["key"] = key
        rec["elig"] = rec.get("elig") or eligibility(rec)
        if not board_eligible(rec):
            continue
        seen.add(key)
        rec["rank"] = len(out) + 1
        out.append(rec)
    return out


def snake_board_from_universe(universe: dict) -> tuple[list[dict], list[dict]]:
    from mlb_deep import attach_career, index_people, load_cache

    cache = load_cache()
    by_key = index_people(cache)
    attached = []
    for r in list(universe.get("keep") or []) + list(universe.get("lineup") or []) + list(universe.get("pitchers") or []):
        attached.append(attach_career(dict(r), cache, by_key))
    pool = majors_pool(attached)
    placed = annotate(smart_place(pool))
    return placed, pool


def fill_roster(players: list[dict], rng: random.Random | None = None) -> list[dict]:
    """Greedy slot fill. Scarce positions first, random order inside the pool."""
    rng = rng or random.Random()
    unused = list(players)
    rng.shuffle(unused)
    taken: set[str] = set()
    roster = []
    for slot in ROSTER_SLOTS:
        pick = None
        for p in unused:
            key = p.get("key") or p.get("name")
            if key in taken:
                continue
            if can_fill(slot, p.get("elig") or []):
                pick = p
                break
        roster.append({"slot": slot, "player": pick})
        if pick:
            taken.add(pick.get("key") or pick.get("name"))
            unused = [p for p in unused if (p.get("key") or p.get("name")) not in taken]
    return roster


def place_clicks(players: list[dict]) -> list[dict]:
    """Assign clicked names to the first open matching slot, in click order."""
    roster = [{"slot": slot, "player": None} for slot in ROSTER_SLOTS]
    extra = []
    for p in players:
        placed = False
        for row in roster:
            if row["player"]:
                continue
            if can_fill(row["slot"], p.get("elig") or []):
                row["player"] = p
                placed = True
                break
        if not placed:
            extra.append(p)
    if extra:
        roster.append({"slot": "BENCH", "player": extra})
    return roster


def board_players(rows: list[dict], n: int = TEAMS * ROUNDS) -> list[dict]:
    out = []
    seen = set()
    for r in rows:
        key = r.get("key") or (r.get("name") or "").lower()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(r)
        if len(out) >= n:
            break
    return out


def annotate(rows: list[dict]) -> list[dict]:
    n = max(len(rows), TEAMS * ROUNDS)
    red = window_ranks(slot_picks(RED_SLOT), hi=n)
    pink = window_ranks(slot_picks(PINK_SLOT), hi=n) - red
    out = []
    for i, row in enumerate(rows, 1):
        rnd = (i - 1) // TEAMS + 1
        col = (i - 1) % TEAMS + 1
        team = col if round_goes_forward(rnd) else (TEAMS - col + 1)
        empty = bool(row.get("empty") or not (row.get("name") or "").strip())
        rec = {
            "i": i,
            "pick": pick_label(i),
            "round": rnd,
            "col": col,
            "team": team,
            "hue": hue_for_overall(i, red, pink),
            "name": "" if empty else (row.get("name") or ""),
            "short": "" if empty else short_name(row.get("name") or ""),
            "pos": "" if empty else (row.get("pos") or ""),
            "pos_full": "" if empty else (row.get("pos_full") or row.get("pos") or ""),
            "team_mlb": row.get("team") or "",
            "group": row.get("group") or "",
            "elig": [] if empty else (row.get("elig") or eligibility(row)),
            "key": "" if empty else (row.get("key") or ""),
            "age": row.get("age") or "",
            "ab": row.get("ab") or 0,
            "rank": row.get("rank") or i,
            "empty": empty,
        }
        out.append(rec)
    return out


def grid_by_round(players: list[dict]) -> list[list[dict | None]]:
    """Rows are rounds; columns are draft slots 1-30 (fixed, not pick order)."""
    rows: list[list[dict | None]] = []
    for rnd in range(1, ROUNDS + 1):
        by_team = {p["team"]: p for p in players if p["round"] == rnd}
        rows.append([by_team.get(t) for t in range(1, TEAMS + 1)])
    return rows


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def cell_html(p: dict | None, colored: bool) -> str:
    if not p or p.get("empty") or not p.get("name"):
        return '<div class="snake-cell is-empty"></div>'
    hue = p["hue"] if colored else ""
    hue_cls = f" hue-{esc(hue)}" if hue else " hue-ink"
    inner = (
        f'<span class="snake-pick">{esc(p["pick"])}</span>'
        f'<span class="snake-name">{esc(p["short"])}</span>'
        f'<span class="snake-pos">{esc(p["pos"])}</span>'
    )
    title = f'title="{esc(p["pick"])} {esc(p["name"])} {esc(p["pos"])}"'
    if not colored:
        return f'<div class="snake-cell{hue_cls}" {title}>{inner}</div>'
    return (
        f'<button type="button" class="snake-cell{hue_cls}" data-i="{p["i"]}" '
        f'data-hue="{esc(hue)}" data-key="{esc(p["key"])}" {title}>'
        f"{inner}</button>"
    )


def grid_html(players: list[dict], colored: bool, board_id: str) -> str:
    head = '<div class="snake-lab"></div>' + "".join(
        f'<div class="snake-lab{" is-red" if t == RED_SLOT else " is-pink" if t == PINK_SLOT else ""}">{t}</div>'
        for t in range(1, TEAMS + 1)
    )
    body = []
    for rnd, row in enumerate(grid_by_round(players), 1):
        cells = "".join(cell_html(p, colored) for p in row)
        body.append(f'<div class="snake-lab">R{rnd}</div>{cells}')
    return (
        f'<div class="snake-scroll"><div class="snake-grid" data-board="{esc(board_id)}" data-colored="{1 if colored else 0}">'
        f"{head}{''.join(body)}</div></div>"
    )


def room_dot_html() -> str:
    return '<p class="room-dot"><a href="n.html">thirty</a></p>'


def room_body(players: list[dict], pool: list[dict] | None = None) -> str:
    data = payload_json(players, pool)
    return f"""
    <p class="kicker room-kicker">30 · 3RR · smart</p>
    <p class="room-fmt">C 1 2 3 SS OF OF OF Util · 5 SP 5 RP · 130 AB / 50 IP · max 2 / pos through pick 10 · youth all ranks · lower 30+ · 33+ extra</p>
    <section class="snake-sheet" aria-label="Snake">
      {grid_html(players, False, "ink")}
    </section>
    <section class="snake-sheet snake-sheet-hue" aria-label="1.10 and 1.28">
      {grid_html(players, True, "hue")}
    </section>
    <div class="snake-tools">
      <button type="button" class="snake-btn" id="snake-roll">Roll 1.10 / 1.28</button>
      <button type="button" class="snake-btn" id="snake-shuffle">Shuffle ranks ±10%</button>
      <button type="button" class="snake-btn" id="snake-click" aria-pressed="false">Click names</button>
      <button type="button" class="snake-btn" id="snake-clear" hidden>Clear list</button>
    </div>
    <div class="snake-viz" id="snake-viz" hidden>
      <article class="snake-team hue-red" id="snake-team-red"><h2>1.10</h2><ol></ol></article>
      <article class="snake-team hue-pink" id="snake-team-pink"><h2>1.28</h2><ol></ol></article>
    </div>
    <div class="snake-viz" id="snake-list-box" hidden>
      <article class="snake-team hue-ink" id="snake-list"><h2>List</h2><ol></ol></article>
    </div>
    <script type="application/json" id="snake-data">{data}</script>
    """


def payload_json(players: list[dict], pool: list[dict] | None = None) -> str:
    slim = [
        {
            "i": p["i"],
            "pick": p["pick"],
            "hue": p["hue"],
            "name": p["name"],
            "pos": p["pos"],
            "elig": p["elig"],
            "key": p["key"],
            "age": p.get("age") or "",
            "rank": p.get("rank") or p["i"],
            "empty": bool(p.get("empty")),
        }
        for p in players
    ]
    pool_slim = [
        {
            "key": p.get("key") or "",
            "name": p.get("name") or "",
            "short": short_name(p.get("name") or ""),
            "pos": p.get("pos") or "",
            "elig": p.get("elig") or eligibility(p),
            "age": p.get("age") or "",
            "rank": p.get("rank") or i,
            "group": p.get("group") or "",
        }
        for i, p in enumerate(pool or [], 1)
    ]
    return json.dumps({
        "teams": TEAMS,
        "rounds": ROUNDS,
        "window": WINDOW,
        "redSlot": RED_SLOT,
        "pinkSlot": PINK_SLOT,
        "slots": list(ROSTER_SLOTS),
        "youthTop": YOUTH_TOP,
        "youthAge": YOUTH_AGE,
        "youthPerYear": YOUTH_PER_YEAR,
        "youthCap": YOUTH_CAP,
        "oldAge": OLD_AGE,
        "oldPerYear": OLD_PER_YEAR,
        "oldCap": OLD_CAP,
        "vetAge": VET_AGE,
        "vetPerYear": VET_PER_YEAR,
        "vetCap": VET_CAP,
        "lineupPicks": LINEUP_PICKS,
        "maxSame": MAX_SAME_HIT,
        "players": slim,
        "pool": pool_slim,
    }, separators=(",", ":")).replace("<", "\\u003c")
