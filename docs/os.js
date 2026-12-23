(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  const state = {
    profile: null,
    contrib: null,
    z: 100,
    sound: false,
    filter: null,
    audioCtx: null,
    windows: new Map(),
  };

  // Optional retro Web Audio synth blips (muted until toggled ON in View menu)
  function beep(freq = 520, dur = 0.05, type = "square") {
    if (!state.sound) return;
    try {
      state.audioCtx = state.audioCtx || new (window.AudioContext || window.webkitAudioContext)();
      const osc = state.audioCtx.createOscillator();
      const gain = state.audioCtx.createGain();
      osc.type = type;
      osc.frequency.value = freq;
      gain.gain.value = 0.04;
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
    const hh = String(now.getHours()).padStart(2, "0");
    const mm = String(now.getMinutes()).padStart(2, "0");
    $("#menu-clock").textContent = `${hh}:${mm}`;
  }

  // Create a draggable editorial-punk System 6 window
  function createWindow(id, title, bodyHTML, opts = {}) {
    const el = document.createElement("section");
    el.className = "win";
    el.dataset.winId = id;
    el.style.width = `${opts.width || 460}px`;
    el.style.left = `${opts.x ?? 40}px`;
    el.style.top = `${opts.y ?? 54}px`;
    el.style.zIndex = String(++state.z);
    if (opts.startHidden) el.classList.add("hidden");

    const deco = [];
    if (opts.tape !== false) {
      deco.push('<img class="win-tape tl" src="./media/tape_a.png" alt="">');
      deco.push('<img class="win-tape br" src="./media/tape_b.png" alt="">');
    }
    if (opts.tornLime) deco.push('<img class="win-torn lime" src="./media/torn_lime.png" alt="">');
    if (opts.tornRed)  deco.push('<img class="win-torn red" src="./media/torn_red.png" alt="">');
    if (opts.pin)      deco.push('<img class="win-pin" src="./media/pin_d.png" alt="">');

    el.innerHTML = `
      ${deco.join("")}
      <div class="win-titlebar">
        <button class="win-box-btn close" title="Close" type="button" aria-label="Close ${title}"></button>
        <span class="win-title">${title}</span>
        <button class="win-box-btn zoom" title="Zoom" type="button" aria-label="Zoom ${title}"></button>
      </div>
      <div class="win-body">${bodyHTML}</div>
    `;

    const focus = () => {
      $$(".win").forEach((w) => w.classList.remove("active"));
      el.classList.add("active");
      el.style.zIndex = String(++state.z);
    };
    el.addEventListener("pointerdown", focus);

    $(".close", el).addEventListener("click", (e) => {
      e.stopPropagation();
      el.classList.add("hidden");
      beep(240, 0.05);
      toast(`Closed ${title} (click icon or File menu to reopen)`);
    });

    let zoomed = false;
    let savedW = opts.width || 460;
    $(".zoom", el).addEventListener("click", (e) => {
      e.stopPropagation();
      zoomed = !zoomed;
      el.style.width = zoomed ? `${Math.min(window.innerWidth - 48, savedW + 140)}px` : `${savedW}px`;
      beep(zoomed ? 660 : 440, 0.04);
      focus();
    });

    // Pointer drag (desktop only; mobile stacks cleanly via CSS)
    const bar = $(".win-titlebar", el);
    bar.addEventListener("pointerdown", (e) => {
      if (e.target.closest("button") || window.innerWidth <= 768) return;
      focus();
      const rect = el.getBoundingClientRect();
      const parentRect = $("#windows-layer").getBoundingClientRect();
      const ox = e.clientX - rect.left;
      const oy = e.clientY - rect.top;
      bar.setPointerCapture(e.pointerId);

      const onMove = (ev) => {
        const nx = Math.max(0, Math.min(window.innerWidth - 100, ev.clientX - parentRect.left - ox));
        const ny = Math.max(0, ev.clientY - parentRect.top - oy);
        el.style.left = `${nx}px`;
        el.style.top = `${ny}px`;
      };
      const onUp = () => {
        bar.removeEventListener("pointermove", onMove);
        bar.removeEventListener("pointerup", onUp);
      };
      bar.addEventListener("pointermove", onMove);
      bar.addEventListener("pointerup", onUp);
    });

    $("#windows-layer").appendChild(el);
    state.windows.set(id, { el, defaultPos: { x: opts.x ?? 40, y: opts.y ?? 54, w: opts.width || 460 }, focus });
    return el;
  }

  function openWindow(id) {
    const w = state.windows.get(id);
    if (!w) return;
    w.el.classList.remove("hidden");
    w.focus();
    beep(580, 0.04);
    if (window.innerWidth <= 768) {
      w.el.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  function defaultLayout() {
    const vw = window.innerWidth;
    const avail = Math.max(760, vw - 124); // Reserve right lane for desktop icons!
    const gap = 24;
    const col1W = Math.min(500, Math.round((avail - gap) * 0.48));
    const col2W = Math.min(500, avail - gap - col1W - 20);
    const col2 = 24 + col1W + gap;
    return {
      welcome:  { x: 24, y: 18, w: col1W },
      snake:    { x: 24, y: 274, w: col1W },
      tools:    { x: col2, y: 18, w: col2W },
      projects: { x: col2, y: 318, w: col2W },
      about:    { x: 24, y: 544, w: col1W },
      upto:     { x: col2, y: 696, w: col2W },
      connect:  { x: 24, y: 760, w: col1W },
      trash:    { x: 340, y: 210, w: 330 },
    };
  }

  function resetLayout() {
    const layout = defaultLayout();
    state.windows.forEach((w, id) => {
      const p = layout[id];
      if (!p) return;
      w.el.style.left = `${p.x}px`;
      w.el.style.top = `${p.y}px`;
      w.el.style.width = `${p.w}px`;
      if (id !== "trash") w.el.classList.remove("hidden");
    });
    openWindow("welcome");
    toast("Desktop layout reset.");
  }

  function cascadeWindows() {
    let i = 0;
    state.windows.forEach((w, id) => {
      if (id === "trash") return;
      w.el.classList.remove("hidden");
      w.el.style.left = `${34 + i * 32}px`;
      w.el.style.top = `${24 + i * 32}px`;
      w.el.style.zIndex = String(++state.z);
      i++;
    });
    toast("Cascaded all windows.");
  }

  // Happy Mac Blink + Typing Loop (preload variants to avoid aborted swaps)
  function startHeroEffects(tagline) {
    ["./media/mac_blink.png", "./media/mac_led.png", "./media/mac_open.png"].forEach((u) => {
      const img = new Image();
      img.src = u;
    });
    const mac = $("#hero-mac");
    const promptEl = $("#hero-prompt-text");
    let i = 0;
    const typeTick = () => {
      if (promptEl && i <= tagline.length) {
        promptEl.textContent = tagline.slice(0, i++);
        setTimeout(typeTick, 55);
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

  // Filter Projects by selected tool keyword
  function applyProjectFilter(term) {
    state.filter = state.filter === term ? null : term;
    $$(".tool-pill").forEach((p) => p.classList.toggle("selected", p.dataset.tool === state.filter));
    const lbl = $("#proj-filter-label");
    let matches = 0;
    $$(".proj-card").forEach((card) => {
      if (!state.filter) {
        card.classList.remove("match", "dim");
        matches++;
        return;
      }
      const hay = card.dataset.search.toLowerCase();
      const needle = state.filter.toLowerCase();
      const hit = hay.includes(needle) || (needle === "workers" && hay.includes("cloudflare")) || (needle === "durable obj" && hay.includes("do")) || (needle === "postgres" && hay.includes("sql")) || (needle === "ai agents" && hay.includes("ai")) || (needle === "typescript" && hay.includes("ts"));
      card.classList.toggle("match", hit);
      card.classList.toggle("dim", !hit);
      if (hit) matches++;
    });
    if (lbl) lbl.textContent = state.filter ? `Filter: "${state.filter}" (${matches} match)` : "Click a tool in Tools.txt to filter";
    if (state.filter) openWindow("projects");
  }

  // -------------------------------------------------------------------------
  // Playable Contribution Snake.exe (locked to zine palette!)
  // -------------------------------------------------------------------------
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

    const cols = cal.weeks.length;
    const rows = 7;
    const pitch = 11;
    const cell = 9;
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
    let dir = { x: 1, y: 0 };
    let nextDir = { x: 1, y: 0 };
    let eaten = new Set();
    let score = 0;
    let best = Number(localStorage.getItem("ur_sriram_snake_best") || "0");
    let paused = false;
    let autoMode = true;

    const hudScore = $("#snk-score");
    const hudBest = $("#snk-best");
    const hudTargets = $("#snk-targets");
    const hudProg = $("#snk-progress");
    const btnPause = $("#snk-pause");
    const btnAuto = $("#snk-auto");

    const updateHud = () => {
      hudScore.textContent = String(score);
      hudBest.textContent = String(best);
      hudTargets.textContent = `${eaten.size}/${totalTargets}`;
      hudProg.style.width = `${totalTargets ? (eaten.size / totalTargets) * 100 : 0}%`;
      btnAuto.textContent = autoMode ? "AUTO: ON" : "AUTO: OFF";
      btnAuto.classList.toggle("primary", autoMode);
      btnPause.textContent = paused ? "RESUME" : "PAUSE";
    };

    function resetGame(keepAuto = autoMode) {
      snake = [{ x: 2, y: 3 }, { x: 1, y: 3 }, { x: 0, y: 3 }];
      dir = { x: 1, y: 0 };
      nextDir = { x: 1, y: 0 };
      eaten = new Set();
      score = 0;
      paused = false;
      autoMode = keepAuto;
      updateHud();
    }

    function autoPickDir() {
      const head = snake[0];
      let target = null;
      let bestDist = Infinity;
      for (let c = 0; c < cols; c++) {
        for (let r = 0; r < rows; r++) {
          const key = `${c},${r}`;
          if (grid[c][r] !== "NONE" && !eaten.has(key)) {
            const dist = Math.abs(c - head.x) + Math.abs(r - head.y);
            if (dist < bestDist) { bestDist = dist; target = { x: c, y: r }; }
          }
        }
      }
      if (!target) return;
      const opts = [
        { x: 1, y: 0 }, { x: -1, y: 0 }, { x: 0, y: 1 }, { x: 0, y: -1 },
      ].filter((d) => !(d.x === -dir.x && d.y === -dir.y));

      opts.sort((a, b) => {
        const na = { x: (head.x + a.x + cols) % cols, y: (head.y + a.y + rows) % rows };
        const nb = { x: (head.x + b.x + cols) % cols, y: (head.y + b.y + rows) % rows };
        const hitA = snake.some((s) => s.x === na.x && s.y === na.y) ? 999 : 0;
        const hitB = snake.some((s) => s.x === nb.x && s.y === nb.y) ? 999 : 0;
        return (hitA + Math.abs(na.x - target.x) + Math.abs(na.y - target.y)) - (hitB + Math.abs(nb.x - target.x) + Math.abs(nb.y - target.y));
      });
      if (opts[0]) nextDir = opts[0];
    }

    function draw() {
      ctx.fillStyle = "#F4EFE4";
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      for (let c = 0; c < cols; c++) {
        for (let r = 0; r < rows; r++) {
          const key = `${c},${r}`;
          const lvl = eaten.has(key) ? "NONE" : grid[c][r];
          const x = 1 + c * pitch;
          const y = 1 + r * pitch;
          ctx.fillStyle = COLORS[lvl] || COLORS.NONE;
          ctx.fillRect(x, y, cell, cell);
          ctx.strokeStyle = lvl === "NONE" ? "#CFC6B4" : "#111111";
          ctx.lineWidth = lvl === "NONE" ? 0.6 : 1;
          ctx.strokeRect(x + 0.5, y + 0.5, cell - 1, cell - 1);
        }
      }

      // Draw Snake (tail -> head)
      for (let i = snake.length - 1; i >= 0; i--) {
        const seg = snake[i];
        const x = 1 + seg.x * pitch;
        const y = 1 + seg.y * pitch;
        if (i === 0) {
          ctx.fillStyle = "#E5F344";
          ctx.fillRect(x - 0.5, y - 0.5, cell + 1, cell + 1);
          ctx.strokeStyle = "#111111";
          ctx.lineWidth = 1.4;
          ctx.strokeRect(x - 0.5, y - 0.5, cell + 1, cell + 1);
          ctx.fillStyle = "#111111";
          ctx.fillRect(x + 1.6, y + 2, 1.8, 2.5);
          ctx.fillRect(x + 5.6, y + 2, 1.8, 2.5);
        } else {
          ctx.fillStyle = i % 2 === 1 ? "#D93030" : "#E5F344";
          ctx.fillRect(x + 0.5, y + 0.5, cell - 1, cell - 1);
          ctx.strokeStyle = "#111111";
          ctx.lineWidth = 1;
          ctx.strokeRect(x + 0.5, y + 0.5, cell - 1, cell - 1);
        }
      }
    }

    function step() {
      if (paused) return;
      if (autoMode) autoPickDir();
      dir = nextDir;
      const head = {
        x: (snake[0].x + dir.x + cols) % cols,
        y: (snake[0].y + dir.y + rows) % rows,
      };
      if (!autoMode && snake.some((s) => s.x === head.x && s.y === head.y)) {
        beep(170, 0.14, "sawtooth");
        toast("CRASH! Press Restart or keep playing.");
        resetGame(false);
        return;
      }
      snake.unshift(head);
      const key = `${head.x},${head.y}`;
      if (grid[head.x][head.y] !== "NONE" && !eaten.has(key)) {
        eaten.add(key);
        const pts = grid[head.x][head.y] === "FOURTH_QUARTILE" ? 50 : grid[head.x][head.y] === "THIRD_QUARTILE" ? 30 : 10;
        score += pts;
        if (score > best) {
          best = score;
          localStorage.setItem("ur_sriram_snake_best", String(best));
        }
        beep(720, 0.045);
        if (eaten.size >= totalTargets && totalTargets > 0) {
          beep(920, 0.12);
          toast(`Cleared all ${totalTargets} active days! Score: ${score}`);
          setTimeout(() => resetGame(autoMode), 900);
        }
      } else {
        snake.pop();
      }
      if (snake.length > 16) snake.pop();
      updateHud();
      draw();
    }

    const setDir = (dx, dy) => {
      if (dx === -dir.x && dy === -dir.y) return;
      autoMode = false;
      nextDir = { x: dx, y: dy };
      updateHud();
      beep(420, 0.025);
    };

    window.addEventListener("keydown", (e) => {
      if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(e.key)) e.preventDefault();
      if (e.key === "ArrowUp" || e.key.toLowerCase() === "w") setDir(0, -1);
      else if (e.key === "ArrowDown" || e.key.toLowerCase() === "s") setDir(0, 1);
      else if (e.key === "ArrowLeft" || e.key.toLowerCase() === "a") setDir(-1, 0);
      else if (e.key === "ArrowRight" || e.key.toLowerCase() === "d") setDir(1, 0);
      else if (e.key === " ") { paused = !paused; updateHud(); }
    });

    $$("[data-dir]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const m = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] }[btn.dataset.dir];
        if (m) setDir(m[0], m[1]);
      });
    });

    btnPause.addEventListener("click", () => { paused = !paused; updateHud(); });
    $("#snk-restart").addEventListener("click", () => { resetGame(false); toast("Manual mode — Arrow/WASD!"); });
    btnAuto.addEventListener("click", () => { autoMode = !autoMode; updateHud(); toast(autoMode ? "Auto-Pilot ON" : "Manual control ON"); });

    // Expose hook for Special menu
    state.toggleSnakeAuto = () => { autoMode = !autoMode; openWindow("snake"); updateHud(); };

    updateHud();
    draw();
    setInterval(step, 115);
  }

  // Menu Bar Wiring
  function wireMenus() {
    const closeAll = () => {
      $$(".menu-dropdown").forEach((m) => { m.hidden = true; });
      $$(".menu-trigger").forEach((b) => b.classList.remove("active"));
    };

    $$(".menu-trigger").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const menu = $(`#menu-${btn.dataset.menu}`);
        const wasOpen = !menu.hidden;
        closeAll();
        if (!wasOpen) {
          menu.hidden = false;
          btn.classList.add("active");
          beep(520, 0.03);
        }
      });
    });

    document.addEventListener("click", closeAll);
    $("#btn-apple").addEventListener("click", () => toast("System 6.0.8 Punk Edition — built by @ur-sriram"));

    $$("[data-action]").forEach((item) => {
      item.addEventListener("click", () => {
        const act = item.dataset.action;
        closeAll();
        if (act === "open-all") {
          state.windows.forEach((w, id) => { if (id !== "trash") w.el.classList.remove("hidden"); });
          toast("Opened all desktop windows.");
        } else if (act === "open-snake") {
          openWindow("snake");
        } else if (act === "reset-layout") {
          resetLayout();
        } else if (act === "open-github") {
          window.open("https://github.com/ur-sriram/ur-sriram", "_blank", "noopener");
        } else if (act === "toggle-grid") {
          $("#desk").classList.toggle("acid-grid");
        } else if (act === "toggle-grain") {
          $("#desk").classList.toggle("no-grain");
        } else if (act === "toggle-sound") {
          state.sound = !state.sound;
          $("#lbl-sound").textContent = `Sound FX: ${state.sound ? "ON" : "OFF"}`;
          if (state.sound) beep(680, 0.06);
          toast(state.sound ? "Retro synth FX enabled" : "Sound FX muted");
        } else if (act === "tidy-windows") {
          cascadeWindows();
        } else if (act === "snake-auto") {
          if (state.toggleSnakeAuto) state.toggleSnakeAuto();
        } else if (act === "open-trash") {
          openWindow("trash");
        } else if (act === "about-mac") {
          openWindow("welcome");
          toast("1984 silhouette × 2026 zine ink — Nano Banana + vanilla JS");
        }
      });
    });

    $$("[data-open]").forEach((btn) => {
      btn.addEventListener("click", () => openWindow(btn.dataset.open));
    });
  }

  async function boot() {
    updateClock();
    setInterval(updateClock, 20000);

    const [profileRes, contribRes] = await Promise.all([
      fetch("./data/profile.json"),
      fetch("./data/contributions.json"),
    ]);
    state.profile = await profileRes.json();
    state.contrib = await contribRes.json();

    const p = state.profile;
    const layout = defaultLayout();

    $("#status-left").textContent = `SYSTEM 6.0.8 // @${p.identity.github_id.toUpperCase()} // ${state.contrib.totalContributions} CONTRIBS`;

    // 1. Welcome window
    const parts = p.identity.greeting.split(" ");
    const name = parts.pop();
    createWindow("welcome", "Welcome to Macintosh", `
      <div class="hero-grid">
        <img id="hero-mac" class="happy-mac" src="./media/mac_open.png" alt="Happy Mac">
        <div>
          <h1 class="hero-greeting">${parts.join(" ")} <span class="hl-lime">${name}</span></h1>
          <p class="hero-role">${p.identity.role}</p>
          <p class="hero-prompt">&gt; <span id="hero-prompt-text"></span><span class="cursor-blink"></span></p>
          <div class="quick-btns">
            <button class="q-btn primary" type="button" data-jump="snake">Play Snake.exe</button>
            <button class="q-btn" type="button" data-jump="projects">Projects/</button>
            <button class="q-btn" type="button" data-jump="tools">Tools.txt</button>
            <button class="q-btn danger" type="button" data-jump="connect">Connect</button>
          </div>
        </div>
      </div>
    `, { ...layout.welcome, width: layout.welcome.w, tornLime: true, tornRed: true });

    // 2. Snake.exe window
    createWindow("snake", `Snake.exe  —  ${state.contrib.totalContributions} contributions (live sync)`, `
      <div class="snake-hud">
        <span>SCORE: <b id="snk-score">0</b> &nbsp;|&nbsp; BEST: <b id="snk-best">0</b></span>
        <span>EATEN: <b id="snk-targets">0/0</b></span>
      </div>
      <div class="snake-canvas-wrap">
        <canvas id="snake-canvas" aria-label="Playable contribution snake game"></canvas>
      </div>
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

    // 3. Tools window (interactive filter!)
    const toolsHTML = p.tools.categories.map((cat, ri) => `
      <div class="tool-row">
        <span class="tool-cat">${cat.label}</span>
        ${cat.items.map((item, ci) => `<button class="tool-pill ${(ri + ci) % 3 === 1 ? "dark" : ""}" data-tool="${item}" type="button">${item}</button>`).join("")}
      </div>
    `).join("");
    createWindow("tools", `${p.tools.window_title}  —  Click to filter`, toolsHTML, { ...layout.tools, width: layout.tools.w, pin: true });

    // 4. Projects window
    const projsHTML = `
      <div class="proj-filter-bar">
        <span id="proj-filter-label">Click a tool in Tools.txt to filter</span>
        <button id="proj-clear" class="q-btn" type="button" style="padding:2px 6px;font-size:10px">ALL</button>
      </div>
      <div class="proj-grid">
        ${p.projects.items.map((pr) => `
          <a class="proj-card" href="${pr.url}" target="_blank" rel="noopener" data-search="${pr.repo} ${pr.desc} ${pr.lang} ${pr.badge}">
            <div class="proj-top">
              <span class="proj-badge ${pr.accent}">${pr.badge}</span>
              <span>${pr.stars > 0 ? `★ ${pr.stars}` : ""}</span>
            </div>
            <div class="proj-name">${pr.repo}</div>
            <p class="proj-desc">${pr.desc}</p>
            <div class="proj-meta"><span>${pr.lang}</span><span>OPEN &#x2197;</span></div>
          </a>
        `).join("")}
      </div>
    `;
    createWindow("projects", "Projects/ — Selected Builds", projsHTML, { ...layout.projects, width: layout.projects.w, tornRed: true });

    // 5. About window
    createWindow("about", p.about.window_title, `
      <p style="font-weight:700;font-size:15px;margin:0 0 8px">${p.about.headline}</p>
      <p style="margin:0 0 8px"><b>${p.about.line1}</b></p>
      <p style="margin:0;color:#2b2823">${p.about.lines.join(" ")}</p>
    `, { ...layout.about, width: layout.about.w, tornLime: true });

    // 6. What I'm Up To window
    createWindow("upto", p.upto.window_title, `
      <div class="upto-row">
        <img class="mascot-bob" src="./media/mascot.png" alt="Zine mascot">
        <ul class="upto-list">
          ${p.upto.bullets.map((b) => `<li>${b.join(" ")}</li>`).join("")}
        </ul>
      </div>
    `, { ...layout.upto, width: layout.upto.w, tornRed: true, pin: true });

    // 7. Connect window
    createWindow("connect", "Connect.app", `
      <div class="conn-grid">
        ${p.connect.cards.map((c) => `
          <a class="conn-card ${c.accent}" href="${c.url}" target="_blank" rel="noopener">
            <span>${c.label}<br><small style="font-weight:400;opacity:0.75">${c.subtitle}</small></span>
            <span>&#x2197;</span>
          </a>
        `).join("")}
      </div>
    `, { ...layout.connect, width: layout.connect.w, tornLime: true });

    // 8. Trash Easter Egg (starts hidden)
    createWindow("trash", "Trash — 1 item", `
      <p style="margin:0 0 10px">Nothing broken here — just 404 drafts, old CSS floats, and unused boilerplate badges.</p>
      <button id="btn-empty-trash" class="q-btn danger" type="button">EMPTY TRASH</button>
    `, { ...layout.trash, width: layout.trash.w, startHidden: true });

    // Wire intra-window buttons
    $$("[data-jump]").forEach((b) => b.addEventListener("click", () => openWindow(b.dataset.jump)));
    $$(".tool-pill").forEach((pill) => pill.addEventListener("click", () => { beep(640, 0.03); applyProjectFilter(pill.dataset.tool); }));
    $("#proj-clear").addEventListener("click", () => { state.filter = "___reset___"; applyProjectFilter("___reset___"); });
    $("#btn-empty-trash").addEventListener("click", () => {
      beep(200, 0.08, "sawtooth");
      toast("Trash emptied! (+0 KB freed, pure zine energy retained)");
      state.windows.get("trash").el.classList.add("hidden");
    });

    wireMenus();
    startHeroEffects(p.identity.tagline);
    initSnake(state.contrib);
    openWindow("welcome");
  }

  boot().catch((err) => {
    console.error("Web OS boot failed:", err);
    toast("Failed to load profile data.");
  });
})();
