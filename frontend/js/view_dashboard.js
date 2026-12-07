/* Screen 3: Analytical Dashboard (Continent Bars, Sweetness x Difficulty Brush Scatter, Word Cloud, Detail Table) */
window.DashboardView = (() => {
  let rootEl = null;
  let sortCol = "difficulty";
  let sortAsc = true;

  function ensureShell(container) {
    if (rootEl) return;
    rootEl = container;
    container.innerHTML = `
      <div class="page-wrap">
        <!-- Top Unified Controls (inherits & syncs with Screen 2) -->
        <section class="panel-card dashboard-filters">
          <div class="dash-filter-row">
            <div class="filter-group">
              <label class="group-lbl">快捷场景：</label>
              <button id="dash-btn-dorm" class="small-btn">✅ 仅看宿舍友好</button>
              <button id="dash-btn-festive" class="small-btn">🎄 仅看圣诞/节庆</button>
            </div>
            <div class="filter-group">
              <label class="group-lbl" for="dash-flavor-sel">风味：</label>
              <select id="dash-flavor-sel" class="select-input">
                <option value="">全部风味</option>
              </select>
            </div>
            <div class="filter-group">
              <label class="group-lbl">大洲：</label>
              <div id="dash-continent-chips" style="display:flex; flex-wrap:wrap; gap:5px;"></div>
            </div>
          </div>
          <div class="dash-filter-row">
            <div class="range-box">
              <span>甜度：</span>
              <input id="dash-sw-min" type="range" min="1.0" max="5.0" step="0.1" value="1.0" />
              <span id="dash-sw-lbl" class="tabular-nums">1.0–5.0</span>
              <input id="dash-sw-max" type="range" min="1.0" max="5.0" step="0.1" value="5.0" />
            </div>
            <div class="range-box">
              <span>难度：</span>
              <input id="dash-df-min" type="range" min="1.0" max="5.0" step="0.1" value="1.0" />
              <span id="dash-df-lbl" class="tabular-nums">1.0–5.0</span>
              <input id="dash-df-max" type="range" min="1.0" max="5.0" step="0.1" value="5.0" />
            </div>
            <button id="dash-btn-clear-range" class="small-btn hidden">清除甜度/难度框选</button>
            <button id="dash-btn-reset" class="small-btn" style="margin-left:auto;">重置全部筛选</button>
          </div>
        </section>

        <!-- KPI Strip -->
        <section id="dash-kpi-strip" class="kpi-strip"></section>

        <!-- 2x2 Visualization Grid -->
        <section class="dashboard-charts-grid">
          <div class="panel-card">
            <header class="panel-header">
              <div class="panel-title-group">
                <h3>各大洲甜品分布</h3>
                <p>深色内条代表其中可在宿舍复刻的数量；点击柱条筛选大洲</p>
              </div>
            </header>
            <div class="chart-body"><svg id="dash-continent-svg" style="width:100%; height:100%;"></svg></div>
          </div>

          <div class="panel-card">
            <header class="panel-header">
              <div class="panel-title-group">
                <h3>甜度 × 制作难度分布（支持 2D 框选联动）</h3>
                <p>虚线框为「宿舍友好低糖易做区」；拖拽画布框选区间可同步筛选地图与清单</p>
              </div>
            </header>
            <div class="chart-body"><svg id="dash-scatter-svg" style="width:100%; height:100%;"></svg></div>
          </div>

          <div class="panel-card">
            <header class="panel-header">
              <div class="panel-title-group">
                <h3>高频风味与食材词频</h3>
                <p>点击任意词条即可筛选含该风味或核心食材的甜品</p>
              </div>
              <div class="segmented" id="dash-cloud-seg">
                <button data-mode="cloud" class="active">词云视图</button>
                <button data-mode="bar">精确排序</button>
              </div>
            </header>
            <div class="chart-body" id="dash-cloud-body"></div>
          </div>

          <div class="panel-card">
            <header class="panel-header">
              <div class="panel-title-group">
                <h3>当前子集实时分析洞察</h3>
                <p>随筛选与框选条件即时更新的数据发现</p>
              </div>
              <button id="dash-goto-recipes" class="small-btn primary">前往宿舍食谱 →</button>
            </header>
            <div class="chart-body" id="dash-insights-body"></div>
          </div>
        </section>

        <!-- Detailed Filtered Table -->
        <section class="panel-card">
          <header class="panel-header">
            <div class="panel-title-group">
              <h3 id="dash-table-title">筛选后甜品明细清单</h3>
              <p>点击列标题可排序，点击操作按钮可查看风味证据或加入对比</p>
            </div>
          </header>
          <div class="table-scroll">
            <table class="data-table">
              <thead>
                <tr>
                  <th data-sort="name_zh">甜品名称</th>
                  <th data-sort="country_zh">产地国家</th>
                  <th>核心风味</th>
                  <th data-sort="sweetness">甜度 (1-5)</th>
                  <th data-sort="difficulty">难度 (1-5)</th>
                  <th>制作环境标签</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody id="dash-table-body"></tbody>
            </table>
          </div>
        </section>
      </div>
    `;

    // Bind filter controls
    container.querySelector("#dash-btn-dorm").addEventListener("click", () => {
      const cur = window.DessertAppState.state.filters.dorm_friendly;
      window.DessertAppState.updateFilters({ dorm_friendly: cur === true ? null : true }, true);
    });
    container.querySelector("#dash-btn-festive").addEventListener("click", () => {
      const cur = window.DessertAppState.state.filters.festive_only;
      window.DessertAppState.updateFilters({ festive_only: !cur }, true);
    });
    container.querySelector("#dash-flavor-sel").addEventListener("change", (e) => {
      const v = e.target.value;
      window.DessertAppState.updateFilters({ flavors: v ? [v] : [] }, true);
    });

    const swMin = container.querySelector("#dash-sw-min");
    const swMax = container.querySelector("#dash-sw-max");
    const dfMin = container.querySelector("#dash-df-min");
    const dfMax = container.querySelector("#dash-df-max");
    const syncRange = () => {
      const s1 = Math.min(parseFloat(swMin.value), parseFloat(swMax.value));
      const s2 = Math.max(parseFloat(swMin.value), parseFloat(swMax.value));
      const d1 = Math.min(parseFloat(dfMin.value), parseFloat(dfMax.value));
      const d2 = Math.max(parseFloat(dfMin.value), parseFloat(dfMax.value));
      window.DessertAppState.updateFilters({
        sweetness_min: s1, sweetness_max: s2,
        difficulty_min: d1, difficulty_max: d2,
      });
    };
    [swMin, swMax, dfMin, dfMax].forEach((el) => el.addEventListener("input", syncRange));

    container.querySelector("#dash-btn-clear-range").addEventListener("click", () => {
      window.DessertAppState.updateFilters({
        sweetness_min: 1.0, sweetness_max: 5.0,
        difficulty_min: 1.0, difficulty_max: 5.0,
      }, true);
    });
    container.querySelector("#dash-btn-reset").addEventListener("click", () => window.DessertAppState.resetAllFilters());
    container.querySelector("#dash-goto-recipes").addEventListener("click", () => window.DessertAppState.setView("recipes"));

    container.querySelectorAll("#dash-cloud-seg button").forEach((btn) => {
      btn.addEventListener("click", () => {
        window.DessertAppState.state.wordCloudMode = btn.dataset.mode;
        renderWordCloud(window.DessertAppState.state);
      });
    });

    container.querySelectorAll("th[data-sort]").forEach((th) => {
      th.addEventListener("click", () => {
        const col = th.dataset.sort;
        if (sortCol === col) sortAsc = !sortAsc;
        else { sortCol = col; sortAsc = true; }
        renderTable(window.DessertAppState.state);
      });
    });
  }

  function syncControls(state) {
    const f = state.filters;
    rootEl.querySelector("#dash-btn-dorm").classList.toggle("active", f.dorm_friendly === true);
    rootEl.querySelector("#dash-btn-festive").classList.toggle("active", f.festive_only === true);

    const sel = rootEl.querySelector("#dash-flavor-sel");
    if (sel.options.length <= 1 && state.bootstrap) {
      state.bootstrap.flavors.forEach((fl) => {
        const opt = document.createElement("option");
        opt.value = fl.id;
        opt.textContent = `${fl.name_zh} (${fl.family_zh})`;
        sel.appendChild(opt);
      });
    }
    sel.value = f.flavors.length === 1 ? f.flavors[0] : "";

    const chipsWrap = rootEl.querySelector("#dash-continent-chips");
    if (state.bootstrap) {
      chipsWrap.innerHTML = state.bootstrap.continents.map((c) => {
        const active = f.continents.includes(c.id);
        return `<button class="small-btn ${active ? "active" : ""}" data-cont="${c.id}">${c.name_zh}</button>`;
      }).join("");
      chipsWrap.querySelectorAll("button").forEach((b) => {
        b.addEventListener("click", () => window.DessertAppState.toggleFilterItem("continents", b.dataset.cont, true));
      });
    }

    rootEl.querySelector("#dash-sw-min").value = f.sweetness_min;
    rootEl.querySelector("#dash-sw-max").value = f.sweetness_max;
    rootEl.querySelector("#dash-sw-lbl").textContent = `${f.sweetness_min.toFixed(1)}–${f.sweetness_max.toFixed(1)}`;
    rootEl.querySelector("#dash-df-min").value = f.difficulty_min;
    rootEl.querySelector("#dash-df-max").value = f.difficulty_max;
    rootEl.querySelector("#dash-df-lbl").textContent = `${f.difficulty_min.toFixed(1)}–${f.difficulty_max.toFixed(1)}`;

    const hasRange = f.sweetness_min > 1.0 || f.sweetness_max < 5.0 || f.difficulty_min > 1.0 || f.difficulty_max < 5.0;
    rootEl.querySelector("#dash-btn-clear-range").classList.toggle("hidden", !hasRange);
  }

  function renderKpis(state) {
    const exp = state.exploreData;
    const d = exp.dashboard;
    const pct = exp.filtered_count ? ((d.dorm_friendly_count / exp.filtered_count) * 100).toFixed(1) : "0.0";
    rootEl.querySelector("#dash-kpi-strip").innerHTML = `
      <div class="kpi-card">
        <small>当前筛选甜品数</small>
        <strong class="tabular-nums">${exp.filtered_count} <span style="font-size:14px; font-weight:400; color:var(--ink-muted);">/ ${exp.total_count}</span></strong>
        <span class="kpi-sub">覆盖 ${exp.map_countries.length} 个国家/地区</span>
      </div>
      <div class="kpi-card">
        <small>宿舍可复刻甜品</small>
        <strong class="tabular-nums">${d.dorm_friendly_count} 款</strong>
        <span class="kpi-sub">占当前结果 ${pct}%</span>
      </div>
      <div class="kpi-card">
        <small>平均甜度 / 平均难度</small>
        <strong class="tabular-nums">${d.avg_sweetness} / ${d.avg_difficulty}</strong>
        <span class="kpi-sub">满分 5.0 连续量化评分</span>
      </div>
      <div class="kpi-card">
        <small>低糖易做黄金区</small>
        <strong class="tabular-nums">${d.dorm_low_sugar_zone_count} 款</strong>
        <span class="kpi-sub">甜度 ≤ 3.3 且 难度 ≤ 2.6</span>
      </div>
    `;
  }

  function renderContinentBars(state) {
    const svg = d3.select("#dash-continent-svg");
    const box = svg.node()?.parentElement;
    if (!box) return;
    const w = box.clientWidth - 32 || 520;
    const h = 280;
    svg.attr("viewBox", `0 0 ${w} ${h}`).selectAll("*").remove();

    const data = state.exploreData.dashboard.continent_bars;
    const margin = { top: 12, right: 56, bottom: 24, left: 72 };
    const iw = w - margin.left - margin.right;
    const ih = h - margin.top - margin.bottom;

    const maxV = d3.max(data, (d) => d.count) || 1;
    const x = d3.scaleLinear().domain([0, maxV]).nice().range([0, iw]);
    const y = d3.scaleBand().domain(data.map((d) => d.name_zh)).range([0, ih]).padding(0.28);

    const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
    g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(5).tickSizeOuter(0))
      .call((ax) => ax.selectAll("text").attr("fill", "#7D6354").attr("font-size", "11px"))
      .call((ax) => ax.select(".domain").attr("stroke", "#D5C3B0"));

    g.append("g").call(d3.axisLeft(y).tickSizeOuter(0))
      .call((ax) => ax.selectAll("text").attr("fill", "#3A251B").attr("font-size", "12px").attr("font-weight", "600"))
      .call((ax) => ax.select(".domain").attr("stroke", "#D5C3B0"));

    const activeConts = new Set(state.filters.continents);
    const rows = g.selectAll("g.bar-row").data(data).enter().append("g")
      .style("cursor", "pointer")
      .on("click", (_, d) => window.DessertAppState.toggleFilterItem("continents", d.id, true))
      .on("mousemove", (event, d) => {
        window.DessertAppState.showTooltip(
          `<strong>${d.name_zh}</strong><br/>总计：<b>${d.count}</b> 道 · 宿舍可复刻：<b>${d.dorm_count}</b> 道`,
          event,
        );
      })
      .on("mouseleave", () => window.DessertAppState.hideTooltip());

    rows.append("rect")
      .attr("x", 0)
      .attr("y", (d) => y(d.name_zh))
      .attr("width", (d) => x(d.count))
      .attr("height", y.bandwidth())
      .attr("rx", 6)
      .attr("fill", (d) => d.color)
      .attr("fill-opacity", (d) => (activeConts.size && !activeConts.has(d.id) ? 0.28 : 0.72));

    // Inner dorm-friendly overlay bar
    rows.append("rect")
      .attr("x", 0)
      .attr("y", (d) => y(d.name_zh) + y.bandwidth() * 0.25)
      .attr("width", (d) => x(d.dorm_count))
      .attr("height", y.bandwidth() * 0.5)
      .attr("rx", 4)
      .attr("fill", "#3F6F5B")
      .attr("fill-opacity", 0.85);

    rows.append("text")
      .attr("x", (d) => x(d.count) + 6)
      .attr("y", (d) => y(d.name_zh) + y.bandwidth() / 2)
      .attr("dy", "0.35em")
      .attr("font-size", "11.5px")
      .attr("fill", "#3A251B")
      .text((d) => `${d.count} (${d.dorm_count}宿舍)`);
  }

  function renderScatter(state) {
    const svg = d3.select("#dash-scatter-svg");
    const box = svg.node()?.parentElement;
    if (!box) return;
    const w = box.clientWidth - 32 || 520;
    const h = 280;
    svg.attr("viewBox", `0 0 ${w} ${h}`).selectAll("*").remove();

    const margin = { top: 14, right: 20, bottom: 34, left: 42 };
    const iw = w - margin.left - margin.right;
    const ih = h - margin.top - margin.bottom;

    const x = d3.scaleLinear().domain([1.0, 5.1]).range([0, iw]);
    const y = d3.scaleLinear().domain([1.0, 5.1]).range([ih, 0]);
    const contColor = new Map((state.bootstrap?.continents || []).map((c) => [c.id, c.color]));

    const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

    // Dorm-friendly low-sugar easy zone highlight rectangle
    const zx1 = x(1.0), zx2 = x(3.3);
    const zy1 = y(2.6), zy2 = y(1.0);
    g.append("rect")
      .attr("x", zx1).attr("y", zy1)
      .attr("width", zx2 - zx1).attr("height", zy2 - zy1)
      .attr("fill", "rgba(63, 111, 91, 0.08)")
      .attr("stroke", "#3F6F5B")
      .attr("stroke-dasharray", "5 4")
      .attr("stroke-width", 1.3)
      .attr("rx", 6);
    g.append("text")
      .attr("x", zx1 + 8).attr("y", zy1 + 16)
      .attr("font-size", "11px").attr("font-weight", "600").attr("fill", "#3F6F5B")
      .text("宿舍友好 · 低糖易做区");

    // Axes
    g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(5))
      .call((ax) => ax.selectAll("text").attr("fill", "#7D6354").attr("font-size", "11px"))
      .call((ax) => ax.select(".domain").attr("stroke", "#D5C3B0"));
    g.append("g").call(d3.axisLeft(y).ticks(5))
      .call((ax) => ax.selectAll("text").attr("fill", "#7D6354").attr("font-size", "11px"))
      .call((ax) => ax.select(".domain").attr("stroke", "#D5C3B0"));

    g.append("text").attr("x", iw / 2).attr("y", ih + 28).attr("text-anchor", "middle")
      .attr("font-size", "11.5px").attr("fill", "#6E5445").text("甜度评分 (1.0 – 5.0)");
    g.append("text").attr("transform", "rotate(-90)").attr("x", -ih / 2).attr("y", -30)
      .attr("text-anchor", "middle").attr("font-size", "11.5px").attr("fill", "#6E5445").text("制作难度");

    // 2D Brush beneath points so points remain hoverable/clickable
    const brush = d3.brush()
      .extent([[0, 0], [iw, ih]])
      .on("end", (event) => {
        if (!event.selection || !event.sourceEvent) return;
        const [[px0, py0], [px1, py1]] = event.selection;
        const sMin = Math.max(1.0, Math.round(x.invert(px0) * 10) / 10);
        const sMax = Math.min(5.0, Math.round(x.invert(px1) * 10) / 10);
        const dMax = Math.min(5.0, Math.round(y.invert(py0) * 10) / 10);
        const dMin = Math.max(1.0, Math.round(y.invert(py1) * 10) / 10);
        if (sMax - sMin >= 0.2 && dMax - dMin >= 0.2) {
          window.DessertAppState.updateFilters({
            sweetness_min: sMin, sweetness_max: sMax,
            difficulty_min: dMin, difficulty_max: dMax,
          }, true);
        }
      });
    g.append("g").attr("class", "scatter-brush").call(brush);

    const pts = state.exploreData.desserts;
    g.selectAll("circle.scatter-pt")
      .data(pts, (d) => d.id)
      .enter()
      .append("circle")
      .attr("class", "scatter-pt")
      .attr("cx", (d) => x(Math.max(1.05, Math.min(5.0, d.sweetness + (d.scatter_jitter_x || 0)))))
      .attr("cy", (d) => y(Math.max(1.05, Math.min(5.0, d.difficulty + (d.scatter_jitter_y || 0)))))
      .attr("r", (d) => (d.dorm_friendly ? 5.6 : 4.5))
      .attr("fill", (d) => contColor.get(d.continent) || "#B84A39")
      .attr("fill-opacity", 0.85)
      .attr("stroke", (d) => (d.dorm_friendly ? "#3F6F5B" : "#FFFDF9"))
      .attr("stroke-width", (d) => (d.dorm_friendly ? 1.6 : 1.0))
      .style("cursor", "pointer")
      .on("mousemove", (event, d) => {
        window.DessertAppState.showTooltip(
          `<strong>${d.name_zh}</strong>（${d.country_zh}）<br/>甜度：<b>${d.sweetness}</b> · 难度：<b>${d.difficulty}</b><br/>${d.dorm_friendly ? "✅ 宿舍可复刻" : "🔥 需烤箱/油炸"}`,
          event,
        );
      })
      .on("mouseleave", () => window.DessertAppState.hideTooltip())
      .on("click", (_, d) => window.AppShell.openDessertModal(d.id));
  }

  function renderWordCloud(state) {
    const body = rootEl.querySelector("#dash-cloud-body");
    if (!body) return;
    const terms = state.exploreData.dashboard.word_cloud || [];
    rootEl.querySelectorAll("#dash-cloud-seg button").forEach((b) => b.classList.toggle("active", b.dataset.mode === state.wordCloudMode));

    if (!terms.length) {
      body.innerHTML = `<div style="display:flex;align-items:center;justify-content:center;height:100%;color:var(--ink-muted);">暂无高频词条</div>`;
      return;
    }

    const maxC = d3.max(terms, (t) => t.count) || 1;
    if (state.wordCloudMode === "cloud") {
      const fSize = d3.scaleSqrt().domain([1, maxC]).range([12.5, 27]);
      body.innerHTML = `<div class="word-cloud-box">
        ${terms.map((t) => `
          <button class="cloud-word-btn" data-type="${t.filter_type}" data-id="${t.filter_id}"
            style="font-size:${fSize(t.count).toFixed(1)}px; color:${t.color};"
            title="出现 ${t.count} 款甜品（点击筛选）">
            ${t.term}
          </button>
        `).join("")}
      </div>`;
    } else {
      const top12 = terms.slice(0, 12);
      body.innerHTML = `<div style="height:100%; overflow-y:auto; display:flex; flex-direction:column; gap:7px; padding:4px 6px;">
        ${top12.map((t) => {
          const pct = Math.round((t.count / maxC) * 100);
          return `
            <div style="display:grid; grid-template-columns:108px 1fr 44px; align-items:center; gap:8px; cursor:pointer;" class="js-term-row" data-type="${t.filter_type}" data-id="${t.filter_id}">
              <span style="font-size:12px; font-weight:600; color:var(--ink-primary); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${t.term}</span>
              <div style="height:12px; background:var(--bg-parchment); border-radius:999px; overflow:hidden;">
                <div style="width:${pct}%; height:100%; background:${t.color}; border-radius:999px;"></div>
              </div>
              <span class="tabular-nums" style="font-size:12px; color:var(--ink-secondary); text-align:right;">${t.count}</span>
            </div>
          `;
        }).join("")}
      </div>`;
    }

    body.querySelectorAll("[data-type]").forEach((el) => {
      el.addEventListener("click", () => {
        const field = el.dataset.type === "ingredient" ? "ingredients" : "flavors";
        window.DessertAppState.toggleFilterItem(field, el.dataset.id, true);
      });
    });
  }

  function renderInsights(state) {
    const box = rootEl.querySelector("#dash-insights-body");
    if (!box) return;
    const insights = state.exploreData.dashboard.insights || [];
    box.innerHTML = `<div class="insights-box">
      ${insights.map((txt) => `<div class="insight-item">${txt}</div>`).join("")}
    </div>`;
  }

  function renderTable(state) {
    const tbody = rootEl.querySelector("#dash-table-body");
    const title = rootEl.querySelector("#dash-table-title");
    if (!tbody) return;

    const list = [...state.exploreData.desserts].sort((a, b) => {
      const va = a[sortCol];
      const vb = b[sortCol];
      if (typeof va === "number" && typeof vb === "number") return sortAsc ? va - vb : vb - va;
      return sortAsc ? String(va).localeCompare(String(vb), "zh-CN") : String(vb).localeCompare(String(va), "zh-CN");
    });

    title.textContent = `筛选后甜品明细清单（共 ${list.length} 款）`;

    if (!list.length) {
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:26px; color:var(--ink-muted);">当前筛选条件无匹配甜品，可点击顶部重置全部条件</td></tr>`;
      return;
    }

    tbody.innerHTML = list.map((d) => {
      const flavHtml = d.flavors.slice(0, 3).map((fid) => {
        const fm = window.DessertAppState.getFlavorMeta(fid);
        return fm ? `<span class="flavor-tag" style="background:${fm.color}1C; color:${fm.color};">${fm.name_zh}</span>` : "";
      }).join(" ");
      const inComp = state.compareIds.includes(d.id);
      return `
        <tr>
          <td>
            <strong>${d.name_zh}</strong>
            <div style="font-size:11.5px; color:var(--ink-muted);">${d.name_en}</div>
          </td>
          <td>${d.country_zh}<div style="font-size:11px; color:var(--ink-muted);">${d.continent_zh}</div></td>
          <td>${flavHtml}</td>
          <td class="tabular-nums"><strong>${d.sweetness.toFixed(1)}</strong></td>
          <td class="tabular-nums"><strong>${d.difficulty.toFixed(1)}</strong></td>
          <td>
            <span class="badge ${d.dorm_friendly ? "badge-dorm" : "badge-oven"}">
              ${d.dorm_friendly ? "✅ 宿舍可做" : "🔥 需要烤箱/油炸"}
            </span>
            ${d.needs_fridge ? `<span class="badge badge-fridge">⚠️ 需冷藏</span>` : ""}
          </td>
          <td>
            <div style="display:flex; gap:6px;">
              <button class="small-btn js-tb-detail" data-did="${d.id}">详情</button>
              <button class="small-btn ${inComp ? "primary" : ""} js-tb-comp" data-did="${d.id}">${inComp ? "已加对比" : "对比"}</button>
            </div>
          </td>
        </tr>
      `;
    }).join("");

    tbody.querySelectorAll(".js-tb-detail").forEach((b) => b.addEventListener("click", () => window.AppShell.openDessertModal(b.dataset.did)));
    tbody.querySelectorAll(".js-tb-comp").forEach((b) => b.addEventListener("click", () => window.DessertAppState.toggleCompareId(b.dataset.did)));
  }

  function render(container, state) {
    ensureShell(container);
    if (!state.exploreData) return;
    syncControls(state);
    renderKpis(state);
    renderContinentBars(state);
    renderScatter(state);
    renderWordCloud(state);
    renderInsights(state);
    renderTable(state);
  }

  return { render };
})();
