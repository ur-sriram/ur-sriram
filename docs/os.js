(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  const STORE_KEY = "ur_sriram_os_v3";
  const NOTES_KEY = "ur_sriram_notes_v3";

  const state = {
    profile: null,
    stats: null,
    contrib: null,
    z: 100,
    sound: false,
    theme: "zine",
    filter: null,
    audioCtx: null,
    windows: new Map(),
    termHistory: [],
    termHistIdx: -1,
    notes: [],
    activeNoteId: null,
    finderPath: "root",
    finderView: "grid",
  };

  function safeGet(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (_) {
      return fallback;
    }
  }
  function safeSet(key, val) {
    try { localStorage.setItem(key, JSON.stringify(val)); } catch (_) {}
  }

  function beep(freq = 520, dur = 0.045, type = "square") {
    if (!state.sound) return;
    try {
      state.audioCtx = state.audioCtx || new (window.AudioContext || window.webkitAudioContext)();
      const osc = state.audioCtx.createOscillator();
      const gain = state.audioCtx.createGain();
      osc.type = type;
      osc.frequency.value = freq;
      gain.gain.value = 0.035;
      osc.connect(gain);
      gain.connect(state.audioCtx.destination);
      osc.start();
      osc.stop(state.audioCtx.currentTime + dur);
    } catch (_) {}
  }

  let toastTimer = null;
  function toast(msg) {
    const el = $("#toast");
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, 2600);
  }

  function updateClock() {
    const now = new Date();
    $("#menu-clock").textContent = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
  }

  function saveLayout() {
    const wins = {};
    state.windows.forEach((w, id) => {
      wins[id] = {
        x: parseInt(w.el.style.left, 10) || 0,
        y: parseInt(w.el.style.top, 10) || 0,
        w: parseInt(w.el.style.width, 10) || w.defaultPos.w,
        hidden: w.el.classList.contains("hidden"),
        shaded: w.el.classList.contains("shaded"),
      };
    });
    safeSet(STORE_KEY, { theme: state.theme, sound: state.sound, wins });
  }

  function renderTaskbar() {
    const tb = $("#taskbar");
    if (!tb) return;
    const pills = [];
    state.windows.forEach((w, id) => {
      if (id === "trash" && w.el.classList.contains("hidden")) return;
      const isHidden = w.el.classList.contains("hidden");
      const isShaded = w.el.classList.contains("shaded");
      const isActive = w.el.classList.contains("active") && !isHidden;
      const cls = `task-pill ${isActive ? "active" : ""} ${isShaded ? "shaded" : ""}`;
      pills.push(`<button class="${cls}" type="button" data-task="${id}" style="opacity:${isHidden ? 0.55 : 1}">${w.shortLabel}</button>`);
    });
    tb.innerHTML = pills.join("");
    $$("[data-task]", tb).forEach((b) => {
      b.addEventListener("click", () => {
        const w = state.windows.get(b.dataset.task);
        if (!w) return;
        if (w.el.classList.contains("hidden")) {
          w.el.classList.remove("hidden", "shaded");
          w.focus();
        } else if (w.el.classList.contains("shaded")) {
          w.el.classList.remove("shaded");
          w.focus();
        } else if (w.el.classList.contains("active")) {
          w.el.classList.add("shaded");
        } else {
          w.focus();
        }
        renderTaskbar();
        saveLayout();
        beep(540, 0.03);
      });
    });
  }

  function createWindow(id, shortLabel, title, bodyHTML, opts = {}) {
    const el = document.createElement("section");
    el.className = "win";
    el.dataset.winId = id;
    el.style.width = `${opts.width || 460}px`;
    el.style.left = `${opts.x ?? 32}px`;
    el.style.top = `${opts.y ?? 24}px`;
    el.style.zIndex = String(++state.z);
    if (opts.startHidden) el.classList.add("hidden");

    const deco = [];
    if (opts.tape !== false) {
      deco.push('<img class="win-tape tl" src="./media/tape_a.png" alt="">');
      deco.push('<img class="win-tape br" src="./media/tape_b.png" alt="">');
    }
    if (opts.tornLime) deco.push('<img class="win-torn lime" src="./media/torn_lime.png" alt="">');
    if (opts.tornRed) deco.push('<img class="win-torn red" src="./media/torn_red.png" alt="">');
    if (opts.pin) deco.push('<img class="win-pin" src="./media/pin_d.png" alt="">');

    el.innerHTML = `
      ${deco.join("")}
      <div class="win-titlebar">
        <div class="win-ctrls">
          <button class="win-box-btn close" title="Close" type="button" aria-label="Close ${title}"></button>
        </div>
        <span class="win-title">${title}</span>
        <div class="win-ctrls">
          <button class="win-box-btn shade" title="Shade / Minimize" type="button" aria-label="Shade ${title}">_</button>
          <button class="win-box-btn zoom" title="Zoom" type="button" aria-label="Zoom ${title}"></button>
        </div>
      </div>
      <div class="win-body">${bodyHTML}</div>
    `;

    const focus = () => {
      $$(".win").forEach((w) => w.classList.remove("active"));
      el.classList.add("active");
      el.style.zIndex = String(++state.z);
      renderTaskbar();
    };
    el.addEventListener("pointerdown", focus);

    $(".close", el).addEventListener("click", (e) => {
      e.stopPropagation();
      el.classList.add("hidden");
      renderTaskbar();
      saveLayout();
      beep(240, 0.05);
    });

    $(".shade", el).addEventListener("click", (e) => {
      e.stopPropagation();
      el.classList.toggle("shaded");
      renderTaskbar();
      saveLayout();
      beep(390, 0.035);
    });

    let zoomed = false;
    const savedW = opts.width || 460;
    $(".zoom", el).addEventListener("click", (e) => {
      e.stopPropagation();
      el.classList.remove("shaded");
      zoomed = !zoomed;
      el.style.width = zoomed ? `${Math.min(window.innerWidth - 140, savedW + 160)}px` : `${savedW}px`;
      focus();
      saveLayout();
      beep(zoomed ? 660 : 440, 0.04);
    });

    const bar = $(".win-titlebar", el);
    bar.addEventListener("dblclick", (e) => {
      if (e.target.closest("button")) return;
      el.classList.toggle("shaded");
      renderTaskbar();
      saveLayout();
    });
    bar.addEventListener("pointerdown", (e) => {
      if (e.target.closest("button") || window.innerWidth <= 768) return;
      focus();
      const rect = el.getBoundingClientRect();
      const parentRect = $("#windows-layer").getBoundingClientRect();
      const ox = e.clientX - rect.left;
      const oy = e.clientY - rect.top;
      bar.setPointerCapture(e.pointerId);
      const onMove = (ev) => {
        const nx = Math.max(0, Math.min(window.innerWidth - 120, ev.clientX - parentRect.left - ox));
        const ny = Math.max(0, ev.clientY - parentRect.top - oy);
        el.style.left = `${nx}px`;
        el.style.top = `${ny}px`;
      };
      const onUp = () => {
        bar.removeEventListener("pointermove", onMove);
        bar.removeEventListener("pointerup", onUp);
        saveLayout();
      };
      bar.addEventListener("pointermove", onMove);
      bar.addEventListener("pointerup", onUp);
    });

    $("#windows-layer").appendChild(el);
    state.windows.set(id, { el, shortLabel, title, defaultPos: { x: opts.x ?? 32, y: opts.y ?? 24, w: opts.width || 460 }, focus });
    return el;
  }

  function openWindow(id) {
    const w = state.windows.get(id);
    if (!w) return;
    w.el.classList.remove("hidden", "shaded");
    w.focus();
    saveLayout();
    beep(580, 0.035);
    if (window.innerWidth <= 768) w.el.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // Snake placed at the END of the default layout!
  function defaultLayout() {
    const vw = window.innerWidth;
    const avail = Math.max(760, vw - 120);
    const gap = 24;
    const col1W = Math.min(540, Math.round((avail - gap) * 0.50));
    const col2W = Math.min(500, avail - gap - col1W - 18);
    const col2 = 24 + col1W + gap;
    return {
      welcome:  { x: 24, y: 18, w: col1W },
      tools:    { x: col2, y: 18, w: col2W },
      terminal: { x: 24, y: 392, w: col1W },
      projects: { x: col2, y: 318, w: col2W },
      finder:   { x: 24, y: 716, w: col1W },
      monitor:  { x: col2, y: 734, w: col2W },
      about:    { x: 24, y: 1002, w: col1W },
      upto:     { x: col2, y: 1020, w: col2W },
      connect:  { x: col2, y: 1244, w: col2W },
      notes:    { x: 180, y: 160, w: 380 },
      paint:    { x: 240, y: 190, w: 380 },
      trash:    { x: 320, y: 220, w: 320 },
      // Snake sits cleanly at the END of the OS page!
      snake:    { x: 24, y: 1244, w: col1W },
    };
  }

  function applyTheme(theme) {
    state.theme = theme;
    const desk = $("#desk");
    desk.classList.remove("theme-acid", "theme-paper", "theme-inverted");
    if (theme === "acid") desk.classList.add("theme-acid");
    else if (theme === "paper") desk.classList.add("theme-paper");
    else if (theme === "inverted") desk.classList.add("theme-inverted");
    saveLayout();
  }

  function resetLayout() {
    try { localStorage.removeItem(STORE_KEY); } catch (_) {}
    const layout = defaultLayout();
    const startHidden = new Set(["notes", "paint", "trash"]);
    state.windows.forEach((w, id) => {
      const p = layout[id];
      if (!p) return;
      w.el.style.left = `${p.x}px`;
      w.el.style.top = `${p.y}px`;
      w.el.style.width = `${p.w}px`;
      w.el.classList.remove("shaded");
      w.el.classList.toggle("hidden", startHidden.has(id));
    });
    applyTheme("zine");
    openWindow("welcome");
    toast("Desktop layout reset.");
  }

  function cascadeWindows() {
    let i = 0;
    state.windows.forEach((w, id) => {
      if (id === "trash") return;
      w.el.classList.remove("hidden", "shaded");
      w.el.style.left = `${30 + (i % 6) * 28}px`;
      w.el.style.top = `${22 + (i % 6) * 28}px`;
      w.el.style.zIndex = String(++state.z);
      i++;
    });
    renderTaskbar();
    saveLayout();
  }

  // -------------------------------------------------------------------------
  // Rolling Mechanical Odometer Slot Dials inside Welcome to Macintosh!
  // -------------------------------------------------------------------------
  function buildSlotDialsHTML(stats) {
    const specs = [
      { key: "stars", label: "Stars", value: stats.stars, dark: false },
      { key: "contribs", label: "Contribs", value: stats.contribs, dark: true },
      { key: "repos", label: "Repos", value: stats.repos, dark: false },
      { key: "followers", label: "Followers", value: stats.followers, dark: false },
    ];
    return `<div class="dials-wrap" id="hero-dials">
      ${specs.map((sp) => {
        const s = String(Math.max(0, Math.min(999, sp.value))).padStart(3, "0");
        const reels = s.split("").map((ch, idx) => {
          const digits = [];
          for (let k = 0; k < 2; k++) {
            for (let d = 0; d < 10; d++) digits.push(`<div class="reel-digit">${d}</div>`);
          }
          const isLast = idx === 2;
          return `<div class="reel ${sp.dark ? "dark" : ""} ${isLast ? "last" : ""}" data-target="${Number(ch)}" data-wheel="${idx}">
            <div class="reel-strip">${digits.join("")}</div>
          </div>`;
        }).join("");
        return `<button class="dial-unit" type="button" data-dial="${sp.key}" title="Click to re-spin ${sp.label} (${sp.value})">
          <span class="dial-label">${sp.label}</span>
          <div class="dial-bezel"><div class="dial-window">${reels}</div></div>
        </button>`;
      }).join("")}
    </div>`;
  }

  function spinSlotDials(targetBtn = null) {
    const units = targetBtn ? [targetBtn] : $$(".dial-unit");
    units.forEach((unit, uIdx) => {
      const reels = $$(".reel", unit);
      reels.forEach((reel, rIdx) => {
        const h = reel.clientHeight || 24;
        reel.style.setProperty("--reel-h", `${h}px`);
        $$(".reel-digit", reel).forEach((d) => { d.style.height = `${h}px`; });
        const strip = $(".reel-strip", reel);
        strip.style.transition = "none";
        strip.style.transform = "translateY(0px)";
        void strip.offsetHeight;
        const targetDigit = Number(reel.dataset.target || 0);
        const targetRow = 10 + targetDigit; // Spin one full rotation before locking
        const delayMs = targetBtn ? rIdx * 110 : uIdx * 130 + rIdx * 140;
        const durMs = 950 + rIdx * 240;
        setTimeout(() => {
          strip.style.transition = `transform ${durMs}ms cubic-bezier(0.22, 1.12, 0.34, 1)`;
          strip.style.transform = `translateY(-${targetRow * h}px)`;
          if (targetBtn && rIdx === 2) beep(620, 0.04);
        }, 40 + delayMs);
      });
    });
  }

  // Boot Splash
  function runBootSplash(force = false) {
    const screen = $("#boot-screen");
    if (!force && sessionStorage.getItem("ur_sriram_booted")) {
      screen.style.display = "none";
      setTimeout(() => spinSlotDials(), 220);
      return;
    }
    sessionStorage.setItem("ur_sriram_booted", "1");
    screen.style.display = "flex";
    screen.classList.remove("fade-out");
    const msg = $("#boot-msg");
    const fill = $("#boot-fill");
    const steps = [
      [28, "MOUNTING MACINTOSH HD..."],
      [62, "SYNCING LIVE GITHUB STATS..."],
      [100, "BOOTING EDITORIAL PUNK OS..."],
    ];
    let done = false;
    const finish = () => {
      if (done) return;
      done = true;
      screen.classList.add("fade-out");
      setTimeout(() => { screen.style.display = "none"; }, 300);
      setTimeout(() => spinSlotDials(), 120);
      window.removeEventListener("keydown", finish);
    };
    screen.addEventListener("click", finish, { once: true });
    window.addEventListener("keydown", finish, { once: true });
    steps.forEach(([pct, text], idx) => {
      setTimeout(() => {
        if (done) return;
        fill.style.width = `${pct}%`;
        msg.textContent = text;
        if (idx === steps.length - 1) setTimeout(finish, 340);
      }, idx * 360);
    });
  }

  // Hero Effects (preload blink frames to prevent aborted swaps)
  function startHeroEffects(tagline) {
    ["./media/mac_blink.png", "./media/mac_led.png", "./media/mac_open.png"].forEach((u) => {
      const img = new Image(); img.src = u;
    });
    const mac = $("#hero-mac");
    const promptEl = $("#hero-prompt-text");
    let i = 0;
    const typeTick = () => {
      if (promptEl && i <= tagline.length) {
        promptEl.textContent = tagline.slice(0, i++);
        setTimeout(typeTick, 50);
      }
    };
    typeTick();
    if (mac) {
      setInterval(() => {
        mac.src = "./media/mac_blink.png";
        setTimeout(() => { mac.src = Math.random() > 0.5 ? "./media/mac_led.png" : "./media/mac_open.png"; }, 140);
      }, 3900);
    }
  }

  // Get Info modal
  function showInfo(title, htmlBody) {
    $("#info-title").textContent = title;
    $("#info-body").innerHTML = htmlBody;
    $("#info-modal").hidden = false;
  }

  // Interactive Terminal.exe
  function initTerminal() {
    const out = $("#term-out");
    const inp = $("#term-input");
    const print = (text, cls = "") => {
      const div = document.createElement("div");
      div.className = `term-line ${cls}`;
      div.textContent = text;
      out.appendChild(div);
      out.scrollTop = out.scrollHeight;
    };

    print("UR-SRIRAM SYSTEM 6.0.8 SHELL — type 'help' for commands.");
    const commands = ["help", "ls", "cat", "stats", "repos", "skills", "open", "theme", "neofetch", "date", "whoami", "history", "clear", "fortune", "sudo"];

    const runCmd = (raw) => {
      const line = raw.trim();
      if (!line) return;
      state.termHistory.push(line);
      state.termHistIdx = state.termHistory.length;
      print(`sriram@mac:~$ ${line}`, "cmd");
      const [cmd, ...args] = line.split(/\s+/);
      const arg = args.join(" ");
      const s = state.stats;
      const p = state.profile;

      switch (cmd.toLowerCase()) {
        case "help":
          print("Commands: help | ls | cat about.txt | stats | repos | skills [q] | open <app> | theme <zine|acid|paper|inverted> | neofetch | fortune | history | clear");
          break;
        case "ls":
          print("Macintosh HD/  Projects/  Archive(17)/  Tools.txt  About.txt  Stats.json  Snake.exe  Paint.exe  Notes.txt  Trash/");
          break;
        case "whoami":
          print(`${p.identity.github_id} — ${p.identity.role}`);
          break;
        case "date":
          print(new Date().toString());
          break;
        case "cat":
          if (arg.toLowerCase().includes("about")) print(`${p.about.headline}\n${p.about.line1}\n${p.about.lines.join(" ")}`);
          else print(`cat: ${arg || "(missing file)"} — try: cat about.txt`, "err");
          break;
        case "stats":
          print(`Stars: ${s.stars} | Contribs: ${s.contribs} | Repos: ${s.repos} (${s.originalRepos}+${s.forkRepos} forks)\nFollowers: ${s.followers} | Commits: ${s.commits} | PRs: ${s.prs} | Issues: ${s.issues}\nStreak: ${s.currentStreak}d (best ${s.longestStreak}d) | Peak: ${s.peakDay.date} (${s.peakDay.count})\nSynced: ${s.updatedAt}`);
          break;
        case "repos":
          p.archive.slice(0, 10).forEach((r) => print(`- ${r.name} [${r.lang}]${r.stars ? ` ★${r.stars}` : ""}`));
          print(`(${p.archive.length} original public repos — open Finder for full list)`);
          break;
        case "skills": {
          const all = p.tools.categories.flatMap((c) => c.items);
          const hits = arg ? all.filter((x) => x.toLowerCase().includes(arg.toLowerCase())) : all;
          print(hits.length ? hits.join(" · ") : `No skill matching '${arg}'`);
          break;
        }
        case "open": {
          const target = arg.toLowerCase();
          if (state.windows.has(target)) { openWindow(target); print(`Opened ${target}.`); }
          else {
            const repo = p.archive.find((r) => r.name.toLowerCase() === target);
            if (repo) { window.open(repo.url, "_blank", "noopener"); print(`Launched ${repo.url}`); }
            else print(`open: unknown '${arg}'. Try: snake, finder, paint, notes, monitor, projects, tools`, "err");
          }
          break;
        }
        case "theme":
          if (["zine", "acid", "paper", "inverted"].includes(arg.toLowerCase())) {
            applyTheme(arg.toLowerCase());
            print(`Wallpaper set to '${arg.toLowerCase()}'.`);
          } else print("Usage: theme <zine|acid|paper|inverted>", "err");
          break;
        case "neofetch":
          print(`  .------.     ur-sriram@system6
  | [..] |     OS: Editorial Punk 6.0.8
  | \\__/ |     Stars: ${s.stars} | Repos: ${s.repos}
  |  ==  |     Contribs: ${s.contribs} (${s.activeDays}d)
  '------'     Top Lang: ${s.languages[0]?.name || "TypeScript"}`);
          break;
        case "fortune": {
          const quotes = [
            "Ship the weird prototype before overthinking the CSS.",
            "Photocopy grain hides no bugs — write the test anyway.",
            "One clean automation beats ten manual updates.",
            "Keep the Happy Mac smiling.",
          ];
          print(quotes[Math.floor(Math.random() * quotes.length)]);
          break;
        }
        case "history":
          state.termHistory.forEach((h, i) => print(`${i + 1}  ${h}`));
          break;
        case "clear":
          out.innerHTML = "";
          break;
        case "sudo":
          if (line.toLowerCase().includes("hire")) {
            print("Permission granted! Opening Connect.app...");
            openWindow("connect");
          } else print("sudo: nice try. Try `sudo hire sriram`.", "err");
          break;
        default:
          print(`Command not found: ${cmd}. Type 'help'.`, "err");
      }
      beep(500, 0.02);
    };

    inp.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        runCmd(inp.value);
        inp.value = "";
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        if (state.termHistIdx > 0) inp.value = state.termHistory[--state.termHistIdx];
      } else if (e.key === "ArrowDown") {
        e.preventDefault();
        if (state.termHistIdx < state.termHistory.length - 1) inp.value = state.termHistory[++state.termHistIdx];
        else { state.termHistIdx = state.termHistory.length; inp.value = ""; }
      } else if (e.key === "Tab") {
        e.preventDefault();
        const match = commands.find((c) => c.startsWith(inp.value.toLowerCase()));
        if (match) inp.value = match;
      }
    });
  }

  // Finder.app File Browser
  function renderFinder() {
    const body = $("#finder-items");
    const crumb = $("#finder-crumb");
    if (!body) return;
    body.className = `finder-items ${state.finderView}`;
    const p = state.profile;
    const s = state.stats;
    crumb.textContent = `Macintosh HD / ${state.finderPath === "root" ? "" : state.finderPath}`;

    let items = [];
    if (state.finderPath === "root") {
      items = [
        { name: "Projects/", sub: "6 featured", act: () => { state.finderPath = "Projects"; renderFinder(); } },
        { name: `Archive (${p.archive.length})`, sub: "all original", act: () => { state.finderPath = "Archive"; renderFinder(); } },
        { name: "Skills/", sub: "31 tools", act: () => { state.finderPath = "Skills"; renderFinder(); } },
        { name: "Stats.json", sub: `${s.contribs} contribs`, act: () => showInfo("Stats.json", `<b>Stars:</b> ${s.stars}<br><b>Contributions:</b> ${s.contribs}<br><b>Public Repos:</b> ${s.repos} (${s.originalRepos}+${s.forkRepos} forks)<br><b>Followers:</b> ${s.followers}<br><b>Last Sync:</b> ${s.updatedAt}`) },
        { name: "Snake.exe", sub: "playable game", act: () => openWindow("snake") },
        { name: "Paint.exe", sub: "pixel studio", act: () => openWindow("paint") },
        { name: "Terminal.exe", sub: "shell", act: () => openWindow("terminal") },
        { name: "Notes.txt", sub: "saved locally", act: () => openWindow("notes") },
        { name: "Trash/", sub: "1 item", act: () => openWindow("trash") },
      ];
    } else if (state.finderPath === "Projects") {
      items = p.projects.items.map((pr) => ({
        name: pr.repo, sub: `${pr.lang}${pr.stars ? ` ★${pr.stars}` : ""}`,
        act: () => showInfo(pr.repo, `<p>${pr.desc}</p><p><b>Stack:</b> ${pr.lang}<br><b>Stars:</b> ${pr.stars}</p><a class="q-btn primary" href="${pr.url}" target="_blank" rel="noopener">Open on GitHub &#x2197;</a>`),
      }));
    } else if (state.finderPath === "Archive") {
      items = p.archive.map((r) => ({
        name: r.name, sub: `${r.lang}${r.stars ? ` ★${r.stars}` : ""}`,
        act: () => showInfo(r.name, `<p>${r.desc || "Public repository."}</p><p><b>Primary:</b> ${r.lang}<br><b>Stars:</b> ${r.stars}</p><a class="q-btn primary" href="${r.url}" target="_blank" rel="noopener">Open Repo &#x2197;</a>`),
      }));
    } else if (state.finderPath === "Skills") {
      items = p.tools.categories.flatMap((c) => c.items.map((it) => ({
        name: it, sub: c.label,
        act: () => { applyProjectFilter(it); openWindow("projects"); },
      })));
    }

    body.innerHTML = "";
    items.forEach((it) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "f-item";
      btn.innerHTML = `<span>${it.name}</span><span class="f-sub">${it.sub}</span>`;
      btn.addEventListener("click", () => { beep(560, 0.025); it.act(); });
      body.appendChild(btn);
    });
  }

  // Notes.txt Persistent Scratchpad
  function initNotes() {
    state.notes = safeGet(NOTES_KEY, [
      { id: "n1", title: "README.note", body: "Welcome to ur-sriram OS!\nAll edits here persist in localStorage.\nTry Ctrl+K to jump anywhere or open Terminal.exe." },
    ]);
    if (!state.notes.length) state.notes = [{ id: "n1", title: "Note 1", body: "" }];
    state.activeNoteId = state.notes[0].id;

    const tabs = $("#note-tabs");
    const ta = $("#notes-ta");
    const render = () => {
      tabs.innerHTML = state.notes.map((n) => `<button type="button" class="note-tab ${n.id === state.activeNoteId ? "active" : ""}" data-nid="${n.id}">${n.title}</button>`).join("");
      $$("[data-nid]", tabs).forEach((b) => b.addEventListener("click", () => { state.activeNoteId = b.dataset.nid; render(); }));
      const cur = state.notes.find((n) => n.id === state.activeNoteId) || state.notes[0];
      ta.value = cur.body;
    };
    ta.addEventListener("input", () => {
      const cur = state.notes.find((n) => n.id === state.activeNoteId);
      if (cur) { cur.body = ta.value; safeSet(NOTES_KEY, state.notes); }
    });
    $("#note-new").addEventListener("click", () => {
      const id = `n${Date.now()}`;
      state.notes.push({ id, title: `Note ${state.notes.length + 1}`, body: "" });
      state.activeNoteId = id;
      safeSet(NOTES_KEY, state.notes);
      render();
      ta.focus();
    });
    $("#note-del").addEventListener("click", () => {
      if (state.notes.length <= 1) { ta.value = ""; state.notes[0].body = ""; safeSet(NOTES_KEY, state.notes); return; }
      state.notes = state.notes.filter((n) => n.id !== state.activeNoteId);
      state.activeNoteId = state.notes[0].id;
      safeSet(NOTES_KEY, state.notes);
      render();
    });
    $("#note-export").addEventListener("click", () => {
      const cur = state.notes.find((n) => n.id === state.activeNoteId);
      if (!cur) return;
      const blob = new Blob([cur.body], { type: "text/plain" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `${cur.title.replace(/\W+/g, "_")}.txt`;
      a.click();
      URL.revokeObjectURL(a.href);
    });
    render();
  }

  // Paint.exe Mini MacPaint
  function initPaint() {
    const canvas = $("#paint-canvas");
    const ctx = canvas.getContext("2d");
    canvas.width = 336;
    canvas.height = 196;
    const fillPaper = () => { ctx.fillStyle = "#F4EFE4"; ctx.fillRect(0, 0, canvas.width, canvas.height); };
    fillPaper();
    let color = "#111111";
    let size = 4;
    let drawing = false;
    let undoStack = [];

    const saveSnap = () => {
      undoStack.push(ctx.getImageData(0, 0, canvas.width, canvas.height));
      if (undoStack.length > 20) undoStack.shift();
    };
    const dot = (ev) => {
      const r = canvas.getBoundingClientRect();
      const x = ((ev.clientX - r.left) / r.width) * canvas.width;
      const y = ((ev.clientY - r.top) / r.height) * canvas.height;
      ctx.fillStyle = color;
      ctx.fillRect(x - size / 2, y - size / 2, size, size);
    };
    canvas.addEventListener("pointerdown", (e) => { saveSnap(); drawing = true; canvas.setPointerCapture(e.pointerId); dot(e); });
    canvas.addEventListener("pointermove", (e) => { if (drawing) dot(e); });
    canvas.addEventListener("pointerup", () => { drawing = false; });

    $$(".swatch").forEach((sw) => sw.addEventListener("click", () => {
      $$(".swatch").forEach((x) => x.classList.remove("active"));
      sw.classList.add("active");
      color = sw.dataset.color;
    }));
    $("#paint-size").addEventListener("change", (e) => { size = Number(e.target.value); });
    $("#paint-undo").addEventListener("click", () => { if (undoStack.length) ctx.putImageData(undoStack.pop(), 0, 0); });
    $("#paint-clear").addEventListener("click", () => { saveSnap(); fillPaper(); });
    $("#paint-save").addEventListener("click", () => {
      const a = document.createElement("a");
      a.href = canvas.toDataURL("image/png");
      a.download = "ur-sriram-zine-doodle.png";
      a.click();
    });
  }

  // Spotlight Quick Launcher (Ctrl+K)
  function initSpotlight() {
    const bd = $("#spotlight");
    const inp = $("#spotlight-input");
    const res = $("#spotlight-results");
    const open = () => {
      bd.hidden = false; inp.value = ""; inp.focus(); render("");
    };
    const close = () => { bd.hidden = true; };

    const entries = () => {
      const list = [];
      state.windows.forEach((w, id) => list.push({ label: w.shortLabel, kind: "APP", run: () => openWindow(id) }));
      state.profile.archive.forEach((r) => list.push({ label: r.name, kind: "REPO", run: () => window.open(r.url, "_blank", "noopener") }));
      state.profile.tools.categories.flatMap((c) => c.items).forEach((t) => list.push({ label: t, kind: "SKILL", run: () => { applyProjectFilter(t); openWindow("projects"); } }));
      list.push({ label: "Re-Spin Slot Dials", kind: "ACTION", run: () => { openWindow("welcome"); spinSlotDials(); } });
      return list;
    };

    const render = (q) => {
      const needle = q.trim().toLowerCase();
      const hits = entries().filter((e) => !needle || e.label.toLowerCase().includes(needle) || e.kind.toLowerCase().includes(needle)).slice(0, 12);
      res.innerHTML = hits.length
        ? hits.map((h, i) => `<button type="button" class="sp-item ${i === 0 ? "sel" : ""}" data-spi="${i}"><span>${h.label}</span><span style="opacity:0.65">${h.kind}</span></button>`).join("")
        : '<div style="padding:12px;font-size:11px;color:#4A463E">No matches.</div>';
      $$("[data-spi]", res).forEach((b) => b.addEventListener("click", () => { close(); hits[Number(b.dataset.spi)].run(); }));
      inp.dataset.topCount = String(hits.length);
      inp._hits = hits;
    };

    inp.addEventListener("input", () => render(inp.value));
    inp.addEventListener("keydown", (e) => {
      if (e.key === "Escape") close();
      else if (e.key === "Enter" && inp._hits?.[0]) { close(); inp._hits[0].run(); }
    });
    $("#btn-spotlight").addEventListener("click", open);
    $("#spotlight-close").addEventListener("click", close);
    bd.addEventListener("click", (e) => { if (e.target === bd) close(); });

    state.openSpotlight = open;
    window.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); open(); }
      else if ((e.ctrlKey || e.metaKey) && e.key === "`") { e.preventDefault(); openWindow("terminal"); $("#term-input")?.focus(); }
      else if (e.key === "Escape") { close(); $("#info-modal").hidden = true; $("#context-menu").hidden = true; }
    });
  }

  // Tool Filter
  function applyProjectFilter(term) {
    state.filter = state.filter === term ? null : term;
    $$(".tool-pill").forEach((p) => p.classList.toggle("selected", p.dataset.tool === state.filter));
    const lbl = $("#proj-filter-label");
    let matches = 0;
    $$(".proj-card").forEach((card) => {
      if (!state.filter) { card.classList.remove("match", "dim"); matches++; return; }
      const hay = card.dataset.search.toLowerCase();
      const needle = state.filter.toLowerCase();
      const hit = hay.includes(needle)
        || (needle === "workers" && hay.includes("cloudflare"))
        || (needle === "durable obj" && hay.includes("do"))
        || (needle === "postgres" && hay.includes("sql"))
        || (needle === "ai agents" && hay.includes("ai"))
        || (needle === "typescript" && hay.includes("ts"));
      card.classList.toggle("match", hit);
      card.classList.toggle("dim", !hit);
      if (hit) matches++;
    });
    if (lbl) lbl.textContent = state.filter ? `Filter: "${state.filter}" (${matches} match)` : "Click a tool in Tools.txt to filter";
    if (state.filter) openWindow("projects");
  }

  // Playable Snake.exe (guards keyboard input inside inputs/textareas!)
  function initSnake(cal) {
    const canvas = $("#snake-canvas");
    if (!canvas || !cal?.weeks?.length) return;
    const ctx = canvas.getContext("2d");
    const COLORS = {
      NONE: "#E2D9C6",
      FIRST_QUARTILE: "#B5AB96",
      SECOND_QUARTILE: "#D93030",
      THIRD_QUARTILE: "#E5F344",
      FOURTH_QUARTILE: "#141414",
    };
    const cols = cal.weeks.length, rows = 7, pitch = 11, cell = 9;
    canvas.width = cols * pitch + 2;
    canvas.height = rows * pitch + 2;

    const grid = [];
    let totalTargets = 0;
    for (let c = 0; c < cols; c++) {
      grid[c] = [];
      const days = cal.weeks[c].contributionDays || [];
      for (let r = 0; r < rows; r++) {
        const lvl = days[r]?.contributionLevel || "NONE";
        grid[c][r] = lvl;
        if (lvl !== "NONE") totalTargets++;
      }
    }

    let snake = [{ x: 2, y: 3 }, { x: 1, y: 3 }, { x: 0, y: 3 }];
    let dir = { x: 1, y: 0 }, nextDir = { x: 1, y: 0 };
    let eaten = new Set(), score = 0;
    let best = Number(safeGet("ur_sriram_snake_best", 0) || 0);
    let paused = false, autoMode = true;

    const hudScore = $("#snk-score"), hudBest = $("#snk-best"), hudTargets = $("#snk-targets"), hudProg = $("#snk-progress");
    const btnPause = $("#snk-pause"), btnAuto = $("#snk-auto");

    const updateHud = () => {
      hudScore.textContent = String(score);
      hudBest.textContent = String(best);
      hudTargets.textContent = `${eaten.size}/${totalTargets}`;
      hudProg.style.width = `${totalTargets ? (eaten.size / totalTargets) * 100 : 0}%`;
      btnAuto.textContent = autoMode ? "AUTO: ON" : "AUTO: OFF";
      btnAuto.classList.toggle("primary", autoMode);
      btnPause.textContent = paused ? "RESUME" : "PAUSE";
    };
    const resetGame = (keepAuto = autoMode) => {
      snake = [{ x: 2, y: 3 }, { x: 1, y: 3 }, { x: 0, y: 3 }];
      dir = { x: 1, y: 0 }; nextDir = { x: 1, y: 0 };
      eaten = new Set(); score = 0; paused = false; autoMode = keepAuto;
      updateHud();
    };
    const autoPickDir = () => {
      const head = snake[0];
      let target = null, bestDist = Infinity;
      for (let c = 0; c < cols; c++) {
        for (let r = 0; r < rows; r++) {
          if (grid[c][r] !== "NONE" && !eaten.has(`${c},${r}`)) {
            const dist = Math.abs(c - head.x) + Math.abs(r - head.y);
            if (dist < bestDist) { bestDist = dist; target = { x: c, y: r }; }
          }
        }
      }
      if (!target) return;
      const opts = [{ x: 1, y: 0 }, { x: -1, y: 0 }, { x: 0, y: 1 }, { x: 0, y: -1 }]
        .filter((d) => !(d.x === -dir.x && d.y === -dir.y));
      opts.sort((a, b) => {
        const na = { x: (head.x + a.x + cols) % cols, y: (head.y + a.y + rows) % rows };
        const nb = { x: (head.x + b.x + cols) % cols, y: (head.y + b.y + rows) % rows };
        const hitA = snake.some((s) => s.x === na.x && s.y === na.y) ? 999 : 0;
        const hitB = snake.some((s) => s.x === nb.x && s.y === nb.y) ? 999 : 0;
        return (hitA + Math.abs(na.x - target.x) + Math.abs(na.y - target.y)) - (hitB + Math.abs(nb.x - target.x) + Math.abs(nb.y - target.y));
      });
      if (opts[0]) nextDir = opts[0];
    };
    const draw = () => {
      ctx.fillStyle = "#F4EFE4"; ctx.fillRect(0, 0, canvas.width, canvas.height);
      for (let c = 0; c < cols; c++) {
        for (let r = 0; r < rows; r++) {
          const lvl = eaten.has(`${c},${r}`) ? "NONE" : grid[c][r];
          const x = 1 + c * pitch, y = 1 + r * pitch;
          ctx.fillStyle = COLORS[lvl] || COLORS.NONE;
          ctx.fillRect(x, y, cell, cell);
          ctx.strokeStyle = lvl === "NONE" ? "#CFC6B4" : "#111111";
          ctx.lineWidth = lvl === "NONE" ? 0.6 : 1;
          ctx.strokeRect(x + 0.5, y + 0.5, cell - 1, cell - 1);
        }
      }
      for (let i = snake.length - 1; i >= 0; i--) {
        const seg = snake[i], x = 1 + seg.x * pitch, y = 1 + seg.y * pitch;
        if (i === 0) {
          ctx.fillStyle = "#E5F344"; ctx.fillRect(x - 0.5, y - 0.5, cell + 1, cell + 1);
          ctx.strokeStyle = "#111111"; ctx.lineWidth = 1.4; ctx.strokeRect(x - 0.5, y - 0.5, cell + 1, cell + 1);
          ctx.fillStyle = "#111111"; ctx.fillRect(x + 1.6, y + 2, 1.8, 2.5); ctx.fillRect(x + 5.6, y + 2, 1.8, 2.5);
        } else {
          ctx.fillStyle = i % 2 === 1 ? "#D93030" : "#E5F344";
          ctx.fillRect(x + 0.5, y + 0.5, cell - 1, cell - 1);
          ctx.strokeStyle = "#111111"; ctx.lineWidth = 1; ctx.strokeRect(x + 0.5, y + 0.5, cell - 1, cell - 1);
        }
      }
    };
    const step = () => {
      if (paused) return;
      if (autoMode) autoPickDir();
      dir = nextDir;
      const head = { x: (snake[0].x + dir.x + cols) % cols, y: (snake[0].y + dir.y + rows) % rows };
      if (!autoMode && snake.some((s) => s.x === head.x && s.y === head.y)) {
        beep(170, 0.14, "sawtooth"); resetGame(false); toast("CRASH! Press Restart."); return;
      }
      snake.unshift(head);
      const key = `${head.x},${head.y}`;
      if (grid[head.x][head.y] !== "NONE" && !eaten.has(key)) {
        eaten.add(key);
        score += grid[head.x][head.y] === "FOURTH_QUARTILE" ? 50 : grid[head.x][head.y] === "THIRD_QUARTILE" ? 30 : 10;
        if (score > best) { best = score; safeSet("ur_sriram_snake_best", best); }
        beep(720, 0.04);
        if (eaten.size >= totalTargets && totalTargets > 0) setTimeout(() => resetGame(autoMode), 800);
      } else snake.pop();
      if (snake.length > 16) snake.pop();
      updateHud(); draw();
    };
    const setDir = (dx, dy) => {
      if (dx === -dir.x && dy === -dir.y) return;
      autoMode = false; nextDir = { x: dx, y: dy }; updateHud(); beep(420, 0.025);
    };
    window.addEventListener("keydown", (e) => {
      // NEVER hijack typing inside Terminal, Notes, or Spotlight!
      if (e.target.closest("input, textarea, select")) return;
      if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(e.key)) e.preventDefault();
      if (e.key === "ArrowUp" || e.key.toLowerCase() === "w") setDir(0, -1);
      else if (e.key === "ArrowDown" || e.key.toLowerCase() === "s") setDir(0, 1);
      else if (e.key === "ArrowLeft" || e.key.toLowerCase() === "a") setDir(-1, 0);
      else if (e.key === "ArrowRight" || e.key.toLowerCase() === "d") setDir(1, 0);
      else if (e.key === " ") { paused = !paused; updateHud(); }
    });
    $$("[data-dir]").forEach((b) => b.addEventListener("click", () => {
      const m = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] }[b.dataset.dir];
      if (m) setDir(m[0], m[1]);
    }));
    btnPause.addEventListener("click", () => { paused = !paused; updateHud(); });
    $("#snk-restart").addEventListener("click", () => { resetGame(false); toast("Manual mode — Arrow/WASD!"); });
    btnAuto.addEventListener("click", () => { autoMode = !autoMode; updateHud(); });
    state.toggleSnakeAuto = () => { autoMode = !autoMode; openWindow("snake"); updateHud(); };
    updateHud(); draw(); setInterval(step, 115);
  }

  // Menus & Right-Click Context Menu
  function handleAction(act) {
    if (act.startsWith("open-") && state.windows.has(act.slice(5))) openWindow(act.slice(5));
    else if (act === "open-all") { state.windows.forEach((w, id) => { if (id !== "trash") w.el.classList.remove("hidden", "shaded"); }); renderTaskbar(); }
    else if (act === "open-github") window.open("https://github.com/ur-sriram/ur-sriram", "_blank", "noopener");
    else if (act === "open-spotlight") state.openSpotlight?.();
    else if (act === "new-note") { openWindow("notes"); $("#note-new")?.click(); }
    else if (act === "reset-layout") resetLayout();
    else if (act === "tidy-windows") cascadeWindows();
    else if (act === "theme-zine") applyTheme("zine");
    else if (act === "theme-acid") applyTheme("acid");
    else if (act === "theme-paper") applyTheme("paper");
    else if (act === "theme-inverted") applyTheme("inverted");
    else if (act === "cycle-theme") {
      const order = ["zine", "acid", "paper", "inverted"];
      applyTheme(order[(order.indexOf(state.theme) + 1) % order.length]);
      toast(`Theme: ${state.theme}`);
    } else if (act === "toggle-sound") {
      state.sound = !state.sound;
      $("#lbl-sound").textContent = `Sound FX: ${state.sound ? "ON" : "OFF"}`;
      if (state.sound) beep(680, 0.06);
      saveLayout();
    } else if (act === "respin-dials") { openWindow("welcome"); spinSlotDials(); }
    else if (act === "snake-auto") state.toggleSnakeAuto?.();
    else if (act === "replay-boot") runBootSplash(true);
    else if (act === "about-mac") showInfo("About This Mac", `<b>ur-sriram OS 6.0.8</b><br>Editorial-Punk Edition<br><br><b>Live Data:</b> ${state.stats.updatedAt}<br><b>Stars:</b> ${state.stats.stars} · <b>Contribs:</b> ${state.stats.contribs}<br><b>Repos:</b> ${state.stats.repos} · <b>Followers:</b> ${state.stats.followers}`);
  }

  function wireMenus() {
    const closeAll = () => {
      $$(".menu-dropdown").forEach((m) => { m.hidden = true; });
      $$(".menu-trigger").forEach((b) => b.classList.remove("active"));
      $("#context-menu").hidden = true;
    };
    $$(".menu-trigger").forEach((btn) => btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const menu = $(`#menu-${btn.dataset.menu}`);
      const wasOpen = !menu.hidden;
      closeAll();
      if (!wasOpen) { menu.hidden = false; btn.classList.add("active"); beep(520, 0.03); }
    }));
    document.addEventListener("click", closeAll);
    $("#btn-apple").addEventListener("click", () => handleAction("about-mac"));
    $("#info-close").addEventListener("click", () => { $("#info-modal").hidden = true; });
    $("#info-modal").addEventListener("click", (e) => { if (e.target.id === "info-modal") e.target.hidden = true; });
    $$("[data-action]").forEach((b) => b.addEventListener("click", () => { const a = b.dataset.action; closeAll(); handleAction(a); }));
    $$("[data-open]").forEach((b) => b.addEventListener("click", () => openWindow(b.dataset.open)));

    // Right-click desktop context menu
    $("#desk").addEventListener("contextmenu", (e) => {
      if (e.target.closest("input, textarea")) return;
      e.preventDefault();
      const cm = $("#context-menu");
      cm.style.left = `${Math.min(window.innerWidth - 210, e.clientX)}px`;
      cm.style.top = `${Math.min(window.innerHeight - 220, e.clientY)}px`;
      cm.hidden = false;
    });
  }

  async function boot() {
    updateClock(); setInterval(updateClock, 20000);

    const [profRes, statsRes, contribRes] = await Promise.all([
      fetch("./data/profile.json"),
      fetch("./data/stats.json"),
      fetch("./data/contributions.json"),
    ]);
    state.profile = await profRes.json();
    state.stats = await statsRes.json();
    state.contrib = await contribRes.json();

    const p = state.profile, s = state.stats;
    const layout = defaultLayout();

    $("#status-stats").textContent = `★${s.stars} · ${s.contribs}C · ${s.repos}R · ${s.followers}F`;

    // 1. Welcome + 4 MECHANICAL SLOT DIALS inside first OS window!
    const parts = p.identity.greeting.split(" ");
    const name = parts.pop();
    createWindow("welcome", "Welcome", "Welcome to Macintosh", `
      <div class="hero-grid">
        <img id="hero-mac" class="happy-mac" src="./media/mac_open.png" alt="Happy Mac">
        <div style="flex:1">
          <h1 class="hero-greeting">${parts.join(" ")} <span class="hl-lime">${name}</span></h1>
          <p class="hero-role">${p.identity.role}</p>
          <p class="hero-prompt">&gt; <span id="hero-prompt-text"></span><span class="cursor-blink"></span></p>
          <div class="quick-btns">
            <button class="q-btn primary" type="button" data-jump="terminal">Terminal</button>
            <button class="q-btn" type="button" data-jump="finder">Finder</button>
            <button class="q-btn" type="button" data-jump="paint">Paint</button>
            <button class="q-btn danger" type="button" data-jump="snake">Snake &#x2193;</button>
          </div>
        </div>
      </div>
      ${buildSlotDialsHTML(s)}
    `, { ...layout.welcome, width: layout.welcome.w, tornLime: true, tornRed: true });

    // 2. Tools
    const toolsHTML = p.tools.categories.map((cat, ri) => `
      <div class="tool-row">
        <span class="tool-cat">${cat.label}</span>
        ${cat.items.map((item, ci) => `<button class="tool-pill ${(ri + ci) % 3 === 1 ? "dark" : ""}" data-tool="${item}" type="button">${item}</button>`).join("")}
      </div>`).join("");
    createWindow("tools", "Tools", `${p.tools.window_title} — Click to filter`, toolsHTML, { ...layout.tools, width: layout.tools.w, pin: true });

    // 3. Terminal.exe
    createWindow("terminal", "Terminal", "Terminal.exe — sh", `
      <div id="term-out" class="term-box"></div>
      <div class="term-input-row">
        <span class="term-prompt">$</span>
        <input id="term-input" class="term-input" type="text" placeholder="type 'neofetch', 'stats', or 'help'..." autocomplete="off">
      </div>
    `, { ...layout.terminal, width: layout.terminal.w, tornRed: true });

    // 4. Projects
    createWindow("projects", "Projects", "Projects/ — Selected Builds", `
      <div class="proj-filter-bar">
        <span id="proj-filter-label">Click a tool in Tools.txt to filter</span>
        <button id="proj-clear" class="q-btn" type="button" style="padding:2px 6px;font-size:10px">ALL</button>
      </div>
      <div class="proj-grid">
        ${p.projects.items.map((pr) => `
          <a class="proj-card" href="${pr.url}" target="_blank" rel="noopener" data-search="${pr.repo} ${pr.desc} ${pr.lang} ${pr.badge}">
            <div class="proj-top"><span class="proj-badge ${pr.accent}">${pr.badge}</span><span>${pr.stars > 0 ? `★ ${pr.stars}` : ""}</span></div>
            <div class="proj-name">${pr.repo}</div>
            <p class="proj-desc">${pr.desc}</p>
            <div class="proj-meta"><span>${pr.lang}</span><span>OPEN &#x2197;</span></div>
          </a>`).join("")}
      </div>
    `, { ...layout.projects, width: layout.projects.w, tornRed: true });

    // 5. Finder.app
    createWindow("finder", "Finder", "Finder.app — Macintosh HD", `
      <div class="finder-toolbar">
        <div class="finder-tabs">
          <button class="q-btn" type="button" data-fpath="root">HD</button>
          <button class="q-btn" type="button" data-fpath="Projects">Projects</button>
          <button class="q-btn" type="button" data-fpath="Archive">Archive (${p.archive.length})</button>
          <button class="q-btn" type="button" data-fpath="Skills">Skills</button>
        </div>
        <button class="q-btn primary" type="button" id="finder-view-toggle">VIEW: GRID</button>
      </div>
      <div id="finder-crumb" style="font-size:10px;color:#4A463E;margin-bottom:6px"></div>
      <div id="finder-items" class="finder-items grid"></div>
    `, { ...layout.finder, width: layout.finder.w, tornLime: true });

    // 6. System Monitor (live GitHub breakdown)
    const maxLang = Math.max(1, ...(s.languages || []).map((l) => l.count));
    createWindow("monitor", "Monitor", "System Monitor — Live GitHub Stats", `
      ${(s.languages || []).map((l, idx) => `
        <div class="lang-bar-row">
          <div class="lang-bar-head"><span>${l.name}</span><span>${l.count} repos</span></div>
          <div class="lang-bar-track"><div class="lang-bar-fill ${idx === 1 ? "red" : idx === 2 ? "dark" : ""}" style="width:${Math.round((l.count / maxLang) * 100)}%"></div></div>
        </div>`).join("")}
      <div class="stat-kv">
        <div><b>Streak:</b> ${s.currentStreak}d (best ${s.longestStreak}d)</div>
        <div><b>Peak:</b> ${s.peakDay.count} (${s.peakDay.date.slice(5)})</div>
        <div><b>Commits:</b> ${s.commits}</div>
        <div><b>PRs / Issues:</b> ${s.prs} / ${s.issues}</div>
      </div>
      <div style="margin-top:6px;font-size:9.5px;color:#4A463E">Auto-synced daily via GitHub Actions (${s.updatedAt})</div>
    `, { ...layout.monitor, width: layout.monitor.w, pin: true });

    // 7. About & Up To & Connect
    createWindow("about", "About", p.about.window_title, `
      <p style="font-weight:700;font-size:14.5px;margin:0 0 6px">${p.about.headline}</p>
      <p style="margin:0 0 6px"><b>${p.about.line1}</b></p>
      <p style="margin:0;color:#2b2823">${p.about.lines.join(" ")}</p>
    `, { ...layout.about, width: layout.about.w, tornLime: true });

    createWindow("upto", "UpTo", p.upto.window_title, `
      <div class="upto-row">
        <img class="mascot-bob" src="./media/mascot.png" alt="Zine mascot">
        <ul class="upto-list">${p.upto.bullets.map((b) => `<li>${b.join(" ")}</li>`).join("")}</ul>
      </div>
    `, { ...layout.upto, width: layout.upto.w, tornRed: true, pin: true });

    createWindow("connect", "Connect", "Connect.app", `
      <div class="conn-grid">
        ${p.connect.cards.map((c) => `<a class="conn-card ${c.accent}" href="${c.url}" target="_blank" rel="noopener"><span>${c.label}<br><small style="font-weight:400;opacity:0.75">${c.subtitle}</small></span><span>&#x2197;</span></a>`).join("")}
      </div>
    `, { ...layout.connect, width: layout.connect.w, tornLime: true });

    // 8. Notes.txt (persistent scratchpad, starts hidden)
    createWindow("notes", "Notes", "Notes.txt — Local Scratchpad", `
      <div class="notes-bar">
        <button id="note-new" class="q-btn primary" type="button">+ New</button>
        <button id="note-del" class="q-btn danger" type="button">Delete</button>
        <button id="note-export" class="q-btn" type="button">Export .txt</button>
      </div>
      <div id="note-tabs" class="note-tabs"></div>
      <textarea id="notes-ta" class="notes-textarea" placeholder="Write something..."></textarea>
    `, { ...layout.notes, width: layout.notes.w, startHidden: true });

    // 9. Paint.exe (starts hidden)
    createWindow("paint", "Paint", "Paint.exe — Zine Pixel Pad", `
      <div class="paint-tools">
        <button class="swatch active" data-color="#111111" style="background:#111111" title="Ink" type="button"></button>
        <button class="swatch" data-color="#D93030" style="background:#D93030" title="Crimson" type="button"></button>
        <button class="swatch" data-color="#E5F344" style="background:#E5F344" title="Acid Lime" type="button"></button>
        <button class="swatch" data-color="#F4EFE4" style="background:#F4EFE4" title="Eraser" type="button"></button>
        <select id="paint-size" class="q-btn" style="padding:2px 4px">
          <option value="3">S</option><option value="6" selected>M</option><option value="12">L</option>
        </select>
        <button id="paint-undo" class="q-btn" type="button">Undo</button>
        <button id="paint-clear" class="q-btn danger" type="button">Clear</button>
        <button id="paint-save" class="q-btn primary" type="button">PNG</button>
      </div>
      <div class="paint-canvas-wrap"><canvas id="paint-canvas"></canvas></div>
    `, { ...layout.paint, width: layout.paint.w, startHidden: true });

    // 10. Trash Easter Egg (starts hidden)
    createWindow("trash", "Trash", "Trash — 1 item", `
      <p style="margin:0 0 10px">Nothing broken here — just 404 drafts, old CSS floats, and unused boilerplate badges.</p>
      <button id="btn-empty-trash" class="q-btn danger" type="button">EMPTY TRASH</button>
    `, { ...layout.trash, width: layout.trash.w, startHidden: true });

    // 11. Snake.exe — LAST window at the end of the OS page!
    createWindow("snake", "Snake", `Snake.exe — ${s.contribs} contributions (live sync)`, `
      <div class="snake-hud">
        <span>SCORE: <b id="snk-score">0</b> &nbsp;|&nbsp; BEST: <b id="snk-best">0</b></span>
        <span>EATEN: <b id="snk-targets">0/0</b></span>
      </div>
      <div class="snake-canvas-wrap"><canvas id="snake-canvas" aria-label="Playable contribution snake game"></canvas></div>
      <div class="snake-progress-wrap"><div id="snk-progress" class="snake-progress-fill"></div></div>
      <div class="snake-controls">
        <div class="quick-btns">
          <button id="snk-auto" class="q-btn primary" type="button">AUTO: ON</button>
          <button id="snk-pause" class="q-btn" type="button">PAUSE</button>
          <button id="snk-restart" class="q-btn danger" type="button">RESTART</button>
        </div>
        <div class="dpad" aria-label="Touch directional pad">
          <span></span><button data-dir="up" type="button">&#x25B2;</button><span></span>
          <button data-dir="left" type="button">&#x25C0;</button>
          <button data-dir="down" type="button">&#x25BC;</button>
          <button data-dir="right" type="button">&#x25B6;</button>
        </div>
      </div>
    `, { ...layout.snake, width: layout.snake.w, tornLime: true, pin: true });

    // Restore saved state safely
    const saved = safeGet(STORE_KEY, null);
    if (saved && saved.wins) {
      if (saved.theme) applyTheme(saved.theme);
      if (saved.sound) { state.sound = true; $("#lbl-sound").textContent = "Sound FX: ON"; }
      Object.entries(saved.wins).forEach(([id, st]) => {
        const w = state.windows.get(id);
        if (!w || !st) return;
        if (typeof st.x === "number") w.el.style.left = `${st.x}px`;
        if (typeof st.y === "number") w.el.style.top = `${st.y}px`;
        if (typeof st.w === "number") w.el.style.width = `${st.w}px`;
        w.el.classList.toggle("hidden", !!st.hidden);
        w.el.classList.toggle("shaded", !!st.shaded);
      });
    }

    // Wire interactive handlers
    $$("[data-jump]").forEach((b) => b.addEventListener("click", () => openWindow(b.dataset.jump)));
    $$(".dial-unit").forEach((d) => d.addEventListener("click", () => spinSlotDials(d)));
    $$(".tool-pill").forEach((pill) => pill.addEventListener("click", () => { beep(640, 0.03); applyProjectFilter(pill.dataset.tool); }));
    $("#proj-clear").addEventListener("click", () => { state.filter = "___reset___"; applyProjectFilter("___reset___"); });
    $$("[data-fpath]").forEach((b) => b.addEventListener("click", () => { state.finderPath = b.dataset.fpath; renderFinder(); }));
    $("#finder-view-toggle").addEventListener("click", (e) => {
      state.finderView = state.finderView === "grid" ? "list" : "grid";
      e.target.textContent = `VIEW: ${state.finderView.toUpperCase()}`;
      renderFinder();
    });
    $("#btn-empty-trash").addEventListener("click", () => {
      beep(200, 0.08, "sawtooth");
      toast("Trash emptied! (+0 KB freed, pure zine energy retained)");
      state.windows.get("trash").el.classList.add("hidden");
      renderTaskbar();
    });

    wireMenus();
    initTerminal();
    renderFinder();
    initNotes();
    initPaint();
    initSpotlight();
    initSnake(state.contrib);
    startHeroEffects(p.identity.tagline);
    state.windows.get("welcome").focus();
    renderTaskbar();
    runBootSplash(false);
  }

  boot().catch((err) => {
    console.error("Web OS boot failed:", err);
    toast("Failed to load profile data.");
  });
})();
