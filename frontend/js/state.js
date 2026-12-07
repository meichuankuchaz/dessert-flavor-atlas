/* Shared application state, API client with AbortController, and global tooltip helper */
window.DessertAppState = (() => {
  const DEFAULT_FILTERS = () => ({
    countries: [],
    continents: [],
    flavors: [],
    flavor_mode: "and",
    ingredients: [],
    dorm_friendly: null,       // null | true | false
    dorm_status: [],           // [] | ['dorm_easy', ...]
    festive_only: false,
    needs_fridge: null,        // null | true | false
    needs_open_flame: null,    // null | true | false
    sweetness_min: 1.0,
    sweetness_max: 5.0,
    difficulty_min: 1.0,
    difficulty_max: 5.0,
    search: "",
  });

  const state = {
    activeView: "welcome",     // welcome | explore | dashboard | planets | recipes
    filters: DEFAULT_FILTERS(),
    networkMetric: "lift",     // lift | raw
    networkLevel: "flavor",    // flavor | ingredient
    planetColorBy: "dominant", // dominant | continent
    wordCloudMode: "cloud",    // cloud | bar
    highlightedDessertId: null,
    selectedCountryOnCard: null,
    compareIds: [],            // max 2 dessert IDs
    compareData: null,
    bootstrap: null,
    worldMap: null,
    exploreData: null,
    validationData: null,
    validationOpen: false,
    validationTab: "hygiene",
    detailModalOpen: false,
  };

  const listeners = new Set();
  let exploreAbort = null;
  let debounceTimer = null;

  function subscribe(fn) {
    listeners.add(fn);
    return () => listeners.delete(fn);
  }

  function notify(reason = "update") {
    listeners.forEach((fn) => {
      try { fn(state, reason); } catch (err) { console.error(err); }
    });
  }

  function buildExploreQueryString() {
    const p = new URLSearchParams();
    const f = state.filters;
    if (f.countries.length) p.set("countries", f.countries.join(","));
    if (f.continents.length) p.set("continents", f.continents.join(","));
    if (f.flavors.length) p.set("flavors", f.flavors.join(","));
    if (f.flavor_mode !== "and") p.set("flavor_mode", f.flavor_mode);
    if (f.ingredients.length) p.set("ingredients", f.ingredients.join(","));
    if (f.dorm_friendly !== null) p.set("dorm_friendly", String(f.dorm_friendly));
    if (f.dorm_status.length) p.set("dorm_status", f.dorm_status.join(","));
    if (f.festive_only) p.set("festive_only", "true");
    if (f.needs_fridge !== null) p.set("needs_fridge", String(f.needs_fridge));
    if (f.needs_open_flame !== null) p.set("needs_open_flame", String(f.needs_open_flame));
    if (f.sweetness_min > 1.0) p.set("sweetness_min", f.sweetness_min.toFixed(1));
    if (f.sweetness_max < 5.0) p.set("sweetness_max", f.sweetness_max.toFixed(1));
    if (f.difficulty_min > 1.0) p.set("difficulty_min", f.difficulty_min.toFixed(1));
    if (f.difficulty_max < 5.0) p.set("difficulty_max", f.difficulty_max.toFixed(1));
    if (f.search.trim()) p.set("search", f.search.trim());
    p.set("metric", state.networkMetric);
    p.set("network_level", state.networkLevel);
    return p.toString();
  }

  async function refreshExplore(immediate = false) {
    if (debounceTimer) clearTimeout(debounceTimer);
    const exec = async () => {
      if (exploreAbort) exploreAbort.abort();
      exploreAbort = new AbortController();
      const qs = buildExploreQueryString();
      try {
        const res = await fetch(`/api/explore?${qs}`, { signal: exploreAbort.signal });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        state.exploreData = await res.json();
        notify("explore");
      } catch (err) {
        if (err.name !== "AbortError") {
          console.error("Failed to query /api/explore:", err);
        }
      }
    };
    if (immediate) {
      await exec();
    } else {
      debounceTimer = setTimeout(exec, 90);
    }
  }

  async function initData() {
    const [bootRes, mapRes, expRes] = await Promise.all([
      fetch("/api/bootstrap"),
      fetch("/api/world-map"),
      fetch("/api/explore?metric=lift&network_level=flavor"),
    ]);
    state.bootstrap = await bootRes.json();
    state.worldMap = await mapRes.json();
    state.exploreData = await expRes.json();
    notify("init");
  }

  function setView(viewName) {
    state.activeView = viewName;
    document.body.classList.toggle("is-welcome", viewName === "welcome");
    notify("view");
  }

  function updateFilters(patch, immediate = false) {
    Object.assign(state.filters, patch);
    notify("filters");
    refreshExplore(immediate);
  }

  function toggleFilterItem(field, value, immediate = true) {
    const arr = state.filters[field];
    const idx = arr.indexOf(value);
    if (idx >= 0) {
      arr.splice(idx, 1);
    } else {
      arr.push(value);
    }
    notify("filters");
    refreshExplore(immediate);
  }

  function resetAllFilters() {
    state.filters = DEFAULT_FILTERS();
    state.selectedCountryOnCard = null;
    state.highlightedDessertId = null;
    notify("filters");
    refreshExplore(true);
  }

  function setNetworkOptions(patch) {
    Object.assign(state, patch);
    notify("network-opt");
    refreshExplore(true);
  }

  function setHighlightedDessert(id) {
    state.highlightedDessertId = state.highlightedDessertId === id ? null : id;
    notify("highlight");
  }

  async function refreshCompare() {
    if (state.compareIds.length < 2) {
      state.compareData = null;
      notify("compare");
      return;
    }
    const [a, b] = state.compareIds;
    const res = await fetch(`/api/compare?id_a=${encodeURIComponent(a)}&id_b=${encodeURIComponent(b)}`);
    if (res.ok) {
      state.compareData = await res.json();
      notify("compare");
    }
  }

  async function toggleCompareId(id) {
    const idx = state.compareIds.indexOf(id);
    if (idx >= 0) {
      state.compareIds.splice(idx, 1);
    } else if (state.compareIds.length < 2) {
      state.compareIds.push(id);
    } else {
      // Replace the second item cleanly
      state.compareIds[1] = id;
    }
    await refreshCompare();
  }

  async function setComparePair(idA, idB) {
    state.compareIds = [idA, idB];
    await refreshCompare();
  }

  async function clearCompare() {
    state.compareIds = [];
    state.compareData = null;
    notify("compare");
  }

  async function loadValidation() {
    if (!state.validationData) {
      const res = await fetch("/api/validation");
      if (res.ok) state.validationData = await res.json();
    }
    return state.validationData;
  }

  // Global floating tooltip helper
  const tipEl = () => document.getElementById("global-tooltip");
  function showTooltip(html, event) {
    const el = tipEl();
    if (!el) return;
    el.innerHTML = html;
    el.classList.remove("hidden");
    const pad = 14;
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const rect = el.getBoundingClientRect();
    let x = event.clientX + pad;
    let y = event.clientY + pad;
    if (x + rect.width > vw - 10) x = Math.max(10, event.clientX - rect.width - pad);
    if (y + rect.height > vh - 10) y = Math.max(10, event.clientY - rect.height - pad);
    el.style.left = `${x}px`;
    el.style.top = `${y}px`;
  }

  function hideTooltip() {
    const el = tipEl();
    if (el) el.classList.add("hidden");
  }

  function dormStatusLabel(status) {
    if (status === "dorm_easy") return "宿舍免火直做";
    if (status === "dorm_pot") return "宿舍小锅可做";
    if (status === "needs_fry") return "需热油炸锅";
    return "需要烤箱";
  }

  function getFlavorMeta(fid) {
    return (state.bootstrap?.flavors || []).find((f) => f.id === fid);
  }

  return {
    state,
    subscribe,
    notify,
    initData,
    refreshExplore,
    setView,
    updateFilters,
    toggleFilterItem,
    resetAllFilters,
    setNetworkOptions,
    setHighlightedDessert,
    toggleCompareId,
    setComparePair,
    clearCompare,
    loadValidation,
    showTooltip,
    hideTooltip,
    dormStatusLabel,
    getFlavorMeta,
  };
})();
