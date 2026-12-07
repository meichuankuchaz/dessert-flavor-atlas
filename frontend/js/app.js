/* Application Bootstrap, Navigation, Filter Pills Bar, and Dessert Detail Modal */
window.AppShell = (() => {
  const { state } = window.DessertAppState;

  function renderTopAndPills() {
    const topbar = document.getElementById("topbar");
    const filterBar = document.getElementById("filter-bar");
    const isWelcome = state.activeView === "welcome";

    topbar.classList.toggle("hidden", isWelcome);

    // Highlight active tab
    document.querySelectorAll(".nav-tab").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.view === state.activeView);
    });

    // Compare badge in topbar
    const compBadge = document.getElementById("btn-compare-badge");
    if (state.compareIds.length > 0 && state.exploreData) {
      compBadge.classList.remove("hidden");
      compBadge.textContent = state.compareIds.length === 2
        ? "对比已就绪 (2/2) →"
        : "已选对比甜品 (1/2)";
    } else {
      compBadge.classList.add("hidden");
    }

    // Active filter chips bar
    if (isWelcome || !state.bootstrap) {
      filterBar.classList.add("hidden");
      return;
    }

    const chips = [];
    const f = state.filters;
    const countryZh = new Map(state.bootstrap.countries.map((c) => [c.country_en, c.country_zh]));
    const contZh = new Map(state.bootstrap.continents.map((c) => [c.id, c.name_zh]));
    const flavZh = new Map(state.bootstrap.flavors.map((fl) => [fl.id, fl.name_zh]));
    const ingZh = new Map(state.bootstrap.canonical_ingredients.map((i) => [i.id, i.name_zh]));

    f.countries.forEach((c) => chips.push({ label: `国家：${countryZh.get(c) || c}`, onRemove: () => window.DessertAppState.toggleFilterItem("countries", c, true) }));
    f.continents.forEach((c) => chips.push({ label: `大洲：${contZh.get(c) || c}`, onRemove: () => window.DessertAppState.toggleFilterItem("continents", c, true) }));
    f.flavors.forEach((fl) => chips.push({ label: `风味：${flavZh.get(fl) || fl}`, onRemove: () => window.DessertAppState.toggleFilterItem("flavors", fl, true) }));
    f.ingredients.forEach((ig) => chips.push({ label: `食材：${ingZh.get(ig) || ig}`, onRemove: () => window.DessertAppState.toggleFilterItem("ingredients", ig, true) }));
    if (f.dorm_friendly === true) chips.push({ label: "仅看宿舍可做", onRemove: () => window.DessertAppState.updateFilters({ dorm_friendly: null }, true) });
    f.dorm_status.forEach((st) => chips.push({ label: `设备：${window.DessertAppState.dormStatusLabel(st)}`, onRemove: () => window.DessertAppState.toggleFilterItem("dorm_status", st, true) }));
    if (f.festive_only) chips.push({ label: "圣诞/节庆款", onRemove: () => window.DessertAppState.updateFilters({ festive_only: false }, true) });
    if (f.needs_fridge !== null) chips.push({ label: f.needs_fridge ? "需要冷藏" : "无需冰箱", onRemove: () => window.DessertAppState.updateFilters({ needs_fridge: null }, true) });
    if (f.sweetness_min > 1.0 || f.sweetness_max < 5.0) chips.push({ label: `甜度 ${f.sweetness_min.toFixed(1)}–${f.sweetness_max.toFixed(1)}`, onRemove: () => window.DessertAppState.updateFilters({ sweetness_min: 1.0, sweetness_max: 5.0 }, true) });
    if (f.difficulty_min > 1.0 || f.difficulty_max < 5.0) chips.push({ label: `难度 ${f.difficulty_min.toFixed(1)}–${f.difficulty_max.toFixed(1)}`, onRemove: () => window.DessertAppState.updateFilters({ difficulty_min: 1.0, difficulty_max: 5.0 }, true) });
    if (f.search.trim()) chips.push({ label: `搜索：${f.search.trim()}`, onRemove: () => window.DessertAppState.updateFilters({ search: "" }, true) });

    if (!chips.length) {
      filterBar.classList.add("hidden");
      filterBar.innerHTML = "";
      return;
    }

    filterBar.classList.remove("hidden");
    filterBar.innerHTML = `
      <span class="filter-bar-label">全局联动筛选 (${state.exploreData?.filtered_count ?? 0}/${state.exploreData?.total_count ?? 0})：</span>
      ${chips.map((ch, i) => `<span class="filter-chip">${ch.label}<button data-cidx="${i}" title="移除该筛选">×</button></span>`).join("")}
      <button id="btn-global-reset" class="filter-reset-btn">重置全部</button>
    `;
    filterBar.querySelectorAll("[data-cidx]").forEach((b) => {
      b.addEventListener("click", () => chips[Number(b.dataset.cidx)].onRemove());
    });
    filterBar.querySelector("#btn-global-reset").addEventListener("click", () => window.DessertAppState.resetAllFilters());
  }

  function renderActiveView() {
    const mapViews = {
      welcome: { id: "view-welcome", mod: window.WelcomeView },
      explore: { id: "view-explore", mod: window.ExploreView },
      dashboard: { id: "view-dashboard", mod: window.DashboardView },
      planets: { id: "view-planets", mod: window.PlanetsView },
      recipes: { id: "view-recipes", mod: window.RecipesView },
    };

    Object.entries(mapViews).forEach(([key, cfg]) => {
      const el = document.getElementById(cfg.id);
      const isActive = state.activeView === key;
      el.classList.toggle("hidden", !isActive);
      el.classList.toggle("active", isActive);
      if (isActive && (key === "welcome" || state.exploreData)) {
        cfg.mod.render(el, state);
      }
    });
  }

  async function openDessertModal(dessertId) {
    const backdrop = document.getElementById("detail-modal-backdrop");
    const modal = document.getElementById("detail-modal");
    backdrop.classList.remove("hidden");
    modal.innerHTML = `<p style="color:var(--ink-muted);">正在读取甜品原始配料与证据...</p>`;

    const res = await fetch(`/api/desserts/${encodeURIComponent(dessertId)}`);
    if (!res.ok) {
      modal.innerHTML = `<p>未找到该甜品信息。</p>`;
      return;
    }
    const d = await res.json();
    const inComp = state.compareIds.includes(d.id);

    const evEntries = Object.entries(d.flavor_evidence || {}).map(([fid, rawList]) => {
      const fm = window.DessertAppState.getFlavorMeta(fid);
      return `<div style="display:flex; align-items:center; gap:8px; margin-bottom:5px; font-size:12.5px;">
        <span class="flavor-tag" style="background:${fm?.color || "#888"}1E; color:${fm?.color || "#333"};">${fm?.name_zh || fid}</span>
        <span style="color:var(--ink-secondary);">触发原料证据：<code>${rawList.join(", ")}</code></span>
      </div>`;
    }).join("");

    modal.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:12px; margin-bottom:12px;">
        <div>
          <h2 style="margin:0; font-family:var(--font-serif); font-size:22px;">${d.name_zh}</h2>
          <div style="font-size:13px; color:var(--ink-muted); margin-top:3px;">
            ${d.name_en} · ${d.country_zh}（${d.continent_zh}） · TheMealDB ID #${d.id}
          </div>
        </div>
        <button id="btn-close-detail-modal" class="small-btn">关闭 ×</button>
      </div>

      <div class="recipe-badges" style="margin-bottom:14px;">
        <span class="badge ${d.dorm_friendly ? "badge-dorm" : "badge-oven"}">${d.dorm_friendly ? "✅ 宿舍可复刻" : "🔥 需烤箱/油炸"}</span>
        ${d.needs_fridge ? `<span class="badge badge-fridge">⚠️ 需要冰箱冷藏</span>` : `<span class="badge" style="background:var(--bg-parchment);">无需冰箱</span>`}
        ${d.is_festive ? `<span class="badge badge-festive">🎄 ${d.festive_note}</span>` : ""}
        <span class="badge" style="background:var(--bg-parchment);">甜度 ${d.sweetness.toFixed(1)} / 5</span>
        <span class="badge" style="background:var(--bg-parchment);">难度 ${d.difficulty.toFixed(1)} / 5</span>
      </div>

      <div style="display:grid; grid-template-columns:1fr 1fr; gap:14px; margin-bottom:14px;">
        <div class="val-card" style="margin:0;">
          <h4>风味特征与原料证据链</h4>
          ${evEntries || `<p style="font-size:12.5px; color:var(--ink-muted); margin:0;">基础面团甜点，未命中 12 种特征风味词典。</p>`}
          <div style="font-size:12px; color:var(--ink-secondary); margin-top:8px;">
            <strong>所需工具：</strong>${d.tools_zh.join("、")}
          </div>
        </div>
        <div class="val-card" style="margin:0;">
          <h4>主要配料清单（${d.ingredients.length} 项）</h4>
          <div style="max-height:165px; overflow-y:auto; font-size:12.5px; color:var(--ink-secondary);">
            ${d.ingredients.map((x) => `<div>• <strong>${x.name_zh}</strong> (${x.name_en}) ${x.measure ? `— ${x.measure}` : ""}</div>`).join("")}
          </div>
        </div>
      </div>

      <div class="val-card">
        <h4>简化实操步骤</h4>
        <ol style="margin:0; padding-left:18px; font-size:13px; color:var(--ink-secondary);">
          ${d.dorm_steps_zh.map((s) => `<li style="margin-bottom:4px;">${s}</li>`).join("")}
        </ol>
      </div>

      <details style="margin-bottom:14px; font-size:12.5px; color:var(--ink-secondary);">
        <summary style="cursor:pointer; font-weight:600; color:var(--ink-primary);">展开 TheMealDB 原始英文制作步骤</summary>
        <p style="white-space:pre-line; margin-top:8px; padding:10px; background:var(--bg-parchment); border-radius:10px;">${d.instructions_en}</p>
      </details>

      <div style="display:flex; justify-content:space-between; align-items:center; gap:10px;">
        ${d.source_url ? `<a href="${d.source_url}" target="_blank" rel="noreferrer" style="font-size:12px; color:var(--accent-pine);">查看原始食谱出处 ↗</a>` : `<span></span>`}
        <div style="display:flex; gap:8px;">
          <button id="btn-modal-comp" class="small-btn ${inComp ? "primary" : ""}">${inComp ? "已加入对比 ✓" : "+ 加入双甜品对比"}</button>
          <button id="btn-modal-jump-planets" class="small-btn">在甜品星球查看</button>
        </div>
      </div>
    `;

    modal.querySelector("#btn-close-detail-modal").addEventListener("click", closeDessertModal);
    modal.querySelector("#btn-modal-comp").addEventListener("click", async () => {
      await window.DessertAppState.toggleCompareId(d.id);
      openDessertModal(d.id);
    });
    modal.querySelector("#btn-modal-jump-planets").addEventListener("click", () => {
      closeDessertModal();
      window.DessertAppState.setView("planets");
    });
  }

  function closeDessertModal() {
    document.getElementById("detail-modal-backdrop").classList.add("hidden");
  }

  async function boot() {
    document.getElementById("brand-svg-slot").innerHTML = window.DessertIllustrations.brandCupcake();

    document.getElementById("btn-brand-welcome").addEventListener("click", () => {
      window.DessertAppState.setView("welcome");
    });

    document.querySelectorAll(".nav-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        window.DessertAppState.setView(btn.dataset.view);
      });
    });

    document.getElementById("btn-compare-badge").addEventListener("click", () => {
      window.DessertAppState.setView("planets");
    });

    document.getElementById("btn-mute").addEventListener("click", () => {
      const m = window.DessertAudio.toggleMute();
      document.getElementById("mute-label").textContent = m ? "音效：关" : "音效：开";
    });

    document.getElementById("btn-open-validation").addEventListener("click", () => {
      window.ValidationDrawer.open();
    });

    document.getElementById("detail-modal-backdrop").addEventListener("click", (e) => {
      if (e.target.id === "detail-modal-backdrop") closeDessertModal();
    });
    document.getElementById("validation-drawer-backdrop").addEventListener("click", (e) => {
      if (e.target.id === "validation-drawer-backdrop") window.ValidationDrawer.close();
    });

    window.DessertAppState.subscribe(() => {
      renderTopAndPills();
      renderActiveView();
    });

    // Render welcome screen immediately while bootstrap/world-map load
    renderTopAndPills();
    renderActiveView();
    await window.DessertAppState.initData();
  }

  document.addEventListener("DOMContentLoaded", boot);

  return { openDessertModal, closeDessertModal };
})();
