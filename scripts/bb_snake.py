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
    n = len(rows)
    red = window_ranks(slot_picks(RED_SLOT), hi=n)
    pink = window_ranks(slot_picks(PINK_SLOT), hi=n) - red
    out = []
    for i, row in enumerate(rows, 1):
        rnd = (i - 1) // TEAMS + 1
        col = (i - 1) % TEAMS + 1
        team = col if round_goes_forward(rnd) else (TEAMS - col + 1)
        rec = {
            "i": i,
            "pick": pick_label(i),
            "round": rnd,
            "col": col,
            "team": team,
            "hue": hue_for_overall(i, red, pink),
            "name": row.get("name") or "",
            "short": short_name(row.get("name") or ""),
            "pos": row.get("pos") or "",
            "pos_full": row.get("pos_full") or row.get("pos") or "",
            "team_mlb": row.get("team") or "",
            "group": row.get("group") or "",
            "elig": eligibility(row),
            "key": row.get("key") or "",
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
    if not p:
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


def room_body(players: list[dict]) -> str:
    data = payload_json(players)
    return f"""
    <p class="kicker room-kicker">30 · 3RR</p>
    <p class="room-fmt">C 1 2 3 SS OF OF OF Util · 5 SP 5 RP</p>
    <section class="snake-sheet" aria-label="Snake">
      {grid_html(players, False, "ink")}
    </section>
    <section class="snake-sheet snake-sheet-hue" aria-label="1.10 and 1.28">
      {grid_html(players, True, "hue")}
    </section>
    <div class="snake-tools">
      <button type="button" class="snake-btn" id="snake-roll">Roll 1.10 / 1.28</button>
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


def payload_json(players: list[dict]) -> str:
    slim = [
        {
            "i": p["i"],
            "pick": p["pick"],
            "hue": p["hue"],
            "name": p["name"],
            "pos": p["pos"],
            "elig": p["elig"],
            "key": p["key"],
        }
        for p in players
    ]
    return json.dumps({
        "teams": TEAMS,
        "rounds": ROUNDS,
        "window": WINDOW,
        "redSlot": RED_SLOT,
        "pinkSlot": PINK_SLOT,
        "slots": list(ROSTER_SLOTS),
        "players": slim,
    }, separators=(",", ":")).replace("<", "\\u003c")
