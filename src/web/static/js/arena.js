/* Territory Arena frontend controller — 60 FPS Canvas, instant client preview & zero-jank UX */
(() => {
    const PLAYER_COLORS = ["#38bdf8", "#f97316", "#a855f7", "#22c55e"];
    const SHAPE_LABELS = {
        square: "Carré",
        rectangle: "Rectangle",
        triangle: "Triangle",
        circle: "Cercle",
    };

    const state = {
        bootstrap: null,
        selectedBotId: null,
        editor: null,
        currentReplay: null,
        frameIdx: 0,
        liveGrid: null,
        liveGridTurn: -1,
        baseCanvas: null,
        baseCellSize: 20,
        scoreRefs: {},
        rafId: null,
        lastFrameTs: 0,
        playing: false,
        qualMatches: [],
        historyFilter: "all",
        historyLoaded: false,
        leaderboardLoaded: false,
        activeAdminTourId: null,
        adminPollTimer: null,
        editingAiBotId: null,
        pracPreviewRaf: null,
        admPreviewRaf: null,
    };

    const $ = (id) => document.getElementById(id);

    function isLightTheme() {
        return document.body.classList.contains("light-theme");
    }

    function swalThemed(opts) {
        const light = isLightTheme();
        return Swal.fire(Object.assign({
            background: light ? "#ffffff" : "#0e182a",
            color: light ? "#172033" : "#ecf3ff",
            confirmButtonColor: light ? "#0969da" : "#1f6feb",
        }, opts));
    }

    async function apiFetch(url, options = {}) {
        const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
        if (window.APP_CSRF_TOKEN) {
            headers["X-CSRF-Token"] = window.APP_CSRF_TOKEN;
        }
        const res = await fetch(url, Object.assign({}, options, { headers }));
        const data = await res.json().catch(() => ({}));
        if (!res.ok || data.success === false) {
            throw new Error(data.error || `Erreur HTTP ${res.status}`);
        }
        return data;
    }

    function escapeHtml(str) {
        return String(str || "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;");
    }

    function switchTab(tabName) {
        document.querySelectorAll(".arena-tab").forEach((b) => {
            b.classList.toggle("active", b.dataset.tab === tabName);
        });
        document.querySelectorAll(".arena-tab-panel").forEach((p) => {
            p.classList.toggle("active", p.id === `tab-${tabName}`);
        });
        if (tabName === "studio" && state.editor) {
            requestAnimationFrame(() => state.editor.refresh());
        }
        if (tabName === "practice") {
            if (!state.currentReplay) schedulePracticePreview();
            if (!state.historyLoaded) {
                state.historyLoaded = true;
                loadMyMatches().catch(() => {});
            }
        }
        if (tabName === "tournaments" && !state.leaderboardLoaded) {
            state.leaderboardLoaded = true;
            loadLeaderboard().catch(() => {});
        }
        if (tabName === "admin") {
            scheduleAdminPreview();
        }
    }

    function initEditor() {
        const ta = $("botCodeEditor");
        if (!ta || typeof CodeMirror === "undefined") return;
        state.editor = CodeMirror.fromTextArea(ta, {
            mode: "algo",
            theme: isLightTheme() ? "default" : "dracula",
            lineNumbers: true,
            indentUnit: 4,
            tabSize: 4,
            indentWithTabs: false,
            smartIndent: true,
            autoCloseBrackets: true,
            matchBrackets: true,
            styleActiveLine: true,
            foldGutter: true,
            gutters: ["CodeMirror-linenumbers", "CodeMirror-foldgutter"],
            extraKeys: { "Ctrl-Space": "autocomplete" },
        });
        if (window.AlgoEditorEnhancements && typeof window.AlgoEditorEnhancements.attach === "function") {
            window.AlgoEditorEnhancements.attach(state.editor);
        }
        window.addEventListener("themechange", () => {
            if (state.editor) {
                state.editor.setOption("theme", isLightTheme() ? "default" : "dracula");
            }
            if (state.currentReplay) {
                buildOffscreenBaseCanvas(state.currentReplay);
                renderFrame(state.frameIdx);
            } else {
                schedulePracticePreview();
            }
        });
    }

    function setCompileStatus(kind, html) {
        const bar = $("compileStatusBar");
        if (!bar) return;
        bar.className = "compile-status-bar" + (kind ? ` ${kind}` : "");
        bar.innerHTML = html;
    }

    function setPlaybackEnabled(enabled) {
        ["btnStepBack", "btnPlayPause", "btnStepForward", "btnRestart", "turnSlider"].forEach((id) => {
            const el = $(id);
            if (el) el.disabled = !enabled;
        });
    }

    // ── Instant Client-Side Grid Preview (< 1 ms, ZERO network lag) ──────────

    function mulberry32(seed) {
        let a = seed >>> 0;
        return () => {
            a |= 0;
            a = (a + 0x6D2B79F5) | 0;
            let t = Math.imul(a ^ (a >>> 15), 1 | a);
            t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
            return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
        };
    }

    function computeClientGridPreview(rawRows, rawCols, shape, wallDensity, seed, maxGrid) {
        const rows = Math.max(8, Math.min(maxGrid || 30, Math.floor(rawRows || 20)));
        let cols = Math.max(8, Math.min(maxGrid || 30, Math.floor(rawCols || 20)));
        if (shape === "square") cols = rows;
        const wd = Math.max(0, Math.min(0.25, Number(wallDensity) || 0));

        const mask = Array.from({ length: rows }, () => new Uint8Array(cols));
        let playableTotal = 0;

        if (shape === "circle") {
            const cr = (rows - 1) / 2;
            const cc = (cols - 1) / 2;
            const rx = Math.max(1, (rows - 1) / 2);
            const ry = Math.max(1, (cols - 1) / 2);
            for (let r = 0; r < rows; r++) {
                for (let c = 0; c < cols; c++) {
                    const d = ((r - cr) / rx) ** 2 + ((c - cc) / ry) ** 2;
                    if (d <= 1.02) {
                        mask[r][c] = 1;
                        playableTotal++;
                    }
                }
            }
        } else if (shape === "triangle") {
            const center = (cols - 1) / 2;
            const maxHalf = (cols - 1) / 2;
            for (let r = 0; r < rows; r++) {
                const frac = r / Math.max(1, rows - 1);
                const halfW = Math.max(1.0, frac * maxHalf);
                for (let c = 0; c < cols; c++) {
                    if (Math.abs(c - center) <= halfW + 0.01) {
                        mask[r][c] = 1;
                        playableTotal++;
                    }
                }
            }
        } else {
            for (let r = 0; r < rows; r++) {
                mask[r].fill(1);
            }
            playableTotal = rows * cols;
        }

        const grid = Array.from({ length: rows }, (_, r) => {
            const row = new Int8Array(cols);
            for (let c = 0; c < cols; c++) row[c] = mask[r][c] === 1 ? 0 : -1;
            return row;
        });

        // Compute 4 symmetric spawns
        const snapPlayable = (tr, tc, used) => {
            let best = [0, 0];
            let bestDist = Infinity;
            for (let r = 0; r < rows; r++) {
                for (let c = 0; c < cols; c++) {
                    if (mask[r][c] !== 1 || used.has(`${r},${c}`)) continue;
                    const dist = (r - tr) ** 2 + (c - tc) ** 2;
                    if (dist < bestDist) {
                        bestDist = dist;
                        best = [r, c];
                    }
                }
            }
            return best;
        };

        let spawns = [];
        if (shape === "circle") {
            const cr = (rows - 1) / 2;
            const cc = (cols - 1) / 2;
            const rx = Math.max(1, (rows - 1) / 2) * 0.72;
            const ry = Math.max(1, (cols - 1) / 2) * 0.72;
            const used = new Set();
            for (const ang of [-3 * Math.PI / 4, Math.PI / 4, -Math.PI / 4, 3 * Math.PI / 4]) {
                const pt = snapPlayable(cr + rx * Math.sin(ang), cc + ry * Math.cos(ang), used);
                used.add(`${pt[0]},${pt[1]}`);
                spawns.push(pt);
            }
        } else if (shape === "triangle") {
            const center = (cols - 1) / 2;
            const used = new Set();
            for (const [tr, tc] of [[1, center], [rows - 1, cols - 1], [rows - 1, 0], [rows - 1, center]]) {
                const pt = snapPlayable(tr, tc, used);
                used.add(`${pt[0]},${pt[1]}`);
                spawns.push(pt);
            }
        } else {
            spawns = [[0, 0], [rows - 1, cols - 1], [0, cols - 1], [rows - 1, 0]];
        }

        const protectedSet = new Set();
        for (const [sr, sc] of spawns) {
            for (let dr = -2; dr <= 2; dr++) {
                for (let dc = -2; dc <= 2; dc++) {
                    const nr = sr + dr;
                    const nc = sc + dc;
                    if (nr >= 0 && nr < rows && nc >= 0 && nc < cols) {
                        protectedSet.add(`${nr},${nc}`);
                    }
                }
            }
        }

        let wallCount = 0;
        if (wd > 0) {
            const targetWalls = Math.floor(playableTotal * wd);
            const pairs = [];
            const seen = new Set();
            for (let r = 0; r < rows; r++) {
                for (let c = 0; c < cols; c++) {
                    if (mask[r][c] !== 1 || protectedSet.has(`${r},${c}`)) continue;
                    const mr = shape === "triangle" ? r : rows - 1 - r;
                    const mc = cols - 1 - c;
                    const k1 = `${r},${c}`;
                    const k2 = `${mr},${mc}`;
                    const canMirror = mask[mr][mc] === 1 && !protectedSet.has(k2);
                    const pairKey = canMirror ? (k1 <= k2 ? `${k1}|${k2}` : `${k2}|${k1}`) : `${k1}|${k1}`;
                    if (!seen.has(pairKey)) {
                        seen.add(pairKey);
                        pairs.push(canMirror ? [[r, c], [mr, mc]] : [[r, c], [r, c]]);
                    }
                }
            }
            const rng = mulberry32(seed || 2026);
            for (let i = pairs.length - 1; i > 0; i--) {
                const j = Math.floor(rng() * (i + 1));
                const tmp = pairs[i];
                pairs[i] = pairs[j];
                pairs[j] = tmp;
            }
            for (const [p1, p2] of pairs) {
                if (wallCount >= targetWalls) break;
                grid[p1[0]][p1[1]] = -1;
                wallCount++;
                if ((p1[0] !== p2[0] || p1[1] !== p2[1]) && wallCount < targetWalls) {
                    grid[p2[0]][p2[1]] = -1;
                    wallCount++;
                }
            }
        }

        return {
            grid_shape: shape,
            shape_label: SHAPE_LABELS[shape] || shape,
            rows,
            cols,
            wall_density: wd,
            grid,
            shape_mask: mask,
            spawns,
            playable_cells: playableTotal - wallCount,
            wall_count: wallCount,
        };
    }

    function drawStaticPreview(canvasEl, preview, maxPx) {
        if (!canvasEl || !preview) return;
        const ctx = canvasEl.getContext("2d", { alpha: false });
        const rows = preview.rows;
        const cols = preview.cols;
        const cell = Math.max(4, Math.floor(maxPx / Math.max(rows, cols)));
        if (canvasEl.width !== cols * cell) canvasEl.width = cols * cell;
        if (canvasEl.height !== rows * cell) canvasEl.height = rows * cell;

        const light = isLightTheme();
        ctx.fillStyle = light ? "#dbe4f0" : "#020617";
        ctx.fillRect(0, 0, canvasEl.width, canvasEl.height);

        const grid = preview.grid;
        const mask = preview.shape_mask;
        const inner = Math.max(1, cell - 2);
        const wallFill = light ? "#475569" : "#64748b";
        const neutralFill = light ? "#f8fafc" : "#1e293b";
        for (let r = 0; r < rows; r++) {
            const y = r * cell + 1;
            for (let c = 0; c < cols; c++) {
                if (mask && mask[r][c] !== 1) continue;
                ctx.fillStyle = grid[r][c] === -1 ? wallFill : neutralFill;
                ctx.fillRect(c * cell + 1, y, inner, inner);
            }
        }

        (preview.spawns || []).forEach((sp, idx) => {
            const [sr, sc] = sp;
            const cx = sc * cell + cell / 2;
            const cy = sr * cell + cell / 2;
            ctx.beginPath();
            ctx.arc(cx, cy, Math.max(2.5, cell * 0.34), 0, Math.PI * 2);
            ctx.fillStyle = PLAYER_COLORS[idx % PLAYER_COLORS.length];
            ctx.fill();
            ctx.lineWidth = 1.5;
            ctx.strokeStyle = "#ffffff";
            ctx.stroke();
        });
    }

    function schedulePracticePreview() {
        if (state.pracPreviewRaf) cancelAnimationFrame(state.pracPreviewRaf);
        state.pracPreviewRaf = requestAnimationFrame(() => {
            state.pracPreviewRaf = null;
            if (!$("pracShape") || !$("pracShape").value) return;
            stopPlayback();
            state.currentReplay = null;
            setPlaybackEnabled(false);
            const maxGrid = (state.bootstrap && state.bootstrap.limits && state.bootstrap.limits.max_grid) || 30;
            const preview = computeClientGridPreview(
                Number($("pracRows").value || 20),
                Number($("pracCols").value || 20),
                $("pracShape").value,
                Number($("pracWalls").value || 0) / 100.0,
                2026,
                maxGrid
            );
            drawStaticPreview($("arenaCanvas"), preview, 560);
            $("replayTitle").textContent = `Aperçu · ${preview.shape_label} ${preview.rows}×${preview.cols}`;
            $("replayMeta").textContent = `${preview.playable_cells} cases jouables · ${preview.wall_count} murs (${Math.round(preview.wall_density * 100)}%)`;
            $("turnNow").textContent = "0";
            $("turnMax").textContent = "0";
            $("turnSlider").value = "0";
            $("liveScores").innerHTML = `<p class="muted small">Aperçu instantané : 4 départs affichés en couleur. Cliquez sur <strong>Lancer le Match</strong>.</p>`;
        });
    }

    function scheduleAdminPreview() {
        if (!$("admPreviewCanvas") || !$("admShape") || !$("admShape").value) return;
        if (state.admPreviewRaf) cancelAnimationFrame(state.admPreviewRaf);
        state.admPreviewRaf = requestAnimationFrame(() => {
            state.admPreviewRaf = null;
            const preview = computeClientGridPreview(
                Number($("admRows").value || 20),
                Number($("admCols").value || 20),
                $("admShape").value,
                Number($("admWalls").value || 0) / 100.0,
                2026,
                40
            );
            drawStaticPreview($("admPreviewCanvas"), preview, 210);
            $("admPreviewMeta").textContent = `${preview.shape_label} ${preview.rows}×${preview.cols} · ${preview.playable_cells} cases · ${preview.wall_count} murs (${Math.round(preview.wall_density * 100)}%)`;
        });
    }

    // ── Bot Studio ───────────────────────────────────────────────────────────

    function renderMyBots() {
        const list = $("myBotsList");
        const bots = (state.bootstrap && state.bootstrap.my_bots) || [];
        $("myBotCount").textContent = String(bots.length);
        $("btnCreateBot").disabled = bots.length >= state.bootstrap.limits.max_bots_per_student;

        if (!bots.length) {
            list.innerHTML = `<p class="muted small">Aucun bot enregistré. Écrivez votre code et cliquez sur <strong>Sauvegarder</strong> ou <strong>+ Nouveau</strong>.</p>`;
            state.selectedBotId = null;
            renderSelectedBot();
            renderQualificationBox();
            return;
        }
        if (!bots.some((b) => b.id === state.selectedBotId)) {
            state.selectedBotId = bots[0].id;
        }

        list.innerHTML = bots.map((b) => `
            <div class="bot-slot-item ${b.id === state.selectedBotId ? "selected" : ""}" data-bot-id="${b.id}">
                <div>
                    <strong>${escapeHtml(b.name)}</strong>
                    <div class="bot-badges">
                        ${b.is_official ? `<span class="badge-tag badge-official">★ Officiel</span>` : ""}
                        ${b.compiled_ok ? `<span class="badge-tag badge-ok">Compilé</span>` : `<span class="badge-tag badge-err">Erreur</span>`}
                        ${b.is_qualified ? `<span class="badge-tag badge-ok">Qualifié ✓</span>` : ""}
                    </div>
                </div>
                <i class="fas fa-chevron-right muted"></i>
            </div>
        `).join("");

        list.querySelectorAll(".bot-slot-item").forEach((el) => {
            el.addEventListener("click", () => {
                state.selectedBotId = Number(el.dataset.botId);
                renderMyBots();
            });
        });
        renderSelectedBot();
        renderQualificationBox();
    }

    function renderSelectedBot() {
        const bots = (state.bootstrap && state.bootstrap.my_bots) || [];
        const bot = bots.find((b) => b.id === state.selectedBotId);
        const studioBadge = $("studioQualBadge");
        const btnOff = $("btnSetOfficial");
        const btnDel = $("btnDeleteBot");
        const btnTest = $("btnTestInArena");

        if (!bot) {
            if (!$("botNameInput").value) $("botNameInput").value = "Mon Premier Bot";
            if (state.editor && !state.editor.getValue().trim()) {
                state.editor.setValue(state.bootstrap.starter_template || "");
            }
            studioBadge.className = "qual-status-banner";
            studioBadge.textContent = "Sauvegardez votre bot puis passez la qualification dans l'onglet Entraînement.";
            btnOff.disabled = true;
            btnDel.disabled = true;
            btnTest.disabled = true;
            return;
        }

        $("botNameInput").value = bot.name;
        $("botNoteInput").value = bot.strategy_note || "";
        if (state.editor && state.editor.getValue() !== (bot.source_code || "")) {
            state.editor.setValue(bot.source_code || "");
        }

        btnOff.disabled = Boolean(bot.is_official || bot.locked_in_tournament);
        btnDel.disabled = Boolean(bot.locked_in_tournament);
        btnTest.disabled = !bot.compiled_ok;

        if (bot.compiled_ok) {
            setCompileStatus("ok", `<i class="fas fa-check-circle"></i> Compilation réussie (0 erreur).`);
        } else {
            const errs = (bot.compile_errors || []).map((e) => `L${e.line || "?"}: ${escapeHtml(e.message)}`).join("<br>");
            setCompileStatus("err", errs || "Erreurs de compilation.");
        }

        if (bot.is_qualified) {
            studioBadge.className = "qual-status-banner passed";
            studioBadge.innerHTML = `<i class="fas fa-check-circle"></i> <strong>Qualifié</strong> pour les tournois officiels !`;
        } else if (bot.qualification_stale) {
            studioBadge.className = "qual-status-banner failed";
            studioBadge.innerHTML = `<i class="fas fa-exclamation-triangle"></i> Modifié depuis la qualification — re-qualifiez dans Entraînement.`;
        } else {
            studioBadge.className = "qual-status-banner";
            studioBadge.textContent = "Non qualifié — passez la qualification (5 matchs) dans l'onglet Entraînement.";
        }
    }

    function renderQualificationBox() {
        const sel = $("qualBotSelect");
        const banner = $("qualStatusBanner");
        const btn = $("btnRunQualify");
        if (!sel || !state.bootstrap) return;

        const bots = state.bootstrap.my_bots || [];
        const prev = Number(sel.value || 0);
        if (!bots.length) {
            sel.innerHTML = `<option value="">— Créez un bot dans Mon Atelier —</option>`;
            banner.className = "qual-status-banner";
            banner.textContent = "Créez et sauvegardez d'abord un bot dans Mon Atelier.";
            btn.disabled = true;
            return;
        }

        sel.innerHTML = bots.map((b) =>
            `<option value="${b.id}">${escapeHtml(b.name)}${b.is_official ? " ★" : ""}${b.is_qualified ? " ✓" : ""}</option>`
        ).join("");
        const official = bots.find((b) => b.is_official) || bots[0];
        if (prev && bots.some((b) => b.id === prev)) sel.value = String(prev);
        else sel.value = String(official.id);

        const updateBanner = () => {
            const chosen = bots.find((b) => b.id === Number(sel.value));
            if (!chosen) {
                btn.disabled = true;
                return;
            }
            btn.disabled = !chosen.compiled_ok;
            if (!chosen.compiled_ok) {
                banner.className = "qual-status-banner failed";
                banner.textContent = "Ce bot contient des erreurs de compilation.";
            } else if (chosen.is_qualified) {
                banner.className = "qual-status-banner passed";
                banner.innerHTML = `<i class="fas fa-check-circle"></i> <strong>${escapeHtml(chosen.name)}</strong> est qualifié !`;
            } else if (chosen.qualification_stale) {
                banner.className = "qual-status-banner failed";
                banner.innerHTML = `<i class="fas fa-exclamation-triangle"></i> Code modifié — re-qualification requise.`;
            } else {
                banner.className = "qual-status-banner";
                banner.textContent = "Prêt pour la qualification (5 matchs contre 3 bots basiques aléatoires).";
            }
        };
        sel.onchange = updateBanner;
        updateBanner();
    }

    function upsertLocalBot(updatedBot) {
        if (!state.bootstrap || !updatedBot) return;
        const list = state.bootstrap.my_bots || [];
        const idx = list.findIndex((b) => b.id === updatedBot.id);
        if (idx >= 0) list[idx] = updatedBot;
        else list.push(updatedBot);
        if (updatedBot.is_official) {
            list.forEach((b) => { if (b.id !== updatedBot.id) b.is_official = false; });
        }
        renderMyBots();
        renderPracticeControls();
    }

    async function saveCurrentBot(silent = false) {
        if (!state.bootstrap) return null;
        const name = ($("botNameInput").value || "").trim() || "Mon Premier Bot";
        const strategy_note = ($("botNoteInput").value || "").trim();
        const source_code = state.editor ? state.editor.getValue() : "";

        if (!state.selectedBotId) {
            const res = await apiFetch("/arena/api/bots", {
                method: "POST",
                body: JSON.stringify({ name, strategy_note, source_code }),
            });
            state.selectedBotId = res.bot.id;
            upsertLocalBot(res.bot);
            if (!silent) {
                swalThemed({ icon: "success", title: "Bot créé et sauvegardé", timer: 1000, showConfirmButton: false });
            }
            return res.bot;
        }

        const res = await apiFetch(`/arena/api/bots/${state.selectedBotId}`, {
            method: "PUT",
            body: JSON.stringify({ name, strategy_note, source_code }),
        });
        upsertLocalBot(res.bot);
        if (!silent) {
            swalThemed({ icon: "success", title: "Bot sauvegardé", timer: 900, showConfirmButton: false });
        }
        return res.bot;
    }

    // ── Practice Controls & Dynamic Shape/Size/Walls Sync ────────────────────

    function wireDynamicGridControls(shapeId, rowsId, colsId, wallsId, onChangeCb) {
        const shapeEl = $(shapeId);
        const rowsEl = $(rowsId);
        const colsEl = $(colsId);
        const wallsEl = $(wallsId);
        if (!shapeEl || !rowsEl || !colsEl || !wallsEl) return;

        const syncAndPreview = () => {
            if (shapeEl.value === "square") {
                colsEl.value = rowsEl.value;
                colsEl.disabled = true;
            } else {
                colsEl.disabled = false;
            }
            onChangeCb();
        };

        shapeEl.onchange = syncAndPreview;
        rowsEl.oninput = syncAndPreview;
        colsEl.oninput = syncAndPreview;
        wallsEl.oninput = syncAndPreview;

        if (shapeEl.value === "square") {
            colsEl.value = rowsEl.value;
            colsEl.disabled = true;
        } else {
            colsEl.disabled = false;
        }
    }

    function renderPracticeControls() {
        const b = state.bootstrap;
        const shapeSel = $("pracShape");
        const prevShape = shapeSel.value;
        shapeSel.innerHTML = b.shapes.map((s) => `<option value="${s.id}">${escapeHtml(s.label)}</option>`).join("");
        if (prevShape && b.shapes.some((s) => s.id === prevShape)) shapeSel.value = prevShape;

        $("pracRows").max = b.limits.max_grid;
        $("pracCols").max = b.limits.max_grid;
        $("pracTurns").max = b.limits.max_turns;
        wireDynamicGridControls("pracShape", "pracRows", "pracCols", "pracWalls", schedulePracticePreview);

        const myCompiled = (b.my_bots || []).filter((x) => x.compiled_ok);
        const basicBots = (b.ai_roster && b.ai_roster.basic) || [];
        const classmates = b.classmate_bots || [];
        const adminExtras = b.viewer.is_admin
            ? [].concat(b.ai_roster.medium || [], b.ai_roster.hard || [], b.ai_roster.super_hard || [])
            : [];

        const optionsHtml = [
            `<option value="">— Aucun —</option>`,
            myCompiled.length ? `<optgroup label="Mes Bots">${myCompiled.map((x) => `<option value="${x.id}">${escapeHtml(x.name)}</option>`).join("")}</optgroup>` : "",
            `<optgroup label="Heuristiques Basiques">${basicBots.map((x) => `<option value="${x.id}">${escapeHtml(x.name)}</option>`).join("")}</optgroup>`,
            classmates.length ? `<optgroup label="Camarades (Bots Officiels)">${classmates.map((x) => `<option value="${x.id}">${escapeHtml(x.owner_name)} · ${escapeHtml(x.name)}</option>`).join("")}</optgroup>` : "",
            adminExtras.length ? `<optgroup label="IA Avancées (Admin)">${adminExtras.map((x) => `<option value="${x.id}">[${x.difficulty_tier}] ${escapeHtml(x.name)}</option>`).join("")}</optgroup>` : "",
        ].join("");

        const container = $("practiceSlots");
        const prevVals = Array.from(container.querySelectorAll(".prac-slot")).map((s) => s.value);
        container.innerHTML = [1, 2, 3, 4].map((slot) => `
            <label>Joueur ${slot}
                <select class="arena-input prac-slot" data-slot="${slot}">${optionsHtml}</select>
            </label>
        `).join("");

        const selects = container.querySelectorAll(".prac-slot");
        if (prevVals.some((v) => v)) {
            selects.forEach((s, i) => { if (prevVals[i]) s.value = prevVals[i]; });
        } else {
            if (myCompiled[0]) selects[0].value = String(myCompiled[0].id);
            else if (basicBots[0]) selects[0].value = String(basicBots[0].id);
            if (basicBots[0]) selects[1].value = String(basicBots[0].id);
            if (basicBots[1]) selects[2].value = String(basicBots[1].id);
            if (basicBots[2]) selects[3].value = String(basicBots[2].id);
        }
    }

    // ── Student Match History Table ──────────────────────────────────────────

    async function loadMyMatches() {
        const body = $("myMatchesTableBody");
        if (!body) return;
        const data = await apiFetch(`/arena/api/my-matches?match_type=${encodeURIComponent(state.historyFilter)}`);
        const rows = data.matches || [];
        if (!rows.length) {
            body.innerHTML = `<tr><td colspan="9" class="muted">Aucun match enregistré pour ce filtre. Lancez un entraînement ou une qualification !</td></tr>`;
            return;
        }

        const typeLabel = {
            practice: `<span class="badge-tag badge-tier">Entraînement</span>`,
            qualification: `<span class="badge-tag badge-official">Qualification</span>`,
            tournament: `<span class="badge-tag badge-ok">Tournoi</span>`,
        };

        body.innerHTML = rows.map((m) => {
            const dt = m.created_at ? new Date(m.created_at + (m.created_at.endsWith("Z") ? "" : "Z")).toLocaleString("fr-FR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) : "—";
            const rankBadge = m.rank === 1 ? `<span class="badge-tag badge-ok">#1 🏆</span>` : `<strong>#${m.rank}</strong>`;
            const errBadge = (m.errors > 0 || m.timeouts > 0)
                ? `<span class="badge-tag badge-err">${m.errors} err / ${m.timeouts} to</span>`
                : `<span class="muted">0</span>`;
            const replayBtn = m.has_replay
                ? `<button type="button" class="btn secondary small hist-replay-btn" data-uid="${escapeHtml(m.match_uid)}"><i class="fas fa-play"></i> Revoir</button>`
                : `<span class="muted small">—</span>`;
            return `
                <tr>
                    <td>${typeLabel[m.match_type] || escapeHtml(m.match_type)}</td>
                    <td class="small muted">${escapeHtml(dt)}</td>
                    <td><strong>${escapeHtml(m.bot_name)}</strong></td>
                    <td class="small">${escapeHtml(m.shape_label)} ${m.rows}×${m.cols} (${Math.round((m.wall_density || 0) * 100)}%)</td>
                    <td class="small">${escapeHtml((m.opponents || []).join(", "))}</td>
                    <td>${rankBadge}</td>
                    <td><strong>${m.cells}</strong> (${m.pct}%)</td>
                    <td>${errBadge}</td>
                    <td>${replayBtn}</td>
                </tr>
            `;
        }).join("");

        body.querySelectorAll(".hist-replay-btn").forEach((btn) => {
            btn.addEventListener("click", async () => {
                try {
                    const rep = await apiFetch(`/arena/api/replays/${btn.dataset.uid}`);
                    loadReplay(rep.replay, false, true);
                    $("arenaCanvas").scrollIntoView({ behavior: "smooth", block: "center" });
                } catch (err) {
                    swalThemed({ icon: "error", title: "Erreur", text: err.message });
                }
            });
        });
    }

    // ── 60 FPS Incremental Canvas Replay Renderer (Offscreen Base + RAF) ─────

    function buildOffscreenBaseCanvas(replay) {
        const rows = replay.rows;
        const cols = replay.cols;
        const cell = Math.max(8, Math.floor(560 / Math.max(rows, cols)));
        const off = document.createElement("canvas");
        off.width = cols * cell;
        off.height = rows * cell;
        const octx = off.getContext("2d", { alpha: false });
        const light = isLightTheme();
        octx.fillStyle = light ? "#dbe4f0" : "#020617";
        octx.fillRect(0, 0, off.width, off.height);

        const initGrid = replay.initial_grid;
        const mask = replay.shape_mask;
        const inner = Math.max(1, cell - 2);
        const wallFill = light ? "#475569" : "#64748b";
        const neutralFill = light ? "#f8fafc" : "#1e293b";
        for (let r = 0; r < rows; r++) {
            const y = r * cell + 1;
            for (let c = 0; c < cols; c++) {
                if (mask && mask[r][c] !== 1) continue;
                octx.fillStyle = initGrid[r][c] === -1 ? wallFill : neutralFill;
                octx.fillRect(c * cell + 1, y, inner, inner);
            }
        }
        state.baseCanvas = off;
        state.baseCellSize = cell;
    }

    function initScoreboardDom(replay) {
        const scoresDiv = $("liveScores");
        state.scoreRefs = {};
        scoresDiv.innerHTML = replay.players.map((p, idx) => `
            <div id="scoreRow_${p.id}" class="score-row" style="order:${idx}">
                <div class="score-row-top">
                    <span><span id="scoreRank_${p.id}" class="score-rank">#${idx + 1}</span><span style="color:${p.color}">● ${escapeHtml(p.name)}</span></span>
                    <span id="scoreVal_${p.id}">0 (0.0%)</span>
                </div>
                <div class="score-bar-track">
                    <div id="scoreBar_${p.id}" class="score-bar-fill" style="width:0%; background:${p.color}"></div>
                </div>
            </div>
        `).join("");
        replay.players.forEach((p) => {
            state.scoreRefs[p.id] = {
                rowEl: $(`scoreRow_${p.id}`),
                rankEl: $(`scoreRank_${p.id}`),
                valEl: $(`scoreVal_${p.id}`),
                barEl: $(`scoreBar_${p.id}`),
            };
        });
    }

    function loadReplay(replay, switchToPracticeTab = false, autoPlay = false) {
        stopPlayback();
        state.currentReplay = replay;
        state.frameIdx = 0;
        state.liveGrid = null;
        state.liveGridTurn = -1;
        setPlaybackEnabled(true);
        if (switchToPracticeTab) switchTab("practice");

        buildOffscreenBaseCanvas(replay);
        initScoreboardDom(replay);

        const canvas = $("arenaCanvas");
        canvas.width = state.baseCanvas.width;
        canvas.height = state.baseCanvas.height;

        $("replayTitle").textContent = replay.title || "Match d'Arène";
        $("replayMeta").textContent = `Forme: ${SHAPE_LABELS[replay.grid_shape] || replay.grid_shape || "Carré"} · ${replay.rows}×${replay.cols} · ${replay.turns_played} tours`;
        $("turnMax").textContent = String(replay.frames.length - 1);
        $("turnSlider").max = String(replay.frames.length - 1);
        $("turnSlider").value = "0";
        renderFrame(0);
        if (autoPlay) togglePlayback();
    }

    function advanceGridToFrame(replay, targetIdx) {
        if (!state.liveGrid || targetIdx < state.liveGridTurn) {
            state.liveGrid = replay.initial_grid.map((row) => Int8Array.from(row));
            state.liveGridTurn = -1;
        }
        for (let i = state.liveGridTurn + 1; i <= targetIdx; i++) {
            const changes = replay.frames[i].changes;
            if (!changes) continue;
            for (let k = 0; k < changes.length; k++) {
                const ch = changes[k];
                state.liveGrid[ch[0]][ch[1]] = ch[2];
            }
        }
        state.liveGridTurn = targetIdx;
        return state.liveGrid;
    }

    function renderFrame(idx) {
        const replay = state.currentReplay;
        if (!replay) return;
        idx = Math.max(0, Math.min(replay.frames.length - 1, idx));
        state.frameIdx = idx;
        $("turnNow").textContent = String(idx);
        $("turnSlider").value = String(idx);

        const canvas = $("arenaCanvas");
        const ctx = canvas.getContext("2d", { alpha: false });
        const cell = state.baseCellSize;
        const inner = Math.max(1, cell - 2);
        const rows = replay.rows;
        const cols = replay.cols;

        // Blit cached static board background in one GPU call
        ctx.drawImage(state.baseCanvas, 0, 0);

        const grid = advanceGridToFrame(replay, idx);
        const colorById = {};
        replay.players.forEach((p) => { colorById[p.id] = p.color; });

        for (let r = 0; r < rows; r++) {
            const row = grid[r];
            const y = r * cell + 1;
            for (let c = 0; c < cols; c++) {
                const v = row[c];
                if (v > 0) {
                    ctx.fillStyle = colorById[v] || "#38bdf8";
                    ctx.fillRect(c * cell + 1, y, inner, inner);
                }
            }
        }

        const frame = replay.frames[idx];
        const radius = Math.max(3, cell * 0.34);
        ctx.fillStyle = "#ffffff";
        ctx.strokeStyle = "#020617";
        ctx.lineWidth = 2;
        for (let i = 0; i < replay.players.length; i++) {
            const p = replay.players[i];
            const pos = frame.positions[String(p.id)];
            if (!pos) continue;
            ctx.beginPath();
            ctx.arc(pos[1] * cell + cell / 2, pos[0] * cell + cell / 2, radius, 0, Math.PI * 2);
            ctx.fill();
            ctx.stroke();
        }

        // Update scoreboard text, bars, rank & order in-place (ZERO innerHTML thrashing)
        const total = Math.max(1, replay.paintable_cells || rows * cols);
        const ranked = replay.players
            .map((p) => ({ p, sc: frame.scores[String(p.id)] || 0 }))
            .sort((a, b) => (b.sc - a.sc) || (a.p.id - b.p.id));
        let prevRank = 1;
        for (let i = 0; i < ranked.length; i++) {
            const { p, sc } = ranked[i];
            const ref = state.scoreRefs[p.id];
            if (!ref) continue;
            const displayRank = (i > 0 && sc === ranked[i - 1].sc) ? prevRank : (i + 1);
            prevRank = displayRank;
            const pct = ((sc / total) * 100).toFixed(1);
            ref.valEl.textContent = `${sc} (${pct}%)`;
            ref.barEl.style.width = `${pct}%`;
            if (ref.rankEl) ref.rankEl.textContent = `#${displayRank}`;
            if (ref.rowEl) {
                ref.rowEl.style.order = String(i);
                ref.rowEl.classList.toggle("is-leader", displayRank === 1 && sc > 0);
            }
        }
    }

    function stopPlayback() {
        state.playing = false;
        if (state.rafId) {
            cancelAnimationFrame(state.rafId);
            state.rafId = null;
        }
        const btn = $("btnPlayPause");
        if (btn) btn.innerHTML = `<i class="fas fa-play"></i> Lecture`;
    }

    function togglePlayback() {
        if (!state.currentReplay) return;
        if (state.playing) {
            stopPlayback();
            return;
        }
        if (state.frameIdx >= state.currentReplay.frames.length - 1) {
            renderFrame(0);
        }
        state.playing = true;
        state.lastFrameTs = performance.now();
        $("btnPlayPause").innerHTML = `<i class="fas fa-pause"></i> Pause`;

        const tick = (now) => {
            if (!state.playing || !state.currentReplay) return;
            const stepMs = Number($("speedSelect").value || 100);
            if (now - state.lastFrameTs >= stepMs) {
                state.lastFrameTs = now;
                if (state.frameIdx >= state.currentReplay.frames.length - 1) {
                    stopPlayback();
                    return;
                }
                renderFrame(state.frameIdx + 1);
            }
            state.rafId = requestAnimationFrame(tick);
        };
        state.rafId = requestAnimationFrame(tick);
    }

    // ── Tournaments & Leaderboard ────────────────────────────────────────────

    function renderTournamentList() {
        const list = $("tournamentList");
        const items = (state.bootstrap && state.bootstrap.tournaments) || [];
        if (!items.length) {
            list.innerHTML = `<p class="muted small">Aucun tournoi officiel pour le moment.</p>`;
            return;
        }
        list.innerHTML = items.map((t) => `
            <div class="bot-slot-item" data-tid="${t.id}">
                <div>
                    <strong>${escapeHtml(t.title)}</strong>
                    <div class="bot-badges">
                        <span class="badge-tag badge-tier">${escapeHtml(t.difficulty_label)}</span>
                        <span class="badge-tag badge-ok">${escapeHtml(t.shape_label)} ${t.rows}×${t.cols}</span>
                        <span class="badge-tag badge-official">${escapeHtml(t.status)}</span>
                    </div>
                </div>
                <i class="fas fa-eye muted"></i>
            </div>
        `).join("");

        list.querySelectorAll(".bot-slot-item").forEach((el) => {
            el.addEventListener("click", () => openTournamentDetail(Number(el.dataset.tid)));
        });
    }

    async function openTournamentDetail(tid) {
        try {
            const data = await apiFetch(`/arena/api/tournaments/${tid}`);
            const t = data.tournament;
            const detail = $("tournamentDetail");
            const standingsHtml = (t.standings || []).length
                ? `<table class="arena-table"><thead><tr><th>#</th><th>Bot</th><th>Ph.1 %</th><th>Ph.2 %</th><th>Pts</th></tr></thead><tbody>` +
                  t.standings.map((r) => `<tr><td>${r.final_rank}</td><td>${escapeHtml(r.name)}</td><td>${r.stage1_pct}%</td><td>${r.stage2_pct}%</td><td><strong>${r.points}</strong></td></tr>`).join("") +
                  `</tbody></table>`
                : `<p class="muted small">Classement disponible à la fin du tournoi.</p>`;

            const battles = [].concat(t.stage1_battles || [], t.stage2_battles || []);
            const battlesHtml = battles.map((b) => `
                <div class="battle-card">
                    <strong>${escapeHtml(b.title)}</strong>
                    <div class="chip-list">
                        ${(b.iterations || []).map((it) => `
                            <button type="button" class="btn secondary small replay-open-btn" data-mid="${it.match_id}">
                                <i class="fas fa-play"></i> Itér. ${it.iter_num}
                            </button>
                        `).join("")}
                    </div>
                </div>
            `).join("");

            detail.innerHTML = `<h3>${escapeHtml(t.title)}</h3>${standingsHtml}<div style="margin-top:10px">${battlesHtml}</div>`;
            detail.querySelectorAll(".replay-open-btn").forEach((btn) => {
                btn.addEventListener("click", async () => {
                    try {
                        const rep = await apiFetch(`/arena/api/replays/${btn.dataset.mid}`);
                        loadReplay(rep.replay, true, true);
                    } catch (err) {
                        swalThemed({ icon: "error", title: "Erreur", text: err.message });
                    }
                });
            });
        } catch (err) {
            swalThemed({ icon: "error", title: "Erreur", text: err.message });
        }
    }

    async function loadLeaderboard() {
        const year = $("leaderboardYearFilter").value || "";
        const qs = year ? `?study_year=${encodeURIComponent(year)}` : "";
        const data = await apiFetch(`/arena/api/leaderboard${qs}`);
        const body = $("arenaLeaderboardBody");
        const rows = data.leaderboard || [];
        if (!rows.length) {
            body.innerHTML = `<tr><td colspan="8" class="muted">Aucun participant classé pour le moment.</td></tr>`;
            return;
        }
        body.innerHTML = rows.map((r) => `
            <tr>
                <td><strong>${r.rank}</strong></td>
                <td>${escapeHtml(r.name)}</td>
                <td>${escapeHtml(r.bot_name || "—")}</td>
                <td>${r.is_qualified ? `<span class="badge-tag badge-ok">✓</span>` : `<span class="muted">—</span>`}</td>
                <td>${r.championships}</td>
                <td>${r.podiums}</td>
                <td><strong>${r.total_points}</strong></td>
                <td>${r.avg_pct}%</td>
            </tr>
        `).join("");
    }

    // ── Admin Panel ──────────────────────────────────────────────────────────

    function syncAdminTourButtons() {
        if (!$("btnAdmLockTour")) return;
        const tours = (state.bootstrap && state.bootstrap.tournaments) || [];
        const current = tours.find((t) => t.id === state.activeAdminTourId);
        if (!current) {
            $("btnAdmLockTour").disabled = true;
            $("btnAdmStartTour").disabled = true;
            return;
        }
        $("btnAdmLockTour").disabled = !["draft", "locked"].includes(current.status);
        $("btnAdmStartTour").disabled = current.status === "running";
        $("admTourStatus").textContent = `Tournoi #${current.id} (${current.title}) — Statut: ${current.status} · ${current.selected_student_bot_ids.length} étudiants.`;
        if (current.status === "running" && !state.adminPollTimer) {
            pollAdminTournament(current.id);
        }
    }

    function renderAdminPanel() {
        if (!state.bootstrap || !state.bootstrap.viewer.is_admin || !$("admDifficulty")) return;
        const b = state.bootstrap;

        const exSel = $("admExistingTour");
        exSel.innerHTML = `<option value="">— Nouveau tournoi —</option>` +
            (b.tournaments || []).map((t) =>
                `<option value="${t.id}">#${t.id} · ${escapeHtml(t.title)} [${escapeHtml(t.status)}]</option>`
            ).join("");
        if (state.activeAdminTourId) {
            exSel.value = String(state.activeAdminTourId);
        }
        syncAdminTourButtons();

        const prevDiff = $("admDifficulty").value || "medium";
        $("admDifficulty").innerHTML = b.difficulty_tiers.map((d) => `<option value="${d.id}">${escapeHtml(d.label)}</option>`).join("");
        $("admDifficulty").value = prevDiff;

        const prevShape = $("admShape").value || "square";
        $("admShape").innerHTML = b.shapes.map((s) => `<option value="${s.id}">${escapeHtml(s.label)}</option>`).join("");
        $("admShape").value = prevShape;
        wireDynamicGridControls("admShape", "admRows", "admCols", "admWalls", scheduleAdminPreview);

        $("admAiTier").innerHTML = b.difficulty_tiers.map((d) => `<option value="${d.id}">${escapeHtml(d.label)}</option>`).join("");

        const yearOpts = `<option value="">Toutes les promos</option>` + (b.study_years || []).map((y) => `<option value="${escapeHtml(y)}">${escapeHtml(y)}</option>`).join("");
        $("admYearFilter").innerHTML = yearOpts;

        const updateAiPreview = () => {
            const tier = $("admDifficulty").value;
            const list = (b.ai_roster && b.ai_roster[tier]) || [];
            $("admDifficultyAiPreview").innerHTML = list.length
                ? list.map((ai) => `<span class="badge-tag badge-tier">${escapeHtml(ai.name)}</span>`).join("")
                : `<span class="muted small">Aucune IA dans ce niveau.</span>`;
        };
        $("admDifficulty").onchange = updateAiPreview;
        updateAiPreview();

        const updateStudentChecklist = () => {
            const yf = $("admYearFilter").value;
            const officials = (b.all_official_bots || []).filter((x) => !yf || x.owner_study_year === yf);
            const box = $("admStudentChecklist");
            if (!officials.length) {
                box.innerHTML = `<span class="muted small">Aucun bot officiel étudiant trouvé.</span>`;
                return;
            }
            box.innerHTML = officials.map((x) => `
                <label class="check-item">
                    <input type="checkbox" class="adm-st-cb" value="${x.id}" data-qualified="${x.is_qualified ? "1" : "0"}" ${x.is_qualified ? "checked" : ""} />
                    <span>${escapeHtml(x.owner_name)} · <strong>${escapeHtml(x.name)}</strong></span>
                    ${x.is_qualified ? `<span class="badge-tag badge-ok">Qualifié</span>` : `<span class="badge-tag badge-err">Non qualifié</span>`}
                </label>
            `).join("");
        };
        $("admYearFilter").onchange = updateStudentChecklist;
        updateStudentChecklist();

        const allAi = [].concat(
            b.ai_roster.basic || [],
            b.ai_roster.medium || [],
            b.ai_roster.hard || [],
            b.ai_roster.super_hard || []
        );
        $("admAiList").innerHTML = allAi.map((ai) => `
            <div class="bot-slot-item">
                <div>
                    <strong>${escapeHtml(ai.name)}</strong>
                    <div class="bot-badges">
                        <span class="badge-tag badge-tier">${escapeHtml(ai.difficulty_tier)}</span>
                        <span class="badge-tag ${ai.compiled_ok ? "badge-ok" : "badge-err"}">${ai.engine_kind === "python_builtin" ? "Heuristique" : (ai.compiled_ok ? "Compilé" : "Erreur")}</span>
                    </div>
                </div>
                <div class="studio-actions">
                    <button type="button" class="btn secondary small adm-edit-ai" data-id="${ai.id}" title="Modifier"><i class="fas fa-edit"></i></button>
                    ${ai.engine_kind !== "python_builtin" ? `<button type="button" class="btn danger small adm-del-ai" data-id="${ai.id}" title="Supprimer"><i class="fas fa-trash"></i></button>` : ""}
                </div>
            </div>
        `).join("");

        $("admAiList").querySelectorAll(".adm-edit-ai").forEach((btn) => {
            btn.addEventListener("click", () => {
                const ai = allAi.find((x) => x.id === Number(btn.dataset.id));
                if (!ai) return;
                state.editingAiBotId = ai.id;
                $("admAiFormTitle").textContent = `Modifier : ${ai.name}`;
                $("admAiName").value = ai.name;
                $("admAiTier").value = ai.difficulty_tier || "medium";
                $("admAiNote").value = ai.strategy_note || "";
                $("admAiCode").value = ai.source_code || "";
                $("admAiCode").disabled = ai.engine_kind === "python_builtin";
                $("btnAdmTestAiCompile").disabled = ai.engine_kind === "python_builtin";
                $("admAiCompileMsg").classList.add("hidden");
                $("admAiEditorBox").classList.remove("hidden");
                $("admAiEditorBox").scrollIntoView({ behavior: "smooth", block: "nearest" });
            });
        });
        $("admAiList").querySelectorAll(".adm-del-ai").forEach((btn) => {
            btn.addEventListener("click", async () => {
                const ok = await swalThemed({ title: "Supprimer cette IA ?", icon: "warning", showCancelButton: true });
                if (!ok.isConfirmed) return;
                try {
                    await apiFetch(`/arena/api/admin/ai-bots/${btn.dataset.id}`, { method: "DELETE" });
                    await loadBootstrap();
                } catch (err) {
                    swalThemed({ icon: "error", title: "Erreur", text: err.message });
                }
            });
        });
    }

    function pollAdminTournament(tid) {
        if (state.adminPollTimer) clearInterval(state.adminPollTimer);
        state.adminPollTimer = setInterval(async () => {
            try {
                const res = await apiFetch(`/arena/api/admin/tournaments/${tid}/status`);
                const live = res.live;
                if (!live) {
                    clearInterval(state.adminPollTimer);
                    state.adminPollTimer = null;
                    return;
                }
                const p = live.progress || {};
                $("admTourStatus").textContent = `${p.message || live.status} (${p.completed_iterations || 0}/${p.total_iterations || 0})`;

                if (live.current_replay && (!state.currentReplay || state.currentReplay.match_id !== live.current_replay.match_id)) {
                    loadReplay(live.current_replay, live.mode === "sequential", live.mode === "sequential");
                }

                const seqBar = $("seqClassroomBar");
                if (live.mode === "sequential" && p.waiting_for_user) {
                    seqBar.classList.remove("hidden");
                    $("seqBarMsg").textContent = p.message;
                } else {
                    seqBar.classList.add("hidden");
                }

                if (live.status !== "running") {
                    clearInterval(state.adminPollTimer);
                    state.adminPollTimer = null;
                    seqBar.classList.add("hidden");
                    await loadBootstrap();
                    openTournamentDetail(tid);
                }
            } catch (_) {
                clearInterval(state.adminPollTimer);
                state.adminPollTimer = null;
            }
        }, 900);
    }

    async function loadBootstrap() {
        const data = await apiFetch("/arena/api/bootstrap");
        state.bootstrap = data;
        const yearOpts = `<option value="">Toutes les promos</option>` + (data.study_years || []).map((y) => `<option value="${escapeHtml(y)}">${escapeHtml(y)}</option>`).join("");
        const prevLbYear = $("leaderboardYearFilter").value;
        $("leaderboardYearFilter").innerHTML = yearOpts;
        if (prevLbYear) $("leaderboardYearFilter").value = prevLbYear;

        renderMyBots();
        renderPracticeControls();
        renderTournamentList();
        renderAdminPanel();
    }

    function bindEvents() {
        document.querySelectorAll(".arena-tab").forEach((btn) => {
            btn.addEventListener("click", () => switchTab(btn.dataset.tab));
        });

        $("btnGoToQualifyTab").addEventListener("click", () => switchTab("practice"));

        $("btnCreateBot").addEventListener("click", async () => {
            if (!state.bootstrap) return;
            const { value: name } = await swalThemed({
                title: "Nouveau Bot",
                input: "text",
                inputLabel: "Nom de votre bot",
                inputPlaceholder: "Ex: Mon Premier Bot",
                showCancelButton: true,
            });
            if (!name || !name.trim()) return;
            try {
                const res = await apiFetch("/arena/api/bots", {
                    method: "POST",
                    body: JSON.stringify({ name: name.trim(), source_code: state.bootstrap.starter_template }),
                });
                state.selectedBotId = res.bot.id;
                upsertLocalBot(res.bot);
                if (state.editor) state.editor.refresh();
            } catch (err) {
                swalThemed({ icon: "error", title: "Erreur", text: err.message });
            }
        });

        $("btnResetTemplate").addEventListener("click", () => {
            if (!state.bootstrap || !state.editor) return;
            state.editor.setValue(state.bootstrap.starter_template || "");
            setCompileStatus("", "Modèle simple débutant L1 chargé. Cliquez sur Compiler ou Sauvegarder.");
        });

        $("btnCompileBot").addEventListener("click", async () => {
            const code = state.editor ? state.editor.getValue() : "";
            setCompileStatus("", `<i class="fas fa-spinner fa-spin"></i> Compilation en cours...`);
            try {
                const res = await apiFetch("/arena/api/bots/compile", {
                    method: "POST",
                    body: JSON.stringify({ name: $("botNameInput").value || "Aperçu", source_code: code }),
                });
                if (res.compiled_ok) {
                    setCompileStatus("ok", `<i class="fas fa-check-circle"></i> Compilation réussie (0 erreur).`);
                } else {
                    const html = (res.errors || []).map((e) => `L${e.line || "?"}: ${escapeHtml(e.message)}`).join("<br>");
                    setCompileStatus("err", html || "Erreur de compilation.");
                }
            } catch (err) {
                setCompileStatus("err", escapeHtml(err.message));
            }
        });

        $("btnSaveBot").addEventListener("click", async () => {
            try {
                await saveCurrentBot(false);
            } catch (err) {
                swalThemed({ icon: "error", title: "Erreur", text: err.message });
            }
        });

        $("btnTestInArena").addEventListener("click", async () => {
            try {
                const bot = await saveCurrentBot(true);
                if (!bot || !bot.compiled_ok) {
                    swalThemed({ icon: "warning", title: "Compilation requise", text: "Corrigez les erreurs de compilation avant de tester." });
                    return;
                }
                switchTab("practice");
                const firstSlot = document.querySelector(".prac-slot");
                if (firstSlot) firstSlot.value = String(bot.id);
                $("btnRunPractice").click();
            } catch (err) {
                swalThemed({ icon: "error", title: "Erreur", text: err.message });
            }
        });

        $("btnSetOfficial").addEventListener("click", async () => {
            if (!state.selectedBotId) return;
            try {
                const res = await apiFetch(`/arena/api/bots/${state.selectedBotId}/set-official`, { method: "POST" });
                upsertLocalBot(res.bot);
                swalThemed({ icon: "success", title: "Bot défini comme Officiel", timer: 900, showConfirmButton: false });
            } catch (err) {
                swalThemed({ icon: "error", title: "Erreur", text: err.message });
            }
        });

        $("btnDeleteBot").addEventListener("click", async () => {
            if (!state.selectedBotId) return;
            const ok = await swalThemed({ title: "Supprimer ce bot ?", icon: "warning", showCancelButton: true });
            if (!ok.isConfirmed) return;
            try {
                await apiFetch(`/arena/api/bots/${state.selectedBotId}`, { method: "DELETE" });
                state.selectedBotId = null;
                await loadBootstrap();
            } catch (err) {
                swalThemed({ icon: "error", title: "Erreur", text: err.message });
            }
        });

        $("btnRunQualify").addEventListener("click", async () => {
            const botId = Number($("qualBotSelect").value || 0);
            if (!botId) return;
            const btn = $("btnRunQualify");
            btn.disabled = true;
            btn.innerHTML = `<i class="fas fa-spinner fa-spin"></i> Qualification (5 matchs) en cours...`;
            try {
                const res = await apiFetch(`/arena/api/bots/${botId}/qualify`, {
                    method: "POST",
                    body: JSON.stringify({}),
                });
                const q = res.qualification;
                state.qualMatches = q.matches || [];
                const box = $("qualResultsBox");
                box.innerHTML =
                    `<div class="qual-status-banner ${q.passed ? "passed" : "failed"}">` +
                    `${q.passed ? "✅ QUALIFIÉ !" : "❌ Non qualifié"} · Moyenne: <strong>${q.student_avg_cells}</strong> cases vs meilleur adversaire <strong>${q.best_opponent_avg_cells}</strong> (${q.wins}/5 victoires)` +
                    `</div>` +
                    (q.summaries || []).map((m, idx) => `
                        <div class="qual-match-row">
                            <span>M${m.match_num}: #${m.student_rank} (${m.student_cells} cases)</span>
                            <button type="button" class="btn secondary small qual-watch-btn" data-idx="${idx}"><i class="fas fa-play"></i> Voir</button>
                        </div>
                    `).join("");
                box.querySelectorAll(".qual-watch-btn").forEach((b) => {
                    b.addEventListener("click", () => loadReplay(state.qualMatches[Number(b.dataset.idx)], false, true));
                });
                if (state.qualMatches[0]) {
                    loadReplay(state.qualMatches[0], false, true);
                }
                if (res.bot) upsertLocalBot(res.bot);
                state.historyLoaded = true;
                loadMyMatches().catch(() => {});
            } catch (err) {
                swalThemed({ icon: "error", title: "Erreur", text: err.message });
            } finally {
                btn.disabled = false;
                btn.innerHTML = `<i class="fas fa-flag-checkered"></i> Passer la Qualification (5 matchs)`;
            }
        });

        $("btnRunPractice").addEventListener("click", async () => {
            const ids = Array.from(document.querySelectorAll(".prac-slot"))
                .map((s) => Number(s.value))
                .filter((v) => v > 0);
            if (ids.length < 2) {
                swalThemed({ icon: "warning", title: "Attention", text: "Sélectionnez au moins 2 participants." });
                return;
            }
            const btn = $("btnRunPractice");
            btn.disabled = true;
            btn.innerHTML = `<i class="fas fa-spinner fa-spin"></i> Simulation en cours...`;
            try {
                const res = await apiFetch("/arena/api/practice/match", {
                    method: "POST",
                    body: JSON.stringify({
                        bot_ids: ids,
                        grid_shape: $("pracShape").value,
                        rows: Number($("pracRows").value),
                        cols: Number($("pracCols").value),
                        max_turns: Number($("pracTurns").value),
                        wall_density: Number($("pracWalls").value) / 100.0,
                    }),
                });
                loadReplay(res.replay, false, true);
                state.historyLoaded = true;
                setTimeout(() => loadMyMatches().catch(() => {}), 1200);
            } catch (err) {
                swalThemed({ icon: "error", title: "Erreur", text: err.message });
            } finally {
                btn.disabled = false;
                btn.innerHTML = `<i class="fas fa-bolt"></i> Lancer le Match d'Entraînement`;
            }
        });

        document.querySelectorAll("#matchHistoryFilters .filter-pill").forEach((pill) => {
            pill.addEventListener("click", () => {
                document.querySelectorAll("#matchHistoryFilters .filter-pill").forEach((p) => p.classList.remove("active"));
                pill.classList.add("active");
                state.historyFilter = pill.dataset.filter || "all";
                loadMyMatches().catch(() => {});
            });
        });
        $("btnRefreshHistory").addEventListener("click", () => loadMyMatches().catch(() => {}));

        $("btnPlayPause").addEventListener("click", togglePlayback);
        $("btnStepBack").addEventListener("click", () => { stopPlayback(); renderFrame(state.frameIdx - 1); });
        $("btnStepForward").addEventListener("click", () => { stopPlayback(); renderFrame(state.frameIdx + 1); });
        $("btnRestart").addEventListener("click", () => { stopPlayback(); renderFrame(0); });
        $("turnSlider").addEventListener("input", (e) => { stopPlayback(); renderFrame(Number(e.target.value)); });
        $("leaderboardYearFilter").addEventListener("change", () => loadLeaderboard().catch(() => {}));
        $("btnRefreshTournaments").addEventListener("click", () => loadBootstrap().catch(() => {}));

        const sendSeq = async (action) => {
            if (!state.activeAdminTourId) return;
            try {
                await apiFetch(`/arena/api/admin/tournaments/${state.activeAdminTourId}/action`, {
                    method: "POST",
                    body: JSON.stringify({ action }),
                });
            } catch (err) {
                swalThemed({ icon: "error", title: "Erreur", text: err.message });
            }
        };
        $("btnSeqNext").addEventListener("click", () => sendSeq("next"));
        $("btnSeqSkip").addEventListener("click", () => sendSeq("skip_battle"));
        $("btnSeqParallel").addEventListener("click", () => sendSeq("finish_phase_parallel"));

        if ($("btnAdmCreateTour")) {
            $("admExistingTour").addEventListener("change", (e) => {
                const val = Number(e.target.value);
                state.activeAdminTourId = val > 0 ? val : null;
                syncAdminTourButtons();
            });

            $("btnAdmCheckQualified").addEventListener("click", () => {
                document.querySelectorAll(".adm-st-cb").forEach((cb) => {
                    cb.checked = cb.dataset.qualified === "1";
                });
            });

            $("btnAdmCheckAll").addEventListener("click", () => {
                document.querySelectorAll(".adm-st-cb").forEach((cb) => {
                    cb.checked = true;
                });
            });

            $("btnAdmCreateTour").addEventListener("click", async () => {
                const stIds = Array.from(document.querySelectorAll(".adm-st-cb:checked")).map((c) => Number(c.value));
                try {
                    const res = await apiFetch("/arena/api/admin/tournaments", {
                        method: "POST",
                        body: JSON.stringify({
                            title: $("admTourTitle").value,
                            study_year_filter: $("admYearFilter").value,
                            difficulty_tier: $("admDifficulty").value,
                            grid_shape: $("admShape").value,
                            rows: Number($("admRows").value),
                            cols: Number($("admCols").value),
                            max_turns: Number($("admTurns").value),
                            wall_density: Number($("admWalls").value) / 100.0,
                            execution_mode: $("admMode").value,
                            selected_student_bot_ids: stIds,
                        }),
                    });
                    state.activeAdminTourId = res.tournament.id;
                    await loadBootstrap();
                    swalThemed({ icon: "success", title: `Tournoi #${res.tournament.id} créé`, timer: 1000, showConfirmButton: false });
                } catch (err) {
                    swalThemed({ icon: "error", title: "Erreur", text: err.message });
                }
            });

            $("btnAdmLockTour").addEventListener("click", async () => {
                if (!state.activeAdminTourId) return;
                try {
                    await apiFetch(`/arena/api/admin/tournaments/${state.activeAdminTourId}/lock`, { method: "POST" });
                    await loadBootstrap();
                    swalThemed({ icon: "success", title: "Soumissions verrouillées", timer: 900, showConfirmButton: false });
                } catch (err) {
                    swalThemed({ icon: "error", title: "Erreur", text: err.message });
                }
            });

            $("btnAdmStartTour").addEventListener("click", async () => {
                if (!state.activeAdminTourId) return;
                try {
                    await apiFetch(`/arena/api/admin/tournaments/${state.activeAdminTourId}/start`, {
                        method: "POST",
                        body: JSON.stringify({ mode: $("admMode").value }),
                    });
                    $("admTourStatus").textContent = `Tournoi #${state.activeAdminTourId} lancé !`;
                    pollAdminTournament(state.activeAdminTourId);
                } catch (err) {
                    swalThemed({ icon: "error", title: "Erreur", text: err.message });
                }
            });

            $("btnAdmNewAi").addEventListener("click", () => {
                state.editingAiBotId = null;
                $("admAiFormTitle").textContent = "Nouvelle IA de référence";
                $("admAiName").value = "";
                $("admAiTier").value = "medium";
                $("admAiNote").value = "";
                $("admAiCode").value = (state.bootstrap && state.bootstrap.starter_template) || "";
                $("admAiCode").disabled = false;
                $("btnAdmTestAiCompile").disabled = false;
                $("admAiCompileMsg").classList.add("hidden");
                $("admAiEditorBox").classList.remove("hidden");
                $("admAiEditorBox").scrollIntoView({ behavior: "smooth", block: "nearest" });
            });

            $("btnAdmCancelAi").addEventListener("click", () => {
                $("admAiEditorBox").classList.add("hidden");
            });

            $("btnAdmTestAiCompile").addEventListener("click", async () => {
                const msg = $("admAiCompileMsg");
                msg.classList.remove("hidden", "ok", "err");
                msg.textContent = "Compilation en cours...";
                try {
                    const res = await apiFetch("/arena/api/bots/compile", {
                        method: "POST",
                        body: JSON.stringify({ name: $("admAiName").value || "IA", source_code: $("admAiCode").value }),
                    });
                    if (res.compiled_ok) {
                        msg.classList.add("ok");
                        msg.textContent = "✅ Compilation réussie (0 erreur).";
                    } else {
                        msg.classList.add("err");
                        msg.innerHTML = (res.errors || []).map((e) => `L${e.line || "?"}: ${escapeHtml(e.message)}`).join("<br>");
                    }
                } catch (err) {
                    msg.classList.add("err");
                    msg.textContent = err.message;
                }
            });

            $("btnAdmSaveAi").addEventListener("click", async () => {
                const payload = {
                    name: $("admAiName").value,
                    difficulty_tier: $("admAiTier").value,
                    strategy_note: $("admAiNote").value,
                };
                if (!$("admAiCode").disabled) {
                    payload.source_code = $("admAiCode").value;
                }
                try {
                    if (state.editingAiBotId) {
                        await apiFetch(`/arena/api/admin/ai-bots/${state.editingAiBotId}`, { method: "PUT", body: JSON.stringify(payload) });
                    } else {
                        await apiFetch("/arena/api/admin/ai-bots", { method: "POST", body: JSON.stringify(payload) });
                    }
                    $("admAiEditorBox").classList.add("hidden");
                    await loadBootstrap();
                    swalThemed({ icon: "success", title: "IA enregistrée", timer: 900, showConfirmButton: false });
                } catch (err) {
                    swalThemed({ icon: "error", title: "Erreur", text: err.message });
                }
            });
        }
    }

    document.addEventListener("DOMContentLoaded", async () => {
        initEditor();
        bindEvents();
        setPlaybackEnabled(false);
        try {
            await loadBootstrap();
        } catch (err) {
            swalThemed({ icon: "error", title: "Erreur de chargement", text: err.message });
        }
    });
})();
