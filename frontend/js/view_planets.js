/* Screen 4: Dessert Planet MDS Cluster (Top) + Dual-Dessert Side-by-Side Comparison & Embedded Intersection Mini-Network (Bottom) */
window.PlanetsView = (() => {
  let rootEl = null;

  function ensureShell(container) {
    if (rootEl) return;
    rootEl = container;
    container.innerHTML = `
      <div class="page-wrap planets-layout">
        <!-- Top Half: MDS Dessert Planet Cluster -->
        <section class="panel-card">
          <header class="panel-header">
            <div class="panel-title-group">
              <h2>甜品风味星球（MDS 风味保距星图）</h2>
              <p>每颗星球是一款甜品，星球间距反映风味配方 Jaccard 相似度，圆球大小映射甜度；点击任意两颗加入下方对比</p>
            </div>
            <div style="display:flex; flex-wrap:wrap; gap:8px; align-items:center;">
              <div class="segmented" id="planet-color-seg">
                <button data-color="dominant" class="active">着色：主导风味</button>
                <button data-color="continent">着色：所属大洲</button>
              </div>
              <button id="planet-btn-dorm" class="small-btn">✅ 只看宿舍可复刻</button>
            </div>
          </header>
          <div class="network-subbar">
            <div id="planet-legend-row" class="family-legend-row"></div>
            <div id="planet-preset-row" style="display:flex; flex-wrap:wrap; gap:6px; align-items:center;"></div>
          </div>
          <div class="planet-canvas-wrap">
            <svg id="planet-svg" style="width:100%; height:100%; display:block;"></svg>
          </div>
        </section>

        <!-- Bottom Half: Dual Dessert Comparison Panel -->
        <section class="panel-card" id="compare-panel-card"></section>
      </div>
    `;

    container.querySelectorAll("#planet-color-seg button").forEach((btn) => {
      btn.addEventListener("click", () => {
        window.DessertAppState.state.planetColorBy = btn.dataset.color;
        renderPlanets(window.DessertAppState.state);
      });
    });

    container.querySelector("#planet-btn-dorm").addEventListener("click", () => {
      const cur = window.DessertAppState.state.filters.dorm_friendly;
      window.DessertAppState.updateFilters({ dorm_friendly: cur === true ? null : true }, true);
    });
  }

  function renderPlanets(state) {
    if (!state.exploreData || !state.bootstrap) return;
    const colorBy = state.planetColorBy;
    rootEl.querySelectorAll("#planet-color-seg button").forEach((b) => b.classList.toggle("active", b.dataset.color === colorBy));
    rootEl.querySelector("#planet-btn-dorm").classList.toggle("active", state.filters.dorm_friendly === true);

    // Legend
    const legRow = rootEl.querySelector("#planet-legend-row");
    if (colorBy === "dominant") {
      legRow.innerHTML = state.bootstrap.flavor_families.map((fam) => `
        <span class="map-legend-item"><i class="legend-dot" style="background:${fam.color};"></i>${fam.name_zh}</span>
      `).join("");
    } else {
      legRow.innerHTML = state.bootstrap.continents.map((c) => `
        <span class="map-legend-item"><i class="legend-dot" style="background:${c.color};"></i>${c.name_zh}</span>
      `).join("");
    }

    // Preset quick-compare buttons
    const presetRow = rootEl.querySelector("#planet-preset-row");
    presetRow.innerHTML = `<span style="color:var(--ink-muted);">推荐对比：</span>` +
      state.bootstrap.recommended_pairs.map((p) => `
        <button class="small-btn js-preset-pair" data-a="${p.id_a}" data-b="${p.id_b}">${p.label.split("（")[0]}</button>
      `).join("");
    presetRow.querySelectorAll(".js-preset-pair").forEach((btn) => {
      btn.addEventListener("click", () => window.DessertAppState.setComparePair(btn.dataset.a, btn.dataset.b));
    });

    const svg = d3.select("#planet-svg");
    const box = svg.node()?.parentElement;
    if (!box) return;
    const w = box.clientWidth || 1100;
    const h = 410;
    svg.attr("viewBox", `0 0 ${w} ${h}`).selectAll("*").remove();

    const desserts = state.exploreData.desserts;
    const contColor = new Map(state.bootstrap.continents.map((c) => [c.id, c.color]));
    const x = d3.scaleLinear().domain([0, 1]).range([44, w - 44]);
    const y = d3.scaleLinear().domain([0, 1]).range([28, h - 28]);
    const rScale = d3.scaleSqrt().domain([1.0, 5.0]).range([5.5, 14.5]);

    const compIds = state.compareIds;
    const byId = new Map(desserts.map((d) => [d.id, d]));

    // Draw dashed golden link between A and B if both visible
    if (compIds.length === 2 && byId.has(compIds[0]) && byId.has(compIds[1])) {
      const a = byId.get(compIds[0]);
      const b = byId.get(compIds[1]);
      const ax = x(a.planet_x), ay = y(a.planet_y);
      const bx = x(b.planet_x), by = y(b.planet_y);
      const mx = (ax + bx) / 2;
      const my = (ay + by) / 2 - 36;
      svg.append("path")
        .attr("d", `M${ax},${ay} Q${mx},${my} ${bx},${by}`)
        .attr("fill", "none")
        .attr("stroke", "#C7933E")
        .attr("stroke-width", 2.4)
        .attr("stroke-dasharray", "6 4")
        .attr("opacity", 0.9);
    }

    const nodes = svg.selectAll("g.planet-node")
      .data(desserts, (d) => d.id)
      .enter()
      .append("g")
      .attr("class", "planet-node")
      .attr("transform", (d) => `translate(${x(d.planet_x)}, ${y(d.planet_y)})`)
      .style("cursor", "pointer")
      .on("mousemove", (event, d) => {
        const idx = compIds.indexOf(d.id);
        const slot = idx === 0 ? "（已选为甜品 A）" : (idx === 1 ? "（已选为甜品 B）" : "（点击加入对比）");
        window.DessertAppState.showTooltip(
          `<strong>${d.name_zh}</strong> ${slot}<br/>产地：${d.country_zh}（${d.continent_zh}）<br/>主导风味：<b>${d.dominant_flavor_zh}</b>（${d.dominant_family_zh}）<br/>甜度 ${d.sweetness} · 难度 ${d.difficulty} · ${d.dorm_friendly ? "✅ 宿舍可做" : "🔥 需烤箱/油炸"}`,
          event,
        );
      })
      .on("mouseleave", () => window.DessertAppState.hideTooltip())
      .on("click", (_, d) => {
        window.DessertAppState.setHighlightedDessert(d.id);
        window.DessertAppState.toggleCompareId(d.id);
      });

    nodes.append("circle")
      .attr("r", (d) => rScale(d.sweetness))
      .attr("fill", (d) => (colorBy === "dominant" ? d.dominant_color : (contColor.get(d.continent) || "#B84A39")))
      .attr("fill-opacity", (d) => {
        if (compIds.length && !compIds.includes(d.id)) return 0.72;
        return 0.94;
      })
      .attr("stroke", (d) => {
        if (compIds[0] === d.id) return "#B84A39";
        if (compIds[1] === d.id) return "#3F6F5B";
        return "#FFFDF9";
      })
      .attr("stroke-width", (d) => (compIds.includes(d.id) ? 3.2 : 1.3));

    // A / B crisp callout tags raised above neighboring nodes
    const selectedPlanets = nodes.filter((d) => compIds.includes(d.id));
    selectedPlanets.raise();
    selectedPlanets.append("text")
      .attr("dy", (d) => -rScale(d.sweetness) - 7)
      .attr("text-anchor", "middle")
      .attr("font-size", "12px")
      .attr("font-weight", "800")
      .attr("fill", (d) => (compIds[0] === d.id ? "#B84A39" : "#3F6F5B"))
      .style("paint-order", "stroke")
      .style("stroke", "#FFFDF9")
      .style("stroke-width", "4px")
      .style("stroke-linejoin", "round")
      .text((d) => `${compIds[0] === d.id ? "A" : "B"} · ${d.name_zh}`);
  }

  function renderMiniIntersectionNetwork(comp) {
    const svg = d3.select("#compare-mini-svg");
    const box = svg.node()?.parentElement;
    if (!box) return;
    const w = box.clientWidth || 320;
    const h = 230;
    svg.attr("viewBox", `0 0 ${w} ${h}`).selectAll("*").remove();

    const { nodes, edges } = comp.mini_network;
    if (!nodes.length) return;

    // Clean deterministic 3-column layout: Only A (left) | Shared (center) | Only B (right)
    const groups = {
      a: nodes.filter((n) => n.owner === "a"),
      both: nodes.filter((n) => n.owner === "both"),
      b: nodes.filter((n) => n.owner === "b"),
    };
    const colX = { a: w * 0.2, both: w * 0.5, b: w * 0.8 };
    const pos = new Map();

    Object.entries(groups).forEach(([owner, list]) => {
      const stepY = h / (list.length + 1);
      list.forEach((n, idx) => {
        pos.set(n.id, { x: colX[owner], y: stepY * (idx + 1) });
      });
    });

    // Subtle column headers
    svg.append("text").attr("x", colX.a).attr("y", 15).attr("text-anchor", "middle").attr("font-size", "10.5px").attr("fill", "#B84A39").text("仅 A 独有");
    svg.append("text").attr("x", colX.both).attr("y", 15).attr("text-anchor", "middle").attr("font-size", "10.5px").attr("font-weight", "700").attr("fill", "#9A6914").text("共同交集");
    svg.append("text").attr("x", colX.b).attr("y", 15).attr("text-anchor", "middle").attr("font-size", "10.5px").attr("fill", "#3F6F5B").text("仅 B 独有");

    svg.selectAll("line.mini-edge")
      .data(edges)
      .enter()
      .append("line")
      .attr("x1", (e) => pos.get(e.source).x)
      .attr("y1", (e) => pos.get(e.source).y)
      .attr("x2", (e) => pos.get(e.target).x)
      .attr("y2", (e) => pos.get(e.target).y)
      .attr("stroke", (e) => (e.shared_by === "both" ? "#C7933E" : (e.shared_by === "a" ? "#D98E82" : "#8BB3A1")))
      .attr("stroke-width", (e) => (e.shared_by === "both" ? 3.8 : 1.5))
      .attr("stroke-opacity", (e) => (e.shared_by === "both" ? 0.95 : 0.45));

    const nodeG = svg.selectAll("g.mini-node")
      .data(nodes)
      .enter()
      .append("g")
      .attr("transform", (n) => `translate(${pos.get(n.id).x}, ${pos.get(n.id).y})`);

    nodeG.append("circle")
      .attr("r", (n) => (n.owner === "both" ? 13 : 10))
      .attr("fill", (n) => n.color)
      .attr("stroke", (n) => (n.owner === "both" ? "#C7933E" : "#FFFDF9"))
      .attr("stroke-width", (n) => (n.owner === "both" ? 3 : 1.5));

    nodeG.append("text")
      .attr("dy", (n) => (n.owner === "both" ? 24 : 21))
      .attr("text-anchor", "middle")
      .attr("font-size", "11px")
      .attr("font-weight", (n) => (n.owner === "both" ? "700" : "500"))
      .attr("fill", "#3A251B")
      .style("paint-order", "stroke")
      .style("stroke", "#FFFDF9")
      .style("stroke-width", "3.5px")
      .text((n) => n.name_zh);
  }

  function renderComparePanel(state) {
    const card = rootEl.querySelector("#compare-panel-card");
    if (!card) return;

    if (state.compareIds.length < 2 || !state.compareData) {
      const pickedOne = state.compareIds.length === 1 && state.exploreData
        ? state.exploreData.desserts.find((d) => d.id === state.compareIds[0])
        : null;
      card.innerHTML = `
        <header class="panel-header">
          <div class="panel-title-group">
            <h3>双甜品对照分析面板</h3>
            <p>请在上方甜品星球中任意点击选择 2 款甜品，或使用右上快捷推荐组即刻展开对照</p>
          </div>
          ${pickedOne ? `<button id="btn-clear-one-comp" class="small-btn">取消已选「${pickedOne.name_zh}」</button>` : ""}
        </header>
        <div class="compare-empty">
          ${pickedOne
            ? `<p>已选中甜品 A：<strong>${pickedOne.name_zh}</strong>（${pickedOne.country_zh}）。请再点击上方另一颗甜品星球作为甜品 B。</p>`
            : `<p>尚未选满两款甜品。您可以直接在上方星图点击两颗星球，或点此一键载入经典对比：</p>
               <div style="display:flex; justify-content:center; gap:10px; flex-wrap:wrap; margin-top:10px;">
                 ${(state.bootstrap?.recommended_pairs || []).map((p) => `
                   <button class="small-btn primary js-empty-preset" data-a="${p.id_a}" data-b="${p.id_b}">${p.label}</button>
                 `).join("")}
               </div>`
          }
        </div>
      `;
      card.querySelector("#btn-clear-one-comp")?.addEventListener("click", () => window.DessertAppState.clearCompare());
      card.querySelectorAll(".js-empty-preset").forEach((b) => {
        b.addEventListener("click", () => window.DessertAppState.setComparePair(b.dataset.a, b.dataset.b));
      });
      return;
    }

    const comp = state.compareData;
    const { a, b } = comp;
    const sharedFlavSet = new Set(comp.shared_flavors.map((f) => f.id));
    const sharedIngSet = new Set(comp.shared_ingredients);

    const renderFlavorChips = (d) => d.flavors.map((fid) => {
      const fm = window.DessertAppState.getFlavorMeta(fid);
      if (!fm) return "";
      const isShared = sharedFlavSet.has(fid);
      return `<span class="flavor-tag" style="background:${fm.color}1C; color:${fm.color}; ${isShared ? "border:1.5px solid #C7933E; font-weight:700;" : ""}">
        ${isShared ? "★ " : ""}${fm.name_zh}
      </span>`;
    }).join(" ");

    const renderIngChips = (d) => d.ingredients.slice(0, 10).map((ing) => {
      const isShared = sharedIngSet.has(ing.name_zh);
      return `<span class="badge" style="margin:2px; ${isShared ? "background:#FBF4E4; border:1px solid #C7933E; color:#7E4E0D;" : "background:var(--bg-parchment);"}">${ing.name_zh}</span>`;
    }).join("");

    card.innerHTML = `
      <header class="panel-header">
        <div class="panel-title-group">
          <h3>双甜品对照分析面板 · ${a.name_zh} vs ${b.name_zh}</h3>
          <p>风味相似度 Jaccard = <strong>${comp.jaccard_similarity.toFixed(2)}</strong> · 共同风味 ${comp.shared_flavors.length} 项（已在左侧与右图同步金边高亮）</p>
        </div>
        <div style="display:flex; flex-wrap:wrap; gap:6px;">
          <button id="btn-swap-a" class="small-btn">更换甜品 A</button>
          <button id="btn-swap-b" class="small-btn">更换甜品 B</button>
          <button id="btn-goto-net" class="small-btn active">在主网络看风味交集</button>
          <button id="btn-exit-comp" class="small-btn">退出对比</button>
        </div>
      </header>
      <div class="compare-split">
        <div>
          <table class="compare-table">
            <thead>
              <tr>
                <th>对比维度</th>
                <th style="color:#B84A39;">甜品 A · ${a.name_zh}</th>
                <th style="color:#3F6F5B;">甜品 B · ${b.name_zh}</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td class="row-label">产地 & 所属大洲</td>
                <td><strong>${a.country_zh}</strong> · ${a.continent_zh}</td>
                <td><strong>${b.country_zh}</strong> · ${b.continent_zh}</td>
              </tr>
              <tr>
                <td class="row-label">包含风味</td>
                <td>${renderFlavorChips(a)}</td>
                <td>${renderFlavorChips(b)}</td>
              </tr>
              <tr>
                <td class="row-label">甜度分数 (1–5)</td>
                <td class="tabular-nums"><strong>${a.sweetness.toFixed(1)} 分</strong></td>
                <td class="tabular-nums"><strong>${b.sweetness.toFixed(1)} 分</strong></td>
              </tr>
              <tr>
                <td class="row-label">制作难度 (1–5)</td>
                <td class="tabular-nums"><strong>${a.difficulty.toFixed(1)} 分</strong></td>
                <td class="tabular-nums"><strong>${b.difficulty.toFixed(1)} 分</strong></td>
              </tr>
              <tr>
                <td class="row-label">所需工具与宿舍可用性</td>
                <td>
                  <span class="badge ${a.dorm_friendly ? "badge-dorm" : "badge-oven"}">${a.dorm_friendly ? "✅ 宿舍可做" : "🔥 需烤箱/油炸"}</span>
                  <div style="margin-top:4px; font-size:12px; color:var(--ink-secondary);">${a.tools_zh.join("、")}</div>
                </td>
                <td>
                  <span class="badge ${b.dorm_friendly ? "badge-dorm" : "badge-oven"}">${b.dorm_friendly ? "✅ 宿舍可做" : "🔥 需烤箱/油炸"}</span>
                  <div style="margin-top:4px; font-size:12px; color:var(--ink-secondary);">${b.tools_zh.join("、")}</div>
                </td>
              </tr>
              <tr>
                <td class="row-label">主要原料清单</td>
                <td>${renderIngChips(a)}</td>
                <td>${renderIngChips(b)}</td>
              </tr>
              <tr>
                <td class="row-label">简易制作步骤</td>
                <td><ol style="margin:0; padding-left:16px; font-size:12px;">${a.dorm_steps_zh.map((s) => `<li>${s}</li>`).join("")}</ol></td>
                <td><ol style="margin:0; padding-left:16px; font-size:12px;">${b.dorm_steps_zh.map((s) => `<li>${s}</li>`).join("")}</ol></td>
              </tr>
            </tbody>
          </table>
        </div>

        <aside class="compare-mini-net-card">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <h4>风味交集与连线子图</h4>
            <span class="badge badge-fridge tabular-nums">Jaccard ${comp.jaccard_similarity.toFixed(2)}</span>
          </div>
          <div style="width:100%; height:230px; background:var(--bg-card); border:1px solid var(--border-biscuit); border-radius:12px;">
            <svg id="compare-mini-svg" style="width:100%; height:100%; display:block;"></svg>
          </div>
          <div class="compare-advice">
            <strong>复刻对比结论：</strong><br/>${comp.recommendation_zh}
          </div>
        </aside>
      </div>
    `;

    card.querySelector("#btn-swap-a").addEventListener("click", () => {
      window.DessertAppState.state.compareIds = [b.id];
      window.DessertAppState.state.compareData = null;
      window.DessertAppState.notify("compare");
    });
    card.querySelector("#btn-swap-b").addEventListener("click", () => {
      window.DessertAppState.state.compareIds = [a.id];
      window.DessertAppState.state.compareData = null;
      window.DessertAppState.notify("compare");
    });
    card.querySelector("#btn-goto-net").addEventListener("click", () => {
      window.DessertAppState.setNetworkOptions({ networkLevel: "flavor" });
      window.DessertAppState.setView("explore");
    });
    card.querySelector("#btn-exit-comp").addEventListener("click", () => window.DessertAppState.clearCompare());

    renderMiniIntersectionNetwork(comp);
  }

  function render(container, state) {
    ensureShell(container);
    renderPlanets(state);
    renderComparePanel(state);
  }

  return { render };
})();
