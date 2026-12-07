/* Slide-over Validation Evidence & AI Collaboration Reflection Drawer */
window.ValidationDrawer = (() => {
  async function open() {
    const backdrop = document.getElementById("validation-drawer-backdrop");
    const drawer = document.getElementById("validation-drawer");
    backdrop.classList.remove("hidden");
    drawer.innerHTML = `<p style="padding:20px; color:var(--ink-muted);">正在加载真实定量验证数据...</p>`;
    const data = await window.DessertAppState.loadValidation();
    if (!data) {
      drawer.innerHTML = `<p style="padding:20px; color:var(--accent-cranberry);">无法读取验证报告。</p>`;
      return;
    }
    renderContent(data);
  }

  function close() {
    document.getElementById("validation-drawer-backdrop").classList.add("hidden");
  }

  function renderContent(data) {
    const drawer = document.getElementById("validation-drawer");
    const tab = window.DessertAppState.state.validationTab || "hygiene";
    const v1 = data.validation_report.validation_1_hygiene;
    const v2 = data.validation_report.validation_2_network_lift;
    const v3 = data.validation_report.validation_3_planet_mds;
    const v4 = data.validation_report.validation_4_gold_audit;
    const cases = data.validation_report.ai_failure_cases;

    let bodyHtml = "";
    if (tab === "hygiene") {
      bodyHtml = `
        <div class="val-card">
          <h4>1. 数据源清洗与异常拦截审计</h4>
          <p style="font-size:13px; color:var(--ink-secondary); margin:0 0 8px;">
            数据全部抓取自 TheMealDB 公开 API（原始 <strong>${v1.raw_count}</strong> 条），经 ETL 审计保留 <strong>${v1.cleaned_count}</strong> 道有效甜品：
          </p>
          <ul style="font-size:12.5px; color:var(--ink-secondary); padding-left:18px; margin:0;">
            <li>剔除上游错标咸菜 <strong>${v1.excluded_count}</strong> 条：<code>${v1.excluded_records[0]?.name}</code>（含洋葱、大蒜、番茄罐头与红椒酱，零甜味剂）。</li>
            <li>补全原始缺失 <code>strArea</code> 的食谱 <strong>${v1.missing_area_repaired}</strong> 条（依据每条 <code>strSource</code> 原站域名溯源归位）。</li>
            <li>地理匹配覆盖率：<strong>${(v1.geo_coverage_rate * 100).toFixed(1)}%</strong>（${v1.polygon_matched} 条匹配 110m 国家多边形 + ${v1.micro_island_fallback} 条加勒比微岛国精确经纬度兜底）。</li>
            <li>12 维核心风味规则覆盖率：<strong>${(v1.flavor_coverage_rate * 100).toFixed(1)}%</strong>（165/167，另有 2 款纯糖酵母面团坦诚记为原味麦香）。</li>
          </ul>
        </div>
        <div class="val-card">
          <h4>2. 数据集采样偏倚说明（诚实边界）</h4>
          <p style="font-size:13px; color:var(--ink-secondary); margin:0 0 8px;">
            欧美地区合计占 <strong>${(v1.europe_na_share * 100).toFixed(1)}%</strong>（${v1.europe_na_count} 款），其余四大洲合计 ${v1.other_continents_count} 款。因此分析结论聚焦「公开食谱库中已收录菜系的风味规律」，不能直接代表全部非欧美地方甜点全貌。
          </p>
          <div style="font-size:12px; color:var(--ink-muted);">
            收录前五国家：${v1.top_5_countries.map(([c, n]) => `${c}(${n})`).join(" · ")}
          </div>
        </div>
        <div class="val-card">
          <h4>3. 20 道跨大洲人工黄金基准集（Gold-Standard Audit）</h4>
          <p style="font-size:12.5px; color:var(--ink-secondary); margin:0 0 8px;">
            抽样 20 道覆盖六大洲与四种厨具类型的食谱独立人工标定：
          </p>
          <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:8px; text-align:center;">
            <div style="background:var(--bg-card); padding:8px; border-radius:10px; border:1px solid var(--border-biscuit);">
              <div style="font-size:11px; color:var(--ink-muted);">宿舍可做分类 F1</div>
              <strong class="tabular-nums" style="font-size:18px; color:var(--accent-pine);">${(v4.dorm_f1 * 100).toFixed(0)}%</strong>
            </div>
            <div style="background:var(--bg-card); padding:8px; border-radius:10px; border:1px solid var(--border-biscuit);">
              <div style="font-size:11px; color:var(--ink-muted);">甜度评分 Spearman ρ</div>
              <strong class="tabular-nums" style="font-size:18px; color:var(--accent-cranberry);">${v4.sweetness_spearman_rho.toFixed(3)}</strong>
            </div>
            <div style="background:var(--bg-card); padding:8px; border-radius:10px; border:1px solid var(--border-biscuit);">
              <div style="font-size:11px; color:var(--ink-muted);">难度评分 Spearman ρ</div>
              <strong class="tabular-nums" style="font-size:18px; color:var(--accent-cranberry);">${v4.difficulty_spearman_rho.toFixed(3)}</strong>
            </div>
          </div>
        </div>
      `;
    } else if (tab === "algo") {
      bodyHtml = `
        <div class="val-card">
          <h4>1. 风味网络：Raw Count vs. Lift 提升度交叉验证</h4>
          <p style="font-size:12.5px; color:var(--ink-secondary); margin:0 0 10px;">
            全库共 ${v2.total_edges} 条风味共现边，其中 Fisher 单尾精确检验显著（p &lt; 0.05）共 <strong>${v2.significant_edges_05}</strong> 条。
            Raw Top-5 中有 <strong>${v2.dairy_vanilla_in_raw_top5}/5</strong> 条为奶香/香草背景共现；改用 Lift 后，Top-8 中仅剩 <strong>${v2.dairy_vanilla_in_lift_top8}/8</strong> 条，真正互补搭配清晰浮现：
          </p>
          <table class="data-table" style="font-size:12px;">
            <thead><tr><th>Lift Top-5 风味搭配</th><th>共现</th><th>Lift</th><th>Fisher p</th></tr></thead>
            <tbody>
              ${v2.lift_top8.slice(0, 5).map((e) => `
                <tr>
                  <td><strong>${e.pair_zh}</strong></td>
                  <td class="tabular-nums">${e.raw_count}</td>
                  <td class="tabular-nums" style="color:var(--accent-cranberry); font-weight:700;">${e.lift.toFixed(2)}</td>
                  <td class="tabular-nums">${e.fisher_p.toFixed(4)}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
        <div class="val-card">
          <h4>2. 甜品星球 MDS 保距布局 vs. 20 种子随机力导向</h4>
          <p style="font-size:12.5px; color:var(--ink-secondary); margin:0 0 10px;">
            检验平面欧氏距离与真实风味 Jaccard 距离的 Spearman 秩相关系数 ρ 及跨刷新漂移量：
          </p>
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px; font-size:12.5px;">
            <div style="background:var(--bg-soft-mint); padding:10px; border-radius:10px; border:1px solid rgba(63,111,91,0.3);">
              <div style="font-weight:700; color:var(--accent-pine);">Metric MDS + 轻松弛（本系统）</div>
              <div class="tabular-nums">距离保真度 ρ = <strong>${v3.mds_spearman_rho.toFixed(3)}</strong></div>
              <div class="tabular-nums">跨刷新坐标漂移 = <strong>${v3.mds_drift.toFixed(3)}</strong></div>
            </div>
            <div style="background:var(--bg-parchment); padding:10px; border-radius:10px; border:1px solid var(--border-biscuit);">
              <div style="font-weight:700; color:var(--ink-secondary);">20 种子随机力导向对照</div>
              <div class="tabular-nums">平均保真度 ρ = ${v3.random_force_mean_rho.toFixed(3)}</div>
              <div class="tabular-nums">平均跨种子漂移 = ${v3.random_force_mean_drift.toFixed(3)}</div>
            </div>
          </div>
          <p style="font-size:12px; color:var(--ink-muted); margin:8px 0 0;">
            三大主导风味家族分布：果香系 ${v3.dominant_family_counts.fruit} 款、香料可可坚果系 ${v3.dominant_family_counts.spice_cocoa_nut} 款、奶香焦糖系 ${v3.dominant_family_counts.dairy_sweet} 款（Jaccard 空间轮廓系数 ${v3.family_silhouette_jaccard}，体现跨风味跨洲复合融合特性）。
          </p>
        </div>
      `;
    } else {
      bodyHtml = cases.map((c) => `
        <div class="val-card">
          <h4>${c.title}</h4>
          <p style="font-size:12.5px; margin:0 0 6px;"><strong>发现问题（能跑但不对）：</strong>${c.symptom}</p>
          <p style="font-size:12.5px; margin:0 0 6px; color:var(--ink-secondary);"><strong>核查方法：</strong>${c.detection}</p>
          <p style="font-size:12.5px; margin:0 0 8px; color:var(--accent-pine);"><strong>修正方案：</strong>${c.fix}</p>
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; font-size:11.5px;">
            <div style="background:#F9EAE6; padding:7px 9px; border-radius:8px; color:#8D3326;">修正前：${c.before_metric}</div>
            <div style="background:var(--bg-soft-mint); padding:7px 9px; border-radius:8px; color:var(--accent-pine);">修正后：${c.after_metric}</div>
          </div>
        </div>
      `).join("");
    }

    drawer.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
        <div>
          <h3 style="margin:0; font-family:var(--font-serif); font-size:19px;">系统可信度验证与 AI 反思记录</h3>
          <small style="color:var(--ink-muted);">所有数字均来自后台真实数据审计与验证脚本输出</small>
        </div>
        <button id="btn-close-val-drawer" class="small-btn">关闭 ×</button>
      </div>
      <div class="segmented" style="margin-bottom:16px; width:100%; justify-content:space-between;">
        <button class="js-val-tab ${tab === "hygiene" ? "active" : ""}" data-tab="hygiene" style="flex:1;">数据与基准审计</button>
        <button class="js-val-tab ${tab === "algo" ? "active" : ""}" data-tab="algo" style="flex:1;">网络 Lift &amp; MDS</button>
        <button class="js-val-tab ${tab === "cases" ? "active" : ""}" data-tab="cases" style="flex:1;">AI Failure Cases</button>
      </div>
      ${bodyHtml}
    `;

    drawer.querySelector("#btn-close-val-drawer").addEventListener("click", close);
    drawer.querySelectorAll(".js-val-tab").forEach((b) => {
      b.addEventListener("click", () => {
        window.DessertAppState.state.validationTab = b.dataset.tab;
        renderContent(data);
      });
    });
  }

  return { open, close };
})();
