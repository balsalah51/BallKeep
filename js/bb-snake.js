(function () {
  var dataEl = document.getElementById("snake-data");
  if (!dataEl) return;
  var data;
  try {
    data = JSON.parse(dataEl.textContent || "{}");
  } catch (err) {
    return;
  }
  var TEAMS = data.teams || 30;
  var ROUNDS = data.rounds || 19;
  var RED_SLOT = data.redSlot || 10;
  var PINK_SLOT = data.pinkSlot || 28;
  var YOUTH_AGE = data.youthAge || 26;
  var YOUTH_PER = data.youthPerYear || 0.06;
  var YOUTH_CAP = data.youthCap || 0.30;
  var OLD_AGE = data.oldAge || 30;
  var OLD_PER = data.oldPerYear || 0.08;
  var OLD_CAP = data.oldCap || 0.40;
  var VET_AGE = data.vetAge || 33;
  var VET_PER = data.vetPerYear || 0.14;
  var VET_CAP = data.vetCap || 0.42;
  var LINEUP_PICKS = data.lineupPicks || 10;
  var MAX_SAME = data.maxSame || 2;
  var HITTER_POS = { C: 1, "1B": 1, "2B": 1, "3B": 1, SS: 1, OF: 1, DH: 1 };
  var HIT_SLOTS = { C: 1, "1B": 1, "2B": 1, "3B": 1, SS: 1, OF: 1, UTIL: 1 };
  var pool = (data.pool || []).map(function (p) { return Object.assign({}, p); });
  var players = data.players || [];
  var byI = {};
  players.forEach(function (p) { byI[p.i] = p; });
  var slots = data.slots || [];
  var windowN = data.window || 3;
  var clickOn = false;
  var picked = [];

  function $(sel) { return document.querySelector(sel); }
  function hueGrid() { return document.querySelector('.snake-grid[data-board="hue"]'); }
  function inkGrid() { return document.querySelector('.snake-grid[data-board="ink"]'); }

  function roundGoesForward(rnd) {
    if (rnd <= 1) return true;
    if (rnd === 2 || rnd === 3) return false;
    return (rnd - 3) % 2 === 1;
  }

  function pickLabel(overall) {
    var rnd = Math.floor((overall - 1) / TEAMS) + 1;
    var col = ((overall - 1) % TEAMS) + 1;
    return rnd + "." + String(col).padStart(2, "0");
  }

  function teamForOverall(overall) {
    var rnd = Math.floor((overall - 1) / TEAMS) + 1;
    var col = ((overall - 1) % TEAMS) + 1;
    return roundGoesForward(rnd) ? col : (TEAMS - col + 1);
  }

  function hueFor(overall) {
    function inWin(slot) {
      for (var rnd = 1; rnd <= ROUNDS; rnd++) {
        var col = roundGoesForward(rnd) ? slot : (TEAMS - slot + 1);
        var ov = (rnd - 1) * TEAMS + col;
        if (Math.abs(ov - overall) <= windowN) return true;
      }
      return false;
    }
    if (inWin(RED_SLOT)) return "red";
    if (inWin(PINK_SLOT)) return "pink";
    return "";
  }

  function shortName(name) {
    var n = String(name || "").replace(/\s+(Jr\.?|Sr\.?|III|II|IV)$/i, "").trim();
    var parts = n.split(/\s+/);
    return parts.length ? parts[parts.length - 1] : (name || "");
  }

  function primaryHitPos(p) {
    var raw = String(p.pos || "").toUpperCase();
    var parts = raw.split(/[\/,\s]+/).filter(Boolean);
    var alias = { LF: "OF", CF: "OF", RF: "OF" };
    var i, tag;
    for (i = 0; i < parts.length; i++) {
      tag = alias[parts[i]] || parts[i];
      if (HITTER_POS[tag]) return tag;
    }
    var elig = p.elig || [];
    var order = ["C", "1B", "2B", "3B", "SS", "OF"];
    for (i = 0; i < order.length; i++) {
      if (elig.indexOf(order[i]) >= 0) return order[i];
    }
    return "";
  }

  function hasElig(p, tag) {
    var elig = p.elig || [];
    for (var i = 0; i < elig.length; i++) if (elig[i] === tag) return true;
    return false;
  }

  function isHitter(p) {
    var elig = p.elig || [];
    for (var i = 0; i < elig.length; i++) if (HIT_SLOTS[elig[i]]) return true;
    return !!HITTER_POS[primaryHitPos(p)];
  }

  function youthScore(rank, age) {
    var score = Number(rank);
    var ageN = Number(age);
    if (!isFinite(ageN)) ageN = 27;
    var young = Math.max(0, YOUTH_AGE - ageN);
    score = score * (1 - Math.min(YOUTH_CAP, young * YOUTH_PER));
    var oldYears = Math.max(0, ageN - (OLD_AGE - 1));
    score = score * (1 + Math.min(OLD_CAP, oldYears * OLD_PER));
    if (ageN >= VET_AGE) {
      var vetYears = Math.max(0, ageN - (VET_AGE - 1));
      score = score * (1 + Math.min(VET_CAP, vetYears * VET_PER));
    }
    return score;
  }

  function jittered(list) {
    var scored = list.map(function (p) {
      var rank = Number(p.rank) || 1;
      var pct = 0.01 + Math.random() * 0.09;
      var sign = Math.random() < 0.5 ? -1 : 1;
      return { score: rank * (1 + sign * pct), p: p };
    });
    scored.sort(function (a, b) { return a.score - b.score; });
    return scored;
  }

  function newState() {
    return { n: 0, hitters: 0, sp: 0, rp: 0, pos: {} };
  }

  function hitOk(state, p, rnd) {
    var hp = primaryHitPos(p);
    if (!(isHitter(p) && state.hitters < 9)) return false;
    if (rnd <= LINEUP_PICKS && HITTER_POS[hp] && (state.pos[hp] || 0) >= MAX_SAME) return false;
    return true;
  }

  function canTake(state, p, rnd) {
    return hitOk(state, p, rnd) || (hasElig(p, "SP") && state.sp < 5) || (hasElig(p, "RP") && state.rp < 5);
  }

  function applyTake(state, p, rnd) {
    var hp = primaryHitPos(p);
    if (hitOk(state, p, rnd)) {
      state.hitters += 1;
      if (hp) state.pos[hp] = (state.pos[hp] || 0) + 1;
    } else if (hasElig(p, "SP") && state.sp < 5) {
      state.sp += 1;
    } else if (hasElig(p, "RP") && state.rp < 5) {
      state.rp += 1;
    }
    state.n += 1;
  }

  function smartPlace(src, doJitter) {
    var ordered;
    if (doJitter) ordered = jittered(src);
    else {
      ordered = src.map(function (p) {
        return { score: Number(p.rank) || 1, p: p };
      });
      ordered.sort(function (a, b) { return a.score - b.score; });
    }
    var remaining = ordered.map(function (row) {
      var p = Object.assign({}, row.p);
      p.draft = youthScore(row.score, p.age);
      return p;
    });
    remaining.sort(function (a, b) {
      return a.draft - b.draft || (a.rank || 0) - (b.rank || 0);
    });
    var states = {};
    var t;
    for (t = 1; t <= TEAMS; t++) states[t] = newState();
    var used = {};
    var placed = [];
    var total = TEAMS * ROUNDS;
    var ov, rnd, col, team, pick, k, p, key;
    for (ov = 1; ov <= total; ov++) {
      rnd = Math.floor((ov - 1) / TEAMS) + 1;
      col = ((ov - 1) % TEAMS) + 1;
      team = roundGoesForward(rnd) ? col : (TEAMS - col + 1);
      pick = null;
      for (k = 0; k < remaining.length; k++) {
        p = remaining[k];
        key = p.key || p.name;
        if (used[key]) continue;
        if (canTake(states[team], p, rnd)) { pick = p; break; }
      }
      if (pick) {
        applyTake(states[team], pick, rnd);
        used[pick.key || pick.name] = true;
        remaining = remaining.filter(function (q) {
          return (q.key || q.name) !== (pick.key || pick.name);
        });
        placed.push(annotatePick(pick, ov));
      } else {
        placed.push(annotatePick({ empty: true, name: "", pos: "", elig: [], key: "" }, ov));
      }
    }
    return placed;
  }

  function annotatePick(row, i) {
    var empty = !!(row.empty || !row.name);
    var rnd = Math.floor((i - 1) / TEAMS) + 1;
    var col = ((i - 1) % TEAMS) + 1;
    return {
      i: i,
      pick: pickLabel(i),
      round: rnd,
      col: col,
      team: teamForOverall(i),
      hue: hueFor(i),
      name: empty ? "" : row.name,
      short: empty ? "" : (row.short || shortName(row.name)),
      pos: empty ? "" : (row.pos || ""),
      elig: empty ? [] : (row.elig || []),
      key: empty ? "" : (row.key || ""),
      age: row.age || "",
      rank: row.rank || i,
      empty: empty
    };
  }

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c];
    });
  }

  function cellHtml(p, colored) {
    if (!p || p.empty || !p.name) return '<div class="snake-cell is-empty"></div>';
    var hue = colored ? p.hue : "";
    var hueCls = hue ? (" hue-" + hue) : " hue-ink";
    var inner = '<span class="snake-pick">' + esc(p.pick) + "</span>" +
      '<span class="snake-name">' + esc(p.short || shortName(p.name)) + "</span>" +
      '<span class="snake-pos">' + esc(p.pos || "") + "</span>";
    var title = 'title="' + esc(p.pick + " " + p.name + " " + (p.pos || "")) + '"';
    if (!colored) return '<div class="snake-cell' + hueCls + '" ' + title + ">" + inner + "</div>";
    return '<button type="button" class="snake-cell' + hueCls + '" data-i="' + p.i +
      '" data-hue="' + esc(hue) + '" data-key="' + esc(p.key) + '" ' + title + ">" + inner + "</button>";
  }

  function gridHtml(list, colored, boardId) {
    var head = '<div class="snake-lab"></div>';
    var t, cls;
    for (t = 1; t <= TEAMS; t++) {
      cls = t === RED_SLOT ? " is-red" : t === PINK_SLOT ? " is-pink" : "";
      head += '<div class="snake-lab' + cls + '">' + t + "</div>";
    }
    var byTeamRound = {};
    list.forEach(function (p) {
      byTeamRound[p.round + ":" + p.team] = p;
    });
    var body = "";
    var rnd, col, team, p;
    for (rnd = 1; rnd <= ROUNDS; rnd++) {
      body += '<div class="snake-lab">R' + rnd + "</div>";
      for (t = 1; t <= TEAMS; t++) {
        p = byTeamRound[rnd + ":" + t];
        body += cellHtml(p, colored);
      }
    }
    return '<div class="snake-grid" data-board="' + boardId + '" data-colored="' + (colored ? 1 : 0) + '">' +
      head + body + "</div>";
  }

  function paintBoards(list) {
    players = list;
    byI = {};
    players.forEach(function (p) { byI[p.i] = p; });
    var ink = inkGrid();
    var hue = hueGrid();
    var inkWrap = ink && ink.parentNode;
    var hueWrap = hue && hue.parentNode;
    if (inkWrap) inkWrap.innerHTML = gridHtml(list, false, "ink");
    if (hueWrap) hueWrap.innerHTML = gridHtml(list, true, "hue");
    bindHueGrid();
    picked = [];
    toggleClickMode(clickOn);
  }

  function canFill(slot, elig) {
    elig = elig || [];
    for (var i = 0; i < elig.length; i++) if (elig[i] === slot) return true;
    return false;
  }

  function fillRoster(src) {
    var unused = src.slice();
    var i, j, t;
    for (i = unused.length - 1; i > 0; i--) {
      j = Math.floor(Math.random() * (i + 1));
      t = unused[i];
      unused[i] = unused[j];
      unused[j] = t;
    }
    var taken = {};
    var roster = [];
    slots.forEach(function (slot) {
      var pick = null;
      for (var k = 0; k < unused.length; k++) {
        var p = unused[k];
        var key = p.key || p.name;
        if (taken[key] || !p.name) continue;
        if (canFill(slot, p.elig)) {
          pick = p;
          break;
        }
      }
      roster.push({ slot: slot, player: pick });
      if (pick) {
        taken[pick.key || pick.name] = true;
        unused = unused.filter(function (p) {
          return (p.key || p.name) !== (pick.key || pick.name);
        });
      }
    });
    return roster;
  }

  function placeClicks(list) {
    var roster = slots.map(function (slot) { return { slot: slot, player: null }; });
    var extra = [];
    list.forEach(function (p) {
      var placed = false;
      for (var i = 0; i < roster.length; i++) {
        if (roster[i].player) continue;
        if (canFill(roster[i].slot, p.elig)) {
          roster[i].player = p;
          placed = true;
          break;
        }
      }
      if (!placed) extra.push(p);
    });
    if (extra.length) roster.push({ slot: "BENCH", player: extra });
    return roster;
  }

  function paintRoster(ol, roster) {
    ol.innerHTML = "";
    roster.forEach(function (row) {
      var li = document.createElement("li");
      if (row.slot === "BENCH" && Array.isArray(row.player)) {
        li.textContent = "BENCH — " + row.player.map(function (p) {
          return p.name + " " + (p.pos || "");
        }).join(", ");
        ol.appendChild(li);
        return;
      }
      var p = row.player;
      li.textContent = p ? (row.slot + "  " + p.name + "  " + (p.pos || "")) : (row.slot + "  —");
      if (!p) li.className = "is-empty";
      ol.appendChild(li);
    });
  }

  function roll() {
    var red = players.filter(function (p) { return p.hue === "red" && p.name; });
    var pink = players.filter(function (p) { return p.hue === "pink" && p.name; });
    var box = $("#snake-viz");
    if (box) box.hidden = false;
    paintRoster($("#snake-team-red ol"), fillRoster(red));
    paintRoster($("#snake-team-pink ol"), fillRoster(pink));
  }

  function shuffleRanks() {
    if (!pool.length) return;
    paintBoards(smartPlace(pool, true));
  }

  function locksFrom(list) {
    var locked = {};
    var hi = players.length;
    list.forEach(function (p) {
      var start = Math.max(1, p.i - windowN);
      var end = Math.min(hi, p.i + windowN);
      for (var n = start; n <= end; n++) {
        if (n !== p.i) locked[n] = true;
      }
    });
    return locked;
  }

  function paintClick() {
    var grid = hueGrid();
    if (!grid) return;
    var pickedSet = {};
    picked.forEach(function (p) { pickedSet[p.i] = true; });
    var locked = locksFrom(picked);
    grid.querySelectorAll(".snake-cell[data-i]").forEach(function (cell) {
      var i = Number(cell.getAttribute("data-i"));
      cell.classList.toggle("is-picked", !!pickedSet[i]);
      cell.classList.toggle("is-locked", !!locked[i]);
      cell.disabled = !!locked[i];
    });
    var box = $("#snake-list-box");
    var clear = $("#snake-clear");
    if (box) box.hidden = picked.length === 0;
    if (clear) clear.hidden = picked.length === 0;
    if (picked.length) paintRoster($("#snake-list ol"), placeClicks(picked));
  }

  function toggleClickMode(on) {
    clickOn = on;
    var btn = $("#snake-click");
    if (btn) btn.setAttribute("aria-pressed", on ? "true" : "false");
    var grid = hueGrid();
    if (grid) grid.classList.toggle("is-picking", on);
    if (!on) return;
    paintClick();
  }

  function onCell(cell) {
    if (!clickOn) return;
    if (cell.disabled || cell.classList.contains("is-locked")) return;
    var i = Number(cell.getAttribute("data-i"));
    var p = byI[i];
    if (!p || !p.name) return;
    var idx = -1;
    for (var k = 0; k < picked.length; k++) if (picked[k].i === i) { idx = k; break; }
    if (idx >= 0) picked.splice(idx, 1);
    else picked.push(p);
    paintClick();
  }

  function bindHueGrid() {
    var grid = hueGrid();
    if (!grid || grid.getAttribute("data-bound") === "1") return;
    grid.setAttribute("data-bound", "1");
    grid.addEventListener("click", function (e) {
      var cell = e.target && e.target.closest && e.target.closest(".snake-cell[data-i]");
      if (!cell || cell.closest('.snake-grid[data-board="hue"]') !== grid) return;
      onCell(cell);
    });
  }

  var rollBtn = $("#snake-roll");
  if (rollBtn) rollBtn.addEventListener("click", roll);
  var shuffleBtn = $("#snake-shuffle");
  if (shuffleBtn) shuffleBtn.addEventListener("click", shuffleRanks);
  var clickBtn = $("#snake-click");
  if (clickBtn) {
    clickBtn.addEventListener("click", function () {
      toggleClickMode(!clickOn);
    });
  }
  var clearBtn = $("#snake-clear");
  if (clearBtn) {
    clearBtn.addEventListener("click", function () {
      picked = [];
      paintClick();
    });
  }
  bindHueGrid();
})();
