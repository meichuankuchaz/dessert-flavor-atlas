/* Screen 5: Dorm-Friendly Recipe Filtering & Card Stream */
window.RecipesView = (() => {
  let rootEl = null;

  function ensureShell(container) {
    if (rootEl) return;
    rootEl = container;
    container.innerHTML = `
      <div class="page-wrap">
        <section class="panel-card recipes-filter-card" style="gap:10px;">
          <div class="filter-group" style="gap:5px;">
            <label class="group-lbl" for="rec-equip-sel">设备：</label>
            <select id="rec-equip-sel" class="select-input" style="max-width:168px;">
              <option value="all">全部制作方式</option>
              <option value="dorm_friendly">✅ 全部宿舍可复刻 (39款)</option>
              <option value="dorm_easy">⚡ 免明火直做 / 微波</option>
              <option value="dorm_pot">🍲 宿舍电煮锅 / 蒸煮</option>
              <option value="needs_oven">🔥 需要烤箱烘焙</option>
            </select>
          </div>
          <div class="filter-group" style="gap:5px;">
            <label class="group-lbl" for="rec-diff-sel">难度：</label>
            <select id="rec-diff-sel" class="select-input" style="max-width:134px;">
              <option value="all">全部难度</option>
              <option value="easy">超简单 (≤ 2.2)</option>
              <option value="medium">轻松上手 (≤ 2.8)</option>
              <option value="hard">进阶挑战 (&gt; 2.8)</option>
            </select>
          </div>
          <div class="filter-group" style="gap:5px;">
            <label class="group-lbl" for="rec-fridge-sel">冷藏：</label>
            <select id="rec-fridge-sel" class="select-input" style="max-width:142px;">
              <option value="all">不限冷藏</option>
              <option value="no">常温即做 (无需冰箱)</option>
              <option value="yes">⚠️ 需要冰箱冷藏</option>
            </select>
          </div>
          <div class="filter-group" style="gap:5px;">
            <label class="group-lbl" for="rec-flavor-sel">风味：</label>
            <select id="rec-flavor-sel" class="select-input" style="max-width:148px;">
              <option value="">全部风味</option>
            </select>
          </div>
          <button id="rec-btn-festive" class="small-btn">🎄 节庆款</button>
          <span id="rec-count-badge" class="badge badge-dorm tabular-nums" style="margin-left:auto;"></span>
          <button id="rec-btn-reset" class="small-btn">重置</button>
        </section>

        <section id="recipes-grid" class="recipes-grid"></section>
      </div>
    `;

    container.querySelector("#rec-equip-sel").addEventListener("change", (e) => {
      const v = e.target.value;
      if (v === "all") {
        window.DessertAppState.updateFilters({ dorm_friendly: null, dorm_status: [] }, true);
      } else if (v === "dorm_friendly") {
        window.DessertAppState.updateFilters({ dorm_friendly: true, dorm_status: [] }, true);
      } else {
        window.DessertAppState.updateFilters({ dorm_friendly: null, dorm_status: [v] }, true);
      }
    });

    container.querySelector("#rec-diff-sel").addEventListener("change", (e) => {
      const v = e.target.value;
      if (v === "all") window.DessertAppState.updateFilters({ difficulty_min: 1.0, difficulty_max: 5.0 }, true);
      else if (v === "easy") window.DessertAppState.updateFilters({ difficulty_min: 1.0, difficulty_max: 2.2 }, true);
      else if (v === "medium") window.DessertAppState.updateFilters({ difficulty_min: 1.0, difficulty_max: 2.8 }, true);
      else window.DessertAppState.updateFilters({ difficulty_min: 2.9, difficulty_max: 5.0 }, true);
    });

    container.querySelector("#rec-fridge-sel").addEventListener("change", (e) => {
      const v = e.target.value;
      window.DessertAppState.updateFilters({
        needs_fridge: v === "all" ? null : (v === "yes"),
      }, true);
    });

    container.querySelector("#rec-flavor-sel").addEventListener("change", (e) => {
      const v = e.target.value;
      window.DessertAppState.updateFilters({ flavors: v ? [v] : [] }, true);
    });

    container.querySelector("#rec-btn-festive").addEventListener("click", () => {
      const cur = window.DessertAppState.state.filters.festive_only;
      window.DessertAppState.updateFilters({ festive_only: !cur }, true);
    });

    container.querySelector("#rec-btn-reset").addEventListener("click", () => window.DessertAppState.resetAllFilters());
  }

  function syncControls(state) {
    const f = state.filters;
    const eqSel = rootEl.querySelector("#rec-equip-sel");
    if (f.dorm_status.length === 1) eqSel.value = f.dorm_status[0];
    else if (f.dorm_friendly === true) eqSel.value = "dorm_friendly";
    else eqSel.value = "all";

    const dfSel = rootEl.querySelector("#rec-diff-sel");
    if (f.difficulty_min === 1.0 && f.difficulty_max <= 2.2) dfSel.value = "easy";
    else if (f.difficulty_min === 1.0 && f.difficulty_max <= 2.8) dfSel.value = "medium";
    else if (f.difficulty_min >= 2.9) dfSel.value = "hard";
    else dfSel.value = "all";

    const frSel = rootEl.querySelector("#rec-fridge-sel");
    frSel.value = f.needs_fridge === null ? "all" : (f.needs_fridge ? "yes" : "no");

    const flSel = rootEl.querySelector("#rec-flavor-sel");
    if (flSel.options.length <= 1 && state.bootstrap) {
      state.bootstrap.flavors.forEach((fl) => {
        const opt = document.createElement("option");
        opt.value = fl.id;
        opt.textContent = `${fl.name_zh} (${fl.family_zh})`;
        flSel.appendChild(opt);
      });
    }
    flSel.value = f.flavors.length === 1 ? f.flavors[0] : "";

    rootEl.querySelector("#rec-btn-festive").classList.toggle("active", f.festive_only === true);
  }

  function renderCards(state) {
    const grid = rootEl.querySelector("#recipes-grid");
    const badge = rootEl.querySelector("#rec-count-badge");
    const list = [...state.exploreData.desserts].sort((a, b) => {
      // Surface dorm-friendly & simpler recipes first for helpful browsing
      if (a.dorm_friendly !== b.dorm_friendly) return a.dorm_friendly ? -1 : 1;
      return a.difficulty - b.difficulty;
    });

    badge.textContent = `当前匹配 ${list.length} 款甜品食谱`;

    if (!list.length) {
      grid.innerHTML = `<div class="panel-card" style="grid-column:1/-1; padding:34px; text-align:center; color:var(--ink-muted);">没有符合该组合条件的食谱，请放宽难度或设备限制试试。</div>`;
      return;
    }

    grid.innerHTML = list.map((d) => {
      const inComp = state.compareIds.includes(d.id);
      const flavTags = d.flavors.slice(0, 3).map((fid) => {
        const fm = window.DessertAppState.getFlavorMeta(fid);
        return fm ? `<span class="flavor-tag" style="background:${fm.color}1C; color:${fm.color};">${fm.name_zh}</span>` : "";
      }).join("");
      const coreIngs = d.ingredients.slice(0, 5).map((x) => x.name_zh).join("、");

      return `
        <article class="recipe-card">
          <div class="recipe-card-head">
            <h3>${d.name_zh}</h3>
            <span class="badge" style="background:var(--bg-parchment);">${d.country_zh}</span>
          </div>
          <div class="recipe-card-sub">
            ${d.name_en} · <span class="tabular-nums">甜度 ${d.sweetness.toFixed(1)} · 难度 ${d.difficulty.toFixed(1)}</span>
          </div>
          <div class="recipe-badges">
            <span class="badge ${d.dorm_friendly ? "badge-dorm" : "badge-oven"}">
              ${d.dorm_friendly ? "✅ 宿舍友好" : (d.needs_deep_fry ? "🔥 需热油锅" : "🔥 需要烤箱")}
            </span>
            ${d.dorm_status === "dorm_easy" ? `<span class="badge badge-dorm">⚡ 免明火直做</span>` : ""}
            ${d.needs_fridge ? `<span class="badge badge-fridge">⚠️ 需要冷藏</span>` : `<span class="badge" style="background:var(--bg-parchment);">常温即可</span>`}
            ${d.is_festive ? `<span class="badge badge-festive">🎄 节庆款</span>` : ""}
          </div>
          <div style="display:flex; flex-wrap:wrap; gap:5px; margin-bottom:8px;">${flavTags}</div>
          <div style="font-size:12px; color:var(--ink-secondary); margin-bottom:4px;">
            <strong>核心食材：</strong>${coreIngs}${d.ingredients.length > 5 ? " 等" : ""}
          </div>
          <ol class="recipe-steps">
            ${d.dorm_steps_zh.map((step) => `<li>${step}</li>`).join("")}
          </ol>
          <div class="recipe-card-foot">
            <button class="small-btn js-rec-detail" data-did="${d.id}">完整原料 & 原版步骤</button>
            <button class="small-btn ${inComp ? "primary" : ""} js-rec-comp" data-did="${d.id}">
              ${inComp ? "已加对比 ✓" : "+ 加入对比"}
            </button>
          </div>
        </article>
      `;
    }).join("");

    grid.querySelectorAll(".js-rec-detail").forEach((b) => b.addEventListener("click", () => window.AppShell.openDessertModal(b.dataset.did)));
    grid.querySelectorAll(".js-rec-comp").forEach((b) => b.addEventListener("click", () => window.DessertAppState.toggleCompareId(b.dataset.did)));
  }

  function render(container, state) {
    ensureShell(container);
    if (!state.exploreData) return;
    syncControls(state);
    renderCards(state);
  }

  return { render };
})();
