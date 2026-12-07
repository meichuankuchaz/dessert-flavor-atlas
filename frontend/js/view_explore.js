/* Screen 2: World Dessert Map (62%) x Flavor/Ingredient Co-occurrence Network (38%) */
window.ExploreView = (() => {
  let rootEl = null;
  let mapZoomBehavior = null;
  let mapSvgSel = null;
  let mapProj = null;
  let mapPath = null;
  let networkSim = null;
  let lastNetworkSig = "";

  const CONTINENT_BASE_TINT = {
    Europe: "#EDD6CB",
    "North America": "#EFE0C5",
    "South America": "#DFEAD0",
    Asia: "#D4E8DF",
    Africa: "#EAD6E2",
    Oceania: "#D5E4EB",
  };

  function ensureShell(container) {
    if (rootEl) return;
    rootEl = container;
    container.innerHTML = `
      <div class="page-wrap">
        <div class="explore-grid">
          <!-- Left: World Map (62%) -->
          <section class="panel-card">
            <header class="panel-header">
              <div class="panel-title-group">
                <h2>世界甜品风味地图</h2>
                <p id="map-subtitle">点击国家查看代表甜品；圆点面积代表符合当前条件的甜品数量</p>
              </div>
              <div style="display:flex; gap:8px; align-items:center;">
                <input id="explore-search" class="text-input" type="search" placeholder="搜索甜品、国家或食材..." style="width:195px;" />
                <button id="btn-map-reset" class="small-btn">重置视角</button>
              </div>
            </header>
            <div class="map-body">
              <div class="map-legend">
                <span class="map-legend-item"><i class="legend-dot" style="background:#D96B78;"></i>点亮有甜品地区</span>
                <span class="map-legend-item"><i class="legend-dot" style="background:#B84A39;"></i>当前选中地区</span>
                <span class="map-legend-item" style="color:var(--ink-muted);">滚轮缩放 · 拖拽平移</span>
              </div>
              <div style="position:absolute; left:18px; bottom:56px; pointer-events:none; opacity:0.65; z-index:4;">
                ${window.DessertIllustrations.compassWatermark()}
              </div>
              <svg id="explore-map-svg" class="map-svg"></svg>
              <div class="map-zoom-controls">
                <button id="btn-zoom-in" title="放大">+</button>
                <button id="btn-zoom-out" title="缩小">−</button>
                <button id="btn-zoom-fit" title="还原">⌖</button>
              </div>
              <div id="country-float-card" class="country-float-card hidden"></div>
            </div>
          </section>

          <!-- Right: Co-occurrence Network (38%) -->
          <section class="panel-card">
            <header class="panel-header">
              <div class="panel-title-group">
                <h2 id="net-title">风味关联网络图</h2>
                <p id="net-subtitle">气泡大小映射出现频次，连线映射搭配强度</p>
              </div>
              <div style="display:flex; flex-direction:column; gap:5px; align-items:flex-end;">
                <div class="segmented" id="net-level-seg">
                  <button data-level="flavor" class="active">风味 (12类)</button>
                  <button data-level="ingredient">食材 (16种)</button>
                </div>
                <div class="segmented" id="net-metric-seg">
                  <button data-metric="lift" class="active">关联强度 Lift</button>
                  <button data-metric="raw">原始共现 Raw</button>
                </div>
              </div>
            </header>
            <div class="network-body">
              <div id="net-compare-banner" class="network-banner hidden"></div>
              <div class="network-subbar">
                <div class="family-legend-row">
                  <span class="map-legend-item"><i class="legend-dot" style="background:var(--family-fruit);"></i>果香系</span>
                  <span class="map-legend-item"><i class="legend-dot" style="background:var(--family-dairy);"></i>奶香焦糖系</span>
                  <span class="map-legend-item"><i class="legend-dot" style="background:var(--family-spice);"></i>香料可可坚果系</span>
                </div>
                <div id="flavor-mode-wrap" class="hidden" style="display:flex; align-items:center; gap:4px;">
                  <span>多选：</span>
                  <div class="segmented" id="flavor-mode-seg">
                    <button data-mode="and" class="active">交集 AND</button>
                    <button data-mode="or">并集 OR</button>
                  </div>
                </div>
              </div>
              <div class="network-svg-wrap">
                <svg id="explore-network-svg" class="network-svg"></svg>
              </div>
            </div>
          </section>
        </div>
      </div>
    `;

    // Bind controls
    const searchInput = container.querySelector("#explore-search");
    searchInput.addEventListener("input", (e) => {
      window.DessertAppState.updateFilters({ search: e.target.value });
    });

    container.querySelector("#btn-map-reset").addEventListener("click", resetMapZoom);
    container.querySelector("#btn-zoom-fit").addEventListener("click", resetMapZoom);
    container.querySelector("#btn-zoom-in").addEventListener("click", () => {
      if (mapSvgSel && mapZoomBehavior) mapSvgSel.transition().duration(260).call(mapZoomBehavior.scaleBy, 1.45);
    });
    container.querySelector("#btn-zoom-out").addEventListener("click", () => {
      if (mapSvgSel && mapZoomBehavior) mapSvgSel.transition().duration(260).call(mapZoomBehavior.scaleBy, 0.7);
    });

    container.querySelectorAll("#net-level-seg button").forEach((btn) => {
      btn.addEventListener("click", () => {
        window.DessertAppState.setNetworkOptions({ networkLevel: btn.dataset.level });
      });
    });

    container.querySelectorAll("#net-metric-seg button").forEach((btn) => {
      btn.addEventListener("click", () => {
        window.DessertAppState.setNetworkOptions({ networkMetric: btn.dataset.metric });
      });
    });

    container.querySelectorAll("#flavor-mode-seg button").forEach((btn) => {
      btn.addEventListener("click", () => {
        window.DessertAppState.updateFilters({ flavor_mode: btn.dataset.mode }, true);
      });
    });
  }

  function resetMapZoom() {
    if (mapSvgSel && mapZoomBehavior) {
      mapSvgSel.transition().duration(360).call(mapZoomBehavior.transform, d3.zoomIdentity);
    }
  }

  function drawMap(state) {
    const svg = d3.select("#explore-map-svg");
    const wrap = svg.node()?.parentElement;
    if (!wrap || !state.worldMap || !state.exploreData) return;

    const width = wrap.clientWidth || 780;
    const height = wrap.clientHeight || 600;
    svg.attr("viewBox", `0 0 ${width} ${height}`);

    if (!mapSvgSel) {
      mapSvgSel = svg;
      const gRoot = svg.append("g").attr("class", "map-root");
      gRoot.append("g").attr("class", "land-layer");
      gRoot.append("g").attr("class", "marker-layer");

      mapZoomBehavior = d3.zoom()
        .scaleExtent([1, 7])
        .on("zoom", (event) => {
          gRoot.attr("transform", event.transform);
          const k = event.transform.k;
          gRoot.selectAll(".country-path").attr("stroke-width", 0.75 / Math.sqrt(k));
          gRoot.selectAll(".marker-circle").attr("stroke-width", 1.8 / Math.sqrt(k));
        });
      svg.call(mapZoomBehavior);
    }

    const countriesGeo = topojson.feature(state.worldMap, state.worldMap.objects.countries).features
      .filter((f) => String(f.id) !== "010"); // Exclude Antarctica

    mapProj = d3.geoNaturalEarth1().fitExtent([[26, 44], [width - 26, height - 24]], {
      type: "FeatureCollection",
      features: countriesGeo,
    });
    mapPath = d3.geoPath(mapProj);

    const activeByIso = new Map();
    const activeByCountryEn = new Map();
    state.exploreData.map_countries.forEach((c) => {
      activeByIso.set(String(c.country_iso), c);
      activeByCountryEn.set(c.country_en, c);
    });

    const centroidByIso = new Map();
    countriesGeo.forEach((f) => {
      const c = mapPath.centroid(f);
      if (Number.isFinite(c[0]) && Number.isFinite(c[1])) {
        centroidByIso.set(String(f.id), c);
      }
    });

    const selectedSet = new Set(state.filters.countries);
    const gRoot = svg.select(".map-root");

    // 1. Country polygons
    const paths = gRoot.select(".land-layer")
      .selectAll("path.country-path")
      .data(countriesGeo, (d) => d.id || d.properties?.name);

    paths.join("path")
      .attr("class", "country-path")
      .attr("d", mapPath)
      .attr("fill", (d) => {
        const info = activeByIso.get(String(d.id));
        if (!info) return "#EFE7DC";
        if (selectedSet.has(info.country_en)) return "#E5A093";
        return CONTINENT_BASE_TINT[info.continent] || "#EBD6CB";
      })
      .attr("stroke", (d) => {
        const info = activeByIso.get(String(d.id));
        if (info && selectedSet.has(info.country_en)) return "#B84A39";
        return "#D5C3B0";
      })
      .attr("stroke-width", (d) => {
        const info = activeByIso.get(String(d.id));
        return info && selectedSet.has(info.country_en) ? 1.6 : 0.75;
      })
      .style("cursor", (d) => (activeByIso.has(String(d.id)) ? "pointer" : "default"))
      .on("mousemove", (event, d) => {
        const info = activeByIso.get(String(d.id));
        if (!info) return;
        window.DessertAppState.showTooltip(
          `<strong>${info.country_zh}</strong>（${info.continent_zh}）<br/>符合条件：<b>${info.count}</b> 道甜品 · 宿舍可做 ${info.dorm_friendly_count} 道`,
          event,
        );
      })
      .on("mouseleave", () => window.DessertAppState.hideTooltip())
      .on("click", (_, d) => {
        const info = activeByIso.get(String(d.id));
        if (!info) return;
        selectCountryFromMap(info.country_en);
      });

    // 2. Proportional Dessert Count Markers (including micro-islands via fallback coords)
    const maxCnt = d3.max(state.exploreData.map_countries, (c) => c.count) || 1;
    const rScale = d3.scaleSqrt().domain([1, maxCnt]).range([5.5, 16]);

    const markerData = state.exploreData.map_countries.map((c) => {
      const polyCenter = c.has_polygon ? centroidByIso.get(String(c.country_iso)) : null;
      const pt = polyCenter || mapProj(c.coords);
      return { ...c, px: pt ? pt[0] : -100, py: pt ? pt[1] : -100 };
    }).filter((d) => d.px > 0);

    const markers = gRoot.select(".marker-layer")
      .selectAll("g.map-marker")
      .data(markerData, (d) => d.country_en);

    const enterM = markers.enter().append("g").attr("class", "map-marker");
    enterM.append("circle").attr("class", "marker-circle");
    enterM.append("text").attr("class", "marker-count");

    const mergedM = enterM.merge(markers)
      .attr("transform", (d) => `translate(${d.px}, ${d.py})`)
      .style("cursor", "pointer")
      .on("mousemove", (event, d) => {
        window.DessertAppState.showTooltip(
          `<strong>${d.country_zh}</strong>（${d.country_en}）<br/>收录 <b>${d.count}</b> 道甜品（点击查看详情清单）`,
          event,
        );
      })
      .on("mouseleave", () => window.DessertAppState.hideTooltip())
      .on("click", (_, d) => selectCountryFromMap(d.country_en));

    mergedM.select("circle.marker-circle")
      .transition().duration(250)
      .attr("r", (d) => rScale(d.count))
      .attr("fill", (d) => (selectedSet.has(d.country_en) ? "#B84A39" : "#D4943A"))
      .attr("fill-opacity", (d) => (selectedSet.has(d.country_en) ? 0.94 : 0.85))
      .attr("stroke", "#FFFDF9")
      .attr("stroke-width", 1.8);

    mergedM.select("text.marker-count")
      .attr("text-anchor", "middle")
      .attr("dy", "0.36em")
      .attr("fill", "#FFFDF9")
      .attr("font-size", (d) => (d.count >= 10 ? "10.5px" : "9.5px"))
      .attr("font-weight", "700")
      .style("pointer-events", "none")
      .text((d) => d.count);

    markers.exit().remove();

    // Update subtitle
    const sub = document.getElementById("map-subtitle");
    if (sub) {
      sub.textContent = `当前点亮 ${state.exploreData.map_countries.length} 个国家/地区 · 共 ${state.exploreData.filtered_count} / ${state.exploreData.total_count} 道甜品`;
    }

    renderCountryFloatCard(state, activeByCountryEn);
  }

  function selectCountryFromMap(countryEn) {
    const st = window.DessertAppState.state;
    const isAlready = st.filters.countries.length === 1 && st.filters.countries[0] === countryEn;
    if (isAlready) {
      st.selectedCountryOnCard = null;
      window.DessertAppState.updateFilters({ countries: [] }, true);
    } else {
      st.selectedCountryOnCard = countryEn;
      window.DessertAppState.updateFilters({ countries: [countryEn] }, true);
    }
  }

  function renderCountryFloatCard(state, activeByCountryEn) {
    const card = document.getElementById("country-float-card");
    if (!card) return;
    const targetCountry = state.selectedCountryOnCard || (state.filters.countries.length === 1 ? state.filters.countries[0] : null);
    if (!targetCountry || !activeByCountryEn.has(targetCountry)) {
      card.classList.add("hidden");
      card.innerHTML = "";
      return;
    }

    const cInfo = activeByCountryEn.get(targetCountry);
    card.classList.remove("hidden");
    card.innerHTML = `
      <div class="country-float-head">
        <div>
          <h3>${cInfo.country_zh} · 代表甜品</h3>
          <small>${cInfo.continent_zh} · 符合条件 ${cInfo.count} 道（点击甜品高亮右侧风味）</small>
        </div>
        <button id="btn-close-country-card" class="small-btn" title="关闭并取消国家筛选">×</button>
      </div>
      <div class="country-float-list">
        ${cInfo.top_desserts.map((d) => {
          const isHl = state.highlightedDessertId === d.id;
          const inComp = state.compareIds.includes(d.id);
          return `
            <div class="mini-dessert-item ${isHl ? "active" : ""}" data-did="${d.id}">
              <div class="mini-dessert-top">
                <strong>${d.name_zh}</strong>
                <span class="badge ${d.dorm_friendly ? "badge-dorm" : "badge-oven"}">${d.dorm_friendly ? "✅ 宿舍可做" : "需烤箱/油炸"}</span>
              </div>
              <div class="mini-dessert-meta tabular-nums">
                <span>甜度 ${d.sweetness} · 难度 ${d.difficulty}</span>
                <span>${d.flavors.length} 种风味</span>
              </div>
              <div class="mini-dessert-actions">
                <button class="small-btn js-open-detail" data-did="${d.id}">详情证据</button>
                <button class="small-btn ${inComp ? "primary" : ""} js-toggle-comp" data-did="${d.id}">
                  ${inComp ? "已加对比 ✓" : "+ 加入对比"}
                </button>
              </div>
            </div>
          `;
        }).join("")}
      </div>
    `;

    card.querySelector("#btn-close-country-card").addEventListener("click", () => {
      state.selectedCountryOnCard = null;
      window.DessertAppState.updateFilters({ countries: [] }, true);
    });

    card.querySelectorAll(".mini-dessert-item").forEach((el) => {
      el.addEventListener("click", (e) => {
        if (e.target.closest("button")) return;
        window.DessertAppState.setHighlightedDessert(el.dataset.did);
      });
    });

    card.querySelectorAll(".js-open-detail").forEach((btn) => {
      btn.addEventListener("click", () => window.AppShell.openDessertModal(btn.dataset.did));
    });

    card.querySelectorAll(".js-toggle-comp").forEach((btn) => {
      btn.addEventListener("click", () => window.DessertAppState.toggleCompareId(btn.dataset.did));
    });
  }

  function drawNetwork(state) {
    const svg = d3.select("#explore-network-svg");
    const wrap = svg.node()?.parentElement;
    if (!wrap || !state.exploreData) return;

    const net = state.exploreData.flavor_network;
    const width = wrap.clientWidth || 460;
    const height = wrap.clientHeight || 520;
    svg.attr("viewBox", `0 0 ${width} ${height}`);

    // Update toggle buttons UI
    document.querySelectorAll("#net-level-seg button").forEach((b) => b.classList.toggle("active", b.dataset.level === state.networkLevel));
    document.querySelectorAll("#net-metric-seg button").forEach((b) => b.classList.toggle("active", b.dataset.metric === state.networkMetric));

    const netTitle = document.getElementById("net-title");
    const netSub = document.getElementById("net-subtitle");
    if (netTitle && netSub) {
      netTitle.textContent = state.networkLevel === "ingredient" ? "核心食材共现网络图" : "风味关联网络图";
      netSub.textContent = state.networkMetric === "lift"
        ? "边粗细 = Lift 提升度（过滤背景假象，凸显真实风味互补）"
        : "边粗细 = 原始共现次数（可观察高频基底原料聚集效应）";
    }

    const activeSelection = state.networkLevel === "ingredient" ? state.filters.ingredients : state.filters.flavors;
    const modeWrap = document.getElementById("flavor-mode-wrap");
    if (modeWrap) {
      modeWrap.classList.toggle("hidden", state.networkLevel !== "flavor" || activeSelection.length < 2);
      document.querySelectorAll("#flavor-mode-seg button").forEach((b) => b.classList.toggle("active", b.dataset.mode === state.filters.flavor_mode));
    }

    // Compare banner in network
    const compBanner = document.getElementById("net-compare-banner");
    const comp = state.compareData;
    if (compBanner) {
      if (comp && state.networkLevel === "flavor") {
        compBanner.classList.remove("hidden");
        compBanner.innerHTML = `
          <span>对比中：<strong>${comp.a.name_zh}</strong> × <strong>${comp.b.name_zh}</strong>（共同风味金边加粗）</span>
          <button id="btn-jump-planets-comp" class="small-btn">看对比表 →</button>
        `;
        compBanner.querySelector("#btn-jump-planets-comp").addEventListener("click", () => {
          window.DessertAppState.setView("planets");
        });
      } else {
        compBanner.classList.add("hidden");
      }
    }

    // Active highlight sets from highlighted dessert or compare pair
    const hlDessert = state.highlightedDessertId
      ? state.exploreData.desserts.find((d) => d.id === state.highlightedDessertId) || null
      : null;

    const hlFlavorSet = new Set();
    if (hlDessert) {
      const list = state.networkLevel === "ingredient"
        ? (hlDessert.canonical_ingredients || [])
        : (hlDessert.flavors || []);
      list.forEach((x) => hlFlavorSet.add(x));
    }

    const sharedFlavorSet = new Set((comp && state.networkLevel === "flavor") ? comp.shared_flavors.map((x) => x.id) : []);
    const sharedEdgeKeys = new Set(
      (comp && state.networkLevel === "flavor")
        ? comp.shared_edges.map(([u, v]) => [u, v].sort().join("|"))
        : [],
    );

    const nodes = net.nodes.map((n) => ({ ...n }));
    const nodeMap = new Map(nodes.map((n) => [n.id, n]));
    const edges = net.edges.map((e) => ({ ...e, key: [e.source, e.target].sort().join("|") }));

    const maxCnt = d3.max(nodes, (n) => n.active_count) || 1;
    const rScale = d3.scaleSqrt().domain([0, maxCnt]).range([10, 26]);

    const metricKey = state.networkMetric === "raw" ? "raw_count" : "lift";
    const maxEdgeVal = d3.max(edges, (e) => e[metricKey]) || 1;

    // Only rebuild force simulation coordinates when network level or node count changes dramatically
    const sig = `${state.networkLevel}:${nodes.map((n) => n.id).join(",")}`;
    const prevPositions = new Map();
    svg.selectAll("g.net-node").each(function (d) {
      if (d && Number.isFinite(d.x)) prevPositions.set(d.id, { x: d.x, y: d.y });
    });

    if (sig === lastNetworkSig && prevPositions.size === nodes.length) {
      nodes.forEach((n) => {
        const p = prevPositions.get(n.id);
        if (p) { n.x = p.x; n.y = p.y; }
      });
    } else {
      // Deterministic pleasant initial circle layout by flavor family so nodes never tangle
      const familyAngle = { fruit: -Math.PI * 0.6, dairy_sweet: Math.PI * 0.1, spice_cocoa_nut: Math.PI * 0.8 };
      nodes.forEach((n, idx) => {
        const baseA = familyAngle[n.family] || 0;
        const angle = baseA + (idx * 0.55);
        const rad = Math.min(width, height) * 0.28;
        n.x = width / 2 + Math.cos(angle) * rad;
        n.y = height / 2 + Math.sin(angle) * rad;
      });
    }
    lastNetworkSig = sig;

    svg.selectAll("*").remove();
    const gLinks = svg.append("g").attr("class", "net-links");
    const gNodes = svg.append("g").attr("class", "net-nodes");

    const linkSel = gLinks.selectAll("line.net-edge")
      .data(edges, (d) => d.key)
      .enter()
      .append("line")
      .attr("class", "net-edge")
      .attr("stroke", (d) => {
        if (sharedEdgeKeys.has(d.key)) return "#C7933E";
        if (state.networkMetric === "lift" && d.lift >= 1.25) return "#8F6A52";
        return "#CBB8A6";
      })
      .attr("stroke-width", (d) => {
        if (sharedEdgeKeys.has(d.key)) return 4.6;
        if (state.networkMetric === "raw") return 1 + (d.raw_count / maxEdgeVal) * 5.2;
        return d.lift < 1.02 ? 0.9 : 1.3 + ((d.lift - 0.9) / Math.max(maxEdgeVal - 0.9, 0.5)) * 4.2;
      })
      .attr("stroke-opacity", (d) => {
        if (sharedEdgeKeys.has(d.key)) return 0.95;
        if (state.networkMetric === "lift" && d.lift < 1.05) return 0.22;
        return 0.45 + 0.4 * (d[metricKey] / maxEdgeVal);
      });

    const nodeSel = gNodes.selectAll("g.net-node")
      .data(nodes, (d) => d.id)
      .enter()
      .append("g")
      .attr("class", "net-node")
      .style("cursor", "pointer");

    // Pulse ring for highlighted dessert or shared compare flavors
    nodeSel.filter((d) => hlFlavorSet.has(d.id) || sharedFlavorSet.has(d.id))
      .append("circle")
      .attr("class", "pulse-ring")
      .attr("r", (d) => rScale(d.active_count) + 5)
      .attr("fill", "none")
      .attr("stroke", (d) => (sharedFlavorSet.has(d.id) ? "#C7933E" : "#B84A39"))
      .attr("stroke-width", 2.4);

    nodeSel.append("circle")
      .attr("class", "node-bubble")
      .attr("r", (d) => (d.active_count > 0 ? rScale(d.active_count) : 8))
      .attr("fill", (d) => d.color)
      .attr("fill-opacity", (d) => {
        if (d.active_count === 0) return 0.18;
        if (hlFlavorSet.size > 0 && !hlFlavorSet.has(d.id)) return 0.35;
        return 0.92;
      })
      .attr("stroke", (d) => {
        if (activeSelection.includes(d.id)) return "#3A251B";
        if (sharedFlavorSet.has(d.id)) return "#C7933E";
        if (hlFlavorSet.has(d.id)) return "#B84A39";
        return "#FFFDF9";
      })
      .attr("stroke-width", (d) => (activeSelection.includes(d.id) || sharedFlavorSet.has(d.id) || hlFlavorSet.has(d.id) ? 3 : 1.8));

    nodeSel.append("text")
      .attr("text-anchor", "middle")
      .attr("dy", (d) => (d.active_count > 0 ? rScale(d.active_count) + 14 : 21))
      .attr("font-size", "11.5px")
      .attr("font-weight", (d) => (activeSelection.includes(d.id) ? "700" : "600"))
      .attr("fill", (d) => (d.active_count === 0 ? "#A89485" : "#3A251B"))
      .style("paint-order", "stroke")
      .style("stroke", "#FFFDF9")
      .style("stroke-width", "3.8px")
      .style("stroke-linejoin", "round")
      .style("pointer-events", "none")
      .text((d) => `${d.name_zh} (${d.active_count})`);

    // Interactions
    nodeSel
      .on("mousemove", (event, d) => {
        const partners = (d.top_partners || (state.networkMetric === "raw" ? d.top_partners_raw : d.top_partners_lift) || []);
        const pHtml = partners.length
          ? partners.map((p) => `${p.name_zh}（共现 ${p.raw_count} · Lift ${p.lift}）`).join("<br/>")
          : "当前子集暂无强共现搭配";
        window.DessertAppState.showTooltip(
          `<strong>${d.name_zh}</strong> · ${d.family_zh}<br/>出现甜品：<b>${d.active_count}</b> 道（全局 ${d.global_count}）<br/><span style="color:#F5D49B;">最常搭配：</span><br/>${pHtml}<br/><small style="opacity:0.8;">点击筛选甜品 · 拖拽调整位置</small>`,
          event,
        );
      })
      .on("mouseleave", () => window.DessertAppState.hideTooltip())
      .on("click", (event, d) => {
        if (event.defaultPrevented) return;
        const field = state.networkLevel === "ingredient" ? "ingredients" : "flavors";
        window.DessertAppState.toggleFilterItem(field, d.id, true);
      });

    // Force simulation
    if (networkSim) networkSim.stop();
    const simEdges = edges.map((e) => ({
      source: e.source,
      target: e.target,
      weight: state.networkMetric === "raw" ? e.raw_count / maxEdgeVal : Math.min(e.lift / 2.2, 1.0),
    }));

    networkSim = d3.forceSimulation(nodes)
      .force("link", d3.forceLink(simEdges).id((d) => d.id).distance((e) => 168 - e.weight * 44).strength((e) => 0.12 + e.weight * 0.16))
      .force("charge", d3.forceManyBody().strength(-460))
      .force("collide", d3.forceCollide().radius((d) => rScale(d.active_count) + 34))
      .force("center", d3.forceCenter(width / 2, height / 2 - 10))
      .force("x", d3.forceX(width / 2).strength(0.05))
      .force("y", d3.forceY(height / 2 - 10).strength(0.05))
      .alpha(prevPositions.size === nodes.length ? 0.22 : 0.85)
      .alphaDecay(0.04)
      .on("tick", () => {
        const padX = 56;
        const padY = 36;
        nodes.forEach((n) => {
          n.x = Math.max(padX, Math.min(width - padX, n.x));
          n.y = Math.max(padY, Math.min(height - padY - 12, n.y));
        });
        linkSel
          .attr("x1", (d) => nodeMap.get(d.source)?.x || 0)
          .attr("y1", (d) => nodeMap.get(d.source)?.y || 0)
          .attr("x2", (d) => nodeMap.get(d.target)?.x || 0)
          .attr("y2", (d) => nodeMap.get(d.target)?.y || 0);
        nodeSel.attr("transform", (d) => `translate(${d.x}, ${d.y})`);
      });

    const dragBehavior = d3.drag()
      .on("start", (event, d) => {
        if (!event.active) networkSim.alphaTarget(0.25).restart();
        d.fx = d.x;
        d.fy = d.y;
      })
      .on("drag", (event, d) => {
        d.fx = event.x;
        d.fy = event.y;
      })
      .on("end", (event, d) => {
        if (!event.active) networkSim.alphaTarget(0);
        d.fx = null;
        d.fy = null;
      });
    nodeSel.call(dragBehavior);
  }

  function render(container, state) {
    ensureShell(container);
    const searchInput = container.querySelector("#explore-search");
    if (searchInput && searchInput.value !== state.filters.search) {
      searchInput.value = state.filters.search;
    }
    drawMap(state);
    drawNetwork(state);
  }

  return { render };
})();
