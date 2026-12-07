(function () {
  const combos = window.DM_DATA.combos || [];
  const disruptions = window.DM_DATA.disruptions || {};
  const decklist = window.DM_DATA.decklist || "";

  const PICK_CARDS = [
    "Dark Magician", "Dark Magician Girl", "Magician's Rod", "Magicians' Souls",
    "Illusion of Chaos", "Timaeus the United Dragon", "Dark Magic Curtain", "Soul Servant",
    "Magician's Salvation", "Dark Magical Circle", "The Gaze of Timaeus", "The Eye of Timaeus",
    "Preparation of Rites", "Magicians' Combination", "WANTED: Seeker of Sinful Spoils",
    "Diabellstar the Black Witch", "Dark Magician Girl the Magician's Apprentice",
    "Shining Sarcophagus", "Dark Magician the Magician of Black Magic",
    "Gandora-G the Dragon of Destruction", "Lava Golem",
    "The Winged Dragon of Ra - Sphere Mode", "Tyrant's Tirade", "Dark Magic Attack",
    "Forbidden Droplet", "Droll & Lock Bird"
  ];

  const SKILL_OPTIONS = [
    "!tachi (Cloudy City #81)",
    "Semua Skill",
    "Master of the Dark & Chaos",
    "The Eye of the United Dragon"
  ];

  const ACTION_COLORS = {
    skill: ["#FFB703", "#2A1503"],
    buang: ["#FF6B5E", "#FFFFFF"],
    summon: ["#3DDC84", "#2A1503"],
    hancurkan: ["#FF8A3D", "#FFFFFF"],
    cari: ["#4C8DFF", "#FFFFFF"],
    kirim: ["#FFD166", "#2A1503"],
    aktifkan: ["#B388FF", "#FFFFFF"],
    set: ["#8A8178", "#FFFFFF"],
    revive: ["#2EC4B6", "#2A1503"],
    banish: ["#F78FB3", "#FFFFFF"],
    draw: ["#9ECBFF", "#2A1503"]
  };

  const DARK_SPELLCASTERS = new Set([
    "Dark Magician", "Dark Magician Girl", "Magician's Rod", "Magicians' Souls",
    "Illusion of Chaos", "Apprentice Illusion Magician", "Diabellstar the Black Witch",
    "Dark Magician Girl the Magician's Apprentice", "Dark Magician the Magician of Black Magic"
  ]);

  const EQUIVALENTS = {
    "Diabellstar the Black Witch": ["WANTED: Seeker of Sinful Spoils"],
    "WANTED: Seeker of Sinful Spoils": ["Diabellstar the Black Witch"],
    "Illusion of Chaos": ["Preparation of Rites"],
    "Timaeus the United Dragon": ["Illusion of Chaos", "Preparation of Rites"],
    "Lava Golem": ["The Winged Dragon of Ra - Sphere Mode"],
    "Dark Magic Curtain": ["Magician's Rod", "Illusion of Chaos"],
    "Magician's Rod": ["Dark Magic Curtain", "Illusion of Chaos"]
  };

  const ONE_OF_TARGETS = new Set([
    "Magician's Rod", "Soul Servant", "The Gaze of Timaeus", "Dark Magical Circle",
    "Magicians' Souls", "Eternal Soul", "Dark Magic Attack", "Magician's Salvation", "Dark Magic Expanded"
  ]);

  const TACHI_PRIO = [
    "Dark Magic Curtain", "Magician's Rod", "Soul Servant", "The Gaze of Timaeus",
    "Dark Magical Circle", "Magicians' Souls", "Eternal Soul", "Dark Magic Attack"
  ];
  const EOUD_PRIO = [
    "Dark Magic Curtain", "Magician's Rod", "Soul Servant", "The Gaze of Timaeus",
    "Dark Magical Circle", "Dark Magic Expanded", "Magicians' Souls"
  ];
  const MOTDC_PRIO = [
    "Magician's Salvation", "Dark Magic Curtain", "Magician's Rod",
    "Soul Servant", "Dark Magical Circle", "The Gaze of Timaeus"
  ];
  const RETURN_PRIO = [
    "Dark Magician", "Dark Magician Girl", "Illusion of Chaos",
    "Timaeus the United Dragon", "Dark Magic Curtain"
  ];

  const SPELL_TO_GY = new Set([
    "Dark Magic Curtain", "Soul Servant", "The Eye of Timaeus", "The Gaze of Timaeus",
    "Dark Magic Attack", "Preparation of Rites", "Secrets of Dark Magic",
    "Dark Magic Expanded", "WANTED: Seeker of Sinful Spoils", "Original Sinful Spoils - Snake-Eye"
  ]);
  const CONT_ST = new Set([
    "Dark Magical Circle", "Eternal Soul", "Tyrant's Tirade",
    "Magician's Salvation", "Magicians' Combination", "Shining Sarcophagus", "Evo-Singularity"
  ]);

  let skillFilter = "!tachi (Cloudy City #81)";
  let turnFilter = "Semua";
  let currentCombo = combos[0] || null;
  let stepIdx = 0;
  let tapMode = "hand";
  let compactMode = false;
  let disruptOpen = true;
  let disruptIdx = 0;
  const handPicked = new Set();
  const gyPicked = new Set();

  const $ = (id) => document.getElementById(id);

  function cardSlug(name) {
    return "card_templates/" + name.replace(/[^A-Za-z0-9]+/g, "_").replace(/^_+|_+$/g, "") + ".png";
  }

  function addUnique(arr, val) {
    if (val && !arr.includes(val)) arr.push(val);
  }
  function removeItem(arr, val) {
    const i = arr.indexOf(val);
    if (i >= 0) arr.splice(i, 1);
  }

  function simulateStates(combo) {
    const field = [], gy = Array.from(gyPicked), banished = [], activated = [];
    const states = [];
    for (const st of (combo.steps || [])) {
      const judul = (st.judul || "").toLowerCase();
      const penj = (st.penjelasan || "").toLowerCase();
      for (const k of (st.kartu || [])) {
        const c = k.nama, a = k.aksi;
        if (!c) continue;
        if (a === "skill") {
          if (judul.includes("efek 3") || c.toLowerCase().includes("dark magician girl")) addUnique(activated, "Skill Efek 3");
          else if (judul.includes("efek 2") || c.toLowerCase().includes("timaeus")) addUnique(activated, "Skill Efek 2");
          else addUnique(activated, "Skill");
          addUnique(field, c);
        } else if (a === "summon" || a === "revive") {
          removeItem(gy, c);
          if (c !== "Lava Golem" && c !== "The Winged Dragon of Ra - Sphere Mode") addUnique(field, c);
          if (c === "Red-Eyes Dark Dragoon") {
            removeItem(field, "Dark Magician"); addUnique(gy, "Dark Magician");
            removeItem(field, "Timaeus the United Dragon");
            if (penj.includes("timaeus the united dragon")) addUnique(gy, "Timaeus the United Dragon");
          } else if (c === "Dark Magician the Dragon Knight") {
            removeItem(field, "Dark Magician of Destruction"); addUnique(gy, "Dark Magician of Destruction");
            removeItem(field, "Timaeus the United Dragon");
            if (penj.includes("timaeus")) addUnique(gy, "Timaeus the United Dragon");
          } else if (c === "S:P Little Knight") {
            ["Dark Magician the Dragon Knight", "Magician's Rod", "Dark Magician Girl"].forEach((m) => {
              if (penj.includes(m.toLowerCase().split(" ")[0]) && field.includes(m)) {
                removeItem(field, m); addUnique(gy, m);
              }
            });
          } else if (c === "Master of Chaos" && (judul.includes("gaze") || penj.includes("gaze"))) {
            removeItem(gy, "Dark Magician of Destruction");
            removeItem(gy, "Dark Magician the Dragon Knight");
          } else if (c === "Dark Magician of Destruction") {
            addUnique(activated, "DMOD (Search)");
          }
        } else if (a === "set") {
          addUnique(field, c);
        } else if (a === "aktifkan") {
          addUnique(activated, c);
          if (SPELL_TO_GY.has(c)) { removeItem(field, c); addUnique(gy, c); }
          else if (CONT_ST.has(c)) addUnique(field, c);
        } else if (a === "kirim" || a === "buang" || a === "hancurkan") {
          removeItem(field, c); addUnique(gy, c);
        } else if (a === "banish") {
          removeItem(field, c); removeItem(gy, c); addUnique(banished, c);
        } else if (a === "draw") {
          addUnique(activated, c);
          if (c === "Soul Servant") { removeItem(gy, c); addUnique(banished, c); }
        }
      }
      if (judul.includes("banish soul servant") || penj.includes("banish soul servant")) {
        removeItem(gy, "Soul Servant"); addUnique(banished, "Soul Servant");
      }
      states.push({ field: [...field], gy: [...gy], banished: [...banished], activated: [...activated] });
    }
    return states;
  }

  function suggestSkill(skillKey, state) {
    const used = new Set([...(state.gy || []), ...(state.field || []), ...(state.banished || [])]);
    const covered = (c) => handPicked.has(c) || (ONE_OF_TARGETS.has(c) && used.has(c));
    const ret = RETURN_PRIO.find((c) => handPicked.has(c)) || "1 kartu tak terpakai";
    if (skillKey === "Master of the Dark & Chaos") {
      return {
        name: "Master of the Dark & Chaos",
        cost: `Reveal DARK Spellcaster, kembalikan ${ret}, kirim DMG ke GY`,
        picks: MOTDC_PRIO.filter((c) => !covered(c)).slice(0, 2),
        extra: ""
      };
    }
    const prio = skillKey.toLowerCase().includes("tachi") ? TACHI_PRIO : EOUD_PRIO;
    return {
      name: "The Eye of the United Dragon",
      cost: `Efek 2: kembalikan ${ret} ke Deck & play Timaeus`,
      picks: prio.filter((c) => !covered(c)).slice(0, 2),
      extra: "Efek 3 (tetap): Set DMG + add Eye of Timaeus"
    };
  }

  function hasCardOrEquiv(req, skill) {
    if (handPicked.has(req)) return true;
    for (const eq of (EQUIVALENTS[req] || [])) if (handPicked.has(eq)) return true;
    if (skill === "Master of the Dark & Chaos" && (req === "Dark Magician Girl" || req === "Dark Magician")) {
      for (const c of handPicked) if (DARK_SPELLCASTERS.has(c)) return true;
    }
    return false;
  }

  function filteredCombos() {
    return combos.filter((c) => {
      if (skillFilter !== "Semua Skill" && c.skill !== skillFilter) return false;
      const t = c.turn || "first";
      if (turnFilter === "Going 1st" && t !== "first") return false;
      if (turnFilter === "Going 2nd" && t !== "second") return false;
      return true;
    });
  }

  function refreshComboSelect() {
    const list = filteredCombos();
    if (!currentCombo || !list.some((c) => c.id === currentCombo.id)) {
      currentCombo = list[0] || null;
      stepIdx = 0;
    }
    $("btn-skill-pick").textContent = "Skill: " + skillFilter + " ▾";
    $("btn-turn-pick").textContent = turnFilter + " ▾";
    $("btn-combo-pick").textContent = (currentCombo ? currentCombo.nama : "Tidak ada combo") + " ▾";

    const cm = $("combo-menu");
    cm.innerHTML = "";
    for (const c of list) {
      const b = document.createElement("button");
      b.className = "menu-opt" + (currentCombo && c.id === currentCombo.id ? " active" : "");
      b.textContent = c.nama;
      b.onclick = () => {
        currentCombo = c;
        stepIdx = 0;
        cm.classList.add("hidden");
        refreshComboSelect();
        renderStep();
      };
      cm.appendChild(b);
    }
  }

  function renderBisaJalan() {
    const panel = $("bisa-panel");
    panel.innerHTML = "";
    if (handPicked.size === 0) { panel.classList.add("hidden"); return; }
    panel.classList.remove("hidden");

    const hdr = document.createElement("div");
    hdr.className = "accent bold small";
    hdr.textContent = "ANALISIS TANGAN (BISA JALAN)";
    panel.appendChild(hdr);

    const bisa = [], kurang1 = [];
    for (const c of filteredCombos()) {
      const butuh = c.butuh || c.starter || [];
      const miss = butuh.filter((r) => !hasCardOrEquiv(r, c.skill));
      if (miss.length === 0) bisa.push({ c, skor: c.skor_endboard || 5 });
      else if (miss.length === 1) kurang1.push({ c, miss: miss[0], skor: c.skor_endboard || 5 });
    }
    bisa.sort((a, b) => b.skor - a.skor);
    kurang1.sort((a, b) => b.skor - a.skor);

    if (bisa.length) {
      bisa.forEach((e, i) => {
        const b = document.createElement("button");
        b.className = "bisa-btn";
        b.textContent = `${i === 0 ? "★ PALING MAKSIMAL — " : "✓ "}${e.c.nama} (Skor ${e.skor})`;
        b.onclick = () => { currentCombo = e.c; stepIdx = 0; refreshComboSelect(); renderStep(); };
        panel.appendChild(b);
      });
      if (!currentCombo || currentCombo.id !== bisa[0].c.id) {
        currentCombo = bisa[0].c; stepIdx = 0; refreshComboSelect();
      }
    } else {
      const m = document.createElement("div");
      m.className = "muted small";
      m.textContent = "Belum ada combo penuh yang cocok.";
      panel.appendChild(m);
    }
    kurang1.slice(0, 3).forEach((e) => {
      const b = document.createElement("button");
      b.className = "bisa-btn warn";
      b.textContent = `△ Kurang ${e.miss} → ${e.c.nama}`;
      b.onclick = () => { currentCombo = e.c; stepIdx = 0; refreshComboSelect(); renderStep(); };
      panel.appendChild(b);
    });
  }

  function renderCardsGrid(container, kartuList) {
    container.innerHTML = "";
    for (const k of (kartuList || [])) {
      const chip = document.createElement("div");
      chip.className = "card-chip";
      const img = document.createElement("img");
      img.src = cardSlug(k.nama);
      img.alt = k.nama;
      img.title = k.nama;
      const [bg, fg] = ACTION_COLORS[k.aksi] || ["#8A8178", "#FFFFFF"];
      const badge = document.createElement("div");
      badge.className = "badge";
      badge.style.background = bg;
      badge.style.color = fg;
      badge.textContent = (k.aksi || "").toUpperCase();
      chip.appendChild(img);
      chip.appendChild(badge);
      container.appendChild(chip);
    }
  }

  function renderDisruptions() {
    const panel = $("disrupt-panel");
    const body = $("disrupt-body");
    body.innerHTML = "";
    const list = (currentCombo && disruptions[currentCombo.id] && disruptions[currentCombo.id][String(stepIdx)]) || [];
    if (!list.length) { panel.classList.add("hidden"); return; }

    panel.classList.remove("hidden");
    $("btn-disrupt-toggle").textContent = `Kalau diganggu di sini (${list.length})`;
    body.classList.toggle("hidden", !disruptOpen);

    disruptIdx = Math.max(0, Math.min(disruptIdx, list.length - 1));
    const tabs = document.createElement("div");
    tabs.className = "disrupt-tabs";
    list.forEach((entry, i) => {
      const t = document.createElement("button");
      t.className = "disrupt-tab" + (i === disruptIdx ? " active" : "");
      t.textContent = entry.kartu;
      t.onclick = () => { disruptIdx = i; renderDisruptions(); };
      tabs.appendChild(t);
    });
    body.appendChild(tabs);

    const cur = list[disruptIdx];
    const addTxt = (cls, txt) => {
      const d = document.createElement("div");
      d.className = cls;
      d.textContent = txt;
      body.appendChild(d);
    };
    addTxt("small bold", "Apa yang terjadi:");
    addTxt("small", cur.terjadi);
    addTxt("small bold accent", cur.judul);

    for (const st of (cur.steps || [])) {
      const box = document.createElement("div");
      box.className = "dstep-box";
      const t = document.createElement("div");
      t.className = "small bold";
      t.textContent = st.judul;
      box.appendChild(t);
      if (st.kartu && st.kartu.length) {
        const cg = document.createElement("div");
        cg.className = "cards-grid";
        renderCardsGrid(cg, st.kartu);
        box.appendChild(cg);
      }
      const p = document.createElement("div");
      p.className = "small muted";
      p.textContent = st.penjelasan;
      box.appendChild(p);
      body.appendChild(box);
    }
    addTxt("small bold green mt6", `End Board: ${cur.end_board}`);
  }

  function renderStep() {
    if (!currentCombo) return;
    const steps = currentCombo.steps || [];
    stepIdx = Math.max(0, Math.min(stepIdx, steps.length - 1));
    const st = steps[stepIdx];
    const states = simulateStates(currentCombo);
    const curState = states[stepIdx] || { field: [], gy: [], banished: [], activated: [] };

    const rec = suggestSkill(currentCombo.skill || "", curState);
    $("skill-name").textContent = `Skill: ${rec.name}`;
    $("skill-cost").textContent = rec.cost;
    const picksTxt = rec.picks.length ? rec.picks.join(" + ") : "(semua target sudah di tangan/GY/field)";
    $("skill-picks").textContent = `Ambil dari Skill: ${picksTxt}${rec.extra ? " | " + rec.extra : ""}`;

    const hasD = !!(disruptions[currentCombo.id] && disruptions[currentCombo.id][String(stepIdx)]);
    $("step-counter").textContent = `[${currentCombo.skill}] Langkah ${stepIdx + 1} / ${steps.length}${hasD ? "  ⚠ Rawan Gangguan" : ""}`;
    $("step-title").textContent = st.judul;
    $("step-desc").textContent = st.penjelasan;
    renderCardsGrid($("step-cards"), st.kartu);

    $("state-field").textContent = "Field: " + (curState.field.join(", ") || "-");
    $("state-gy").textContent = "GY: " + (curState.gy.join(", ") || "-");
    $("state-banish").textContent = "Banish: " + (curState.banished.join(", ") || "-");
    $("state-act").textContent = "Sudah Aktif: " + (curState.activated.join(", ") || "-");

    $("endboard-text").textContent = currentCombo.end_board;
    $("notes-text").textContent = currentCombo.notes;

    $("skill-banner").classList.toggle("hidden", compactMode);
    $("info-panel").classList.toggle("hidden", compactMode);

    $("btn-prev").disabled = stepIdx <= 0;
    $("btn-next").disabled = stepIdx >= steps.length - 1;
    disruptIdx = 0;
    renderDisruptions();
  }

  function renderPickGrid() {
    const grid = $("pick-grid");
    grid.innerHTML = "";
    $("btn-toggle-pick").textContent = `Tandai Kartu Tangan (${handPicked.size})`;
    for (const name of PICK_CARDS) {
      const div = document.createElement("div");
      div.className = "pick-item" + (handPicked.has(name) ? " in-hand" : gyPicked.has(name) ? " in-gy" : "");
      const img = document.createElement("img");
      img.src = cardSlug(name);
      img.alt = name;
      div.appendChild(img);
      div.onclick = () => {
        if (tapMode === "hand") {
          if (handPicked.has(name)) handPicked.delete(name);
          else { handPicked.add(name); gyPicked.delete(name); }
        } else {
          if (gyPicked.has(name)) gyPicked.delete(name);
          else { gyPicked.add(name); handPicked.delete(name); }
        }
        renderPickGrid();
        renderBisaJalan();
        renderStep();
      };
      grid.appendChild(div);
    }
  }

  // Init custom dropdowns (aman di Android Service WebView tanpa native Spinner)
  const sm = $("skill-menu");
  SKILL_OPTIONS.forEach((s) => {
    const b = document.createElement("button");
    b.className = "menu-opt" + (s === skillFilter ? " active" : "");
    b.textContent = s;
    b.onclick = () => {
      skillFilter = s;
      sm.classList.add("hidden");
      Array.from(sm.children).forEach((x) => x.classList.toggle("active", x.textContent === s));
      refreshComboSelect();
      renderBisaJalan();
      renderStep();
    };
    sm.appendChild(b);
  });

  const tm = $("turn-menu");
  ["Semua", "Going 1st", "Going 2nd"].forEach((t) => {
    const b = document.createElement("button");
    b.className = "menu-opt" + (t === turnFilter ? " active" : "");
    b.textContent = t;
    b.onclick = () => {
      turnFilter = t;
      tm.classList.add("hidden");
      Array.from(tm.children).forEach((x) => x.classList.toggle("active", x.textContent === t));
      refreshComboSelect();
      renderBisaJalan();
      renderStep();
    };
    tm.appendChild(b);
  });

  $("btn-skill-pick").onclick = () => {
    $("turn-menu").classList.add("hidden");
    $("combo-menu").classList.add("hidden");
    sm.classList.toggle("hidden");
  };
  $("btn-turn-pick").onclick = () => {
    sm.classList.add("hidden");
    $("combo-menu").classList.add("hidden");
    tm.classList.toggle("hidden");
  };
  $("btn-combo-pick").onclick = () => {
    sm.classList.add("hidden");
    tm.classList.add("hidden");
    $("combo-menu").classList.toggle("hidden");
  };

  $("btn-toggle-pick").onclick = () => $("pick-panel").classList.toggle("hidden");
  $("btn-reset-hand").onclick = () => { handPicked.clear(); gyPicked.clear(); renderPickGrid(); renderBisaJalan(); renderStep(); };
  $("mode-hand").onclick = () => {
    tapMode = "hand";
    $("mode-hand").classList.add("active-hand"); $("mode-gy").classList.remove("active-gy");
  };
  $("mode-gy").onclick = () => {
    tapMode = "gy";
    $("mode-gy").classList.add("active-gy"); $("mode-hand").classList.remove("active-hand");
  };
  $("btn-disrupt-toggle").onclick = () => { disruptOpen = !disruptOpen; renderDisruptions(); };
  $("btn-prev").onclick = () => { if (stepIdx > 0) { stepIdx--; renderStep(); } };
  $("btn-next").onclick = () => { if (currentCombo && stepIdx < currentCombo.steps.length - 1) { stepIdx++; renderStep(); } };
  $("btn-compact").onclick = () => {
    compactMode = !compactMode;
    $("btn-compact").classList.toggle("active", compactMode);
    renderStep();
  };

  document.querySelectorAll(".tab-btn").forEach((b) => {
    b.onclick = () => {
      document.querySelectorAll(".tab-btn").forEach((x) => x.classList.remove("active"));
      document.querySelectorAll(".tab-pane").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      $("tab-" + b.dataset.tab).classList.add("active");
    };
  });

  $("decklist-pre").textContent = decklist;
  refreshComboSelect();
  renderPickGrid();
  renderStep();
})();
