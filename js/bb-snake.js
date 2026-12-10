(function () {
  var dataEl = document.getElementById("snake-data");
  if (!dataEl) return;
  var data;
  try {
    data = JSON.parse(dataEl.textContent || "{}");
  } catch (err) {
    return;
  }
  var players = data.players || [];
  var byI = {};
  players.forEach(function (p) { byI[p.i] = p; });
  var slots = data.slots || [];
  var windowN = data.window || 3;
  var clickOn = false;
  var picked = [];

  function $(sel) { return document.querySelector(sel); }
  function hueGrid() { return document.querySelector('.snake-grid[data-board="hue"]'); }

  function canFill(slot, elig) {
    elig = elig || [];
    for (var i = 0; i < elig.length; i++) if (elig[i] === slot) return true;
    return false;
  }

  function fillRoster(pool) {
    var unused = pool.slice();
    for (var i = unused.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = unused[i];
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
        if (taken[key]) continue;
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
    var red = players.filter(function (p) { return p.hue === "red"; });
    var pink = players.filter(function (p) { return p.hue === "pink"; });
    var box = $("#snake-viz");
    if (box) box.hidden = false;
    paintRoster($("#snake-team-red ol"), fillRoster(red));
    paintRoster($("#snake-team-pink ol"), fillRoster(pink));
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
    if (!p) return;
    var idx = -1;
    for (var k = 0; k < picked.length; k++) if (picked[k].i === i) { idx = k; break; }
    if (idx >= 0) picked.splice(idx, 1);
    else picked.push(p);
    paintClick();
  }

  var rollBtn = $("#snake-roll");
  if (rollBtn) rollBtn.addEventListener("click", roll);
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
  var grid = hueGrid();
  if (grid) {
    grid.addEventListener("click", function (e) {
      var cell = e.target && e.target.closest && e.target.closest(".snake-cell[data-i]");
      if (!cell || cell.closest('.snake-grid[data-board="hue"]') !== grid) return;
      onCell(cell);
    });
  }
})();
