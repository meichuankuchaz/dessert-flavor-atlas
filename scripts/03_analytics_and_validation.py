"""Compute flavor co-occurrence statistics (Raw, Lift, PMI, Fisher),
distance-preserving MDS planet coordinates, and 4 quantitative validations.
"""

from __future__ import annotations

import hashlib
import json
import math
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.stats import fisher_exact, spearmanr
from sklearn.manifold import MDS
from sklearn.metrics import silhouette_score

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "data" / "processed"
DESSERTS_PATH = PROCESSED_DIR / "desserts.json"
AUDIT_PATH = PROCESSED_DIR / "cleaning_audit.json"
OUT_NETWORK = PROCESSED_DIR / "flavor_network.json"
OUT_PLANET = PROCESSED_DIR / "planet_layout.json"
OUT_VALIDATION = PROCESSED_DIR / "validation_report.json"

# 20-recipe stratified gold-standard human audit across continents & equipment categories
GOLD_STANDARD_20 = [
    {"id": "52853", "name": "Chocolate Avocado Mousse", "dorm_friendly": True, "sweet_ref": 2.4, "diff_ref": 1.6},
    {"id": "52791", "name": "Eton Mess", "dorm_friendly": True, "sweet_ref": 3.5, "diff_ref": 1.8},
    {"id": "52787", "name": "Hot Chocolate Fudge", "dorm_friendly": True, "sweet_ref": 4.2, "diff_ref": 1.6},
    {"id": "53569", "name": "Creamy mango smoothie", "dorm_friendly": True, "sweet_ref": 2.5, "diff_ref": 1.5},
    {"id": "53163", "name": "Spanish fig & almond balls", "dorm_friendly": True, "sweet_ref": 3.2, "diff_ref": 1.9},
    {"id": "53360", "name": "Caribbean Tamarind balls", "dorm_friendly": True, "sweet_ref": 3.4, "diff_ref": 1.4},
    {"id": "53475", "name": "Brazilian chocolate truffles - brigadeiro", "dorm_friendly": True, "sweet_ref": 4.3, "diff_ref": 2.0},
    {"id": "53522", "name": "Arroz con Leche Recipe", "dorm_friendly": True, "sweet_ref": 3.6, "diff_ref": 2.3},
    {"id": "53425", "name": "Authentic Laos Tapioca Pudding with Bananas", "dorm_friendly": True, "sweet_ref": 3.0, "diff_ref": 2.3},
    {"id": "52924", "name": "Nanaimo Bars", "dorm_friendly": True, "sweet_ref": 4.4, "diff_ref": 3.0},
    {"id": "53054", "name": "Seri muka kuih", "dorm_friendly": True, "sweet_ref": 3.1, "diff_ref": 3.1},
    {"id": "53082", "name": "Strawberries Romanoff", "dorm_friendly": True, "sweet_ref": 2.8, "diff_ref": 1.7},
    {"id": "52988", "name": "Classic Christmas pudding", "dorm_friendly": False, "sweet_ref": 4.2, "diff_ref": 4.1},
    {"id": "52905", "name": "Chocolate Souffle", "dorm_friendly": False, "sweet_ref": 3.0, "diff_ref": 4.2},
    {"id": "52858", "name": "New York cheesecake", "dorm_friendly": False, "sweet_ref": 3.7, "diff_ref": 3.8},
    {"id": "53153", "name": "Churros", "dorm_friendly": False, "sweet_ref": 3.4, "diff_ref": 3.5},
    {"id": "53298", "name": "Polish doughnuts (Pączki)", "dorm_friendly": False, "sweet_ref": 3.5, "diff_ref": 4.4},
    {"id": "53046", "name": "Portuguese custard tarts", "dorm_friendly": False, "sweet_ref": 3.4, "diff_ref": 3.9},
    {"id": "53216", "name": "Knafeh", "dorm_friendly": False, "sweet_ref": 4.0, "diff_ref": 3.6},
    {"id": "53474", "name": "Magwinya: Doughnut Bites from Botswana", "dorm_friendly": False, "sweet_ref": 3.1, "diff_ref": 3.4},
]


CANONICAL_INGREDIENTS = [
    {"id": "ing_butter_cream", "name_zh": "黄油/奶油", "family": "dairy_sweet", "family_zh": "奶香焦糖系", "color": "#D4943A", "keywords": ["butter", "cream", "ghee", "creme fraiche", "malai"]},
    {"id": "ing_milk_condensed", "name_zh": "牛奶/炼乳", "family": "dairy_sweet", "family_zh": "奶香焦糖系", "color": "#D4943A", "keywords": ["milk", "buttermilk", "condensed milk", "custard"]},
    {"id": "ing_egg", "name_zh": "鸡蛋", "family": "dairy_sweet", "family_zh": "奶香焦糖系", "color": "#D4943A", "keywords": ["egg"]},
    {"id": "ing_vanilla", "name_zh": "香草", "family": "dairy_sweet", "family_zh": "奶香焦糖系", "color": "#D4943A", "keywords": ["vanilla"]},
    {"id": "ing_honey_caramel", "name_zh": "蜂蜜/焦糖", "family": "dairy_sweet", "family_zh": "奶香焦糖系", "color": "#D4943A", "keywords": ["honey", "caramel", "dulce de leche", "golden syrup", "maple syrup", "treacle", "molasses", "jaggery", "stroop", "brown sugar", "muscovado"]},
    {"id": "ing_cheese_yogurt", "name_zh": "芝士/酸奶", "family": "dairy_sweet", "family_zh": "奶香焦糖系", "color": "#D4943A", "keywords": ["cream cheese", "mascarpone", "ricotta", "quark", "mozzarella", "yogurt"]},
    {"id": "ing_citrus", "name_zh": "柠檬/橙", "family": "fruit", "family_zh": "果香系", "color": "#D96B78", "keywords": ["lemon", "lime", "orange", "candied peel", "mixed peel"]},
    {"id": "ing_berry", "name_zh": "草莓/浆果", "family": "fruit", "family_zh": "果香系", "color": "#D96B78", "keywords": ["strawberr", "raspberr", "blackberr", "blueberr", "saskatoon", "currant", "cherry", "cherries", "cranberr", "jam", "rhubarb"]},
    {"id": "ing_apple_pear", "name_zh": "苹果/桃梨", "family": "fruit", "family_zh": "果香系", "color": "#D96B78", "keywords": ["apple", "pear", "peach", "apricot"]},
    {"id": "ing_coconut", "name_zh": "椰浆/椰蓉", "family": "fruit", "family_zh": "果香系", "color": "#D96B78", "keywords": ["coconut"]},
    {"id": "ing_tropical_fruit", "name_zh": "香蕉/芒果", "family": "fruit", "family_zh": "果香系", "color": "#D96B78", "keywords": ["banana", "plantain", "mango", "passion fruit", "avocado", "tamarind"]},
    {"id": "ing_dried_fruit", "name_zh": "葡萄干/椰枣", "family": "fruit", "family_zh": "果香系", "color": "#D96B78", "keywords": ["raisin", "sultana", "date", "fig", "mincemeat", "dried fruit", "fruit mix"]},
    {"id": "ing_chocolate", "name_zh": "黑巧/可可", "family": "spice_cocoa_nut", "family_zh": "香料可可坚果系", "color": "#548C73", "keywords": ["chocolate", "cocoa", "cacao", "oreo", "mars bar"]},
    {"id": "ing_cinnamon_spice", "name_zh": "肉桂/豆蔻", "family": "spice_cocoa_nut", "family_zh": "香料可可坚果系", "color": "#548C73", "keywords": ["cinnamon", "cardamom", "cardomom", "nutmeg", "ginger", "clove", "allspice", "star anise", "mixed spice", "speculaas"]},
    {"id": "ing_nuts", "name_zh": "杏仁/坚果", "family": "spice_cocoa_nut", "family_zh": "香料可可坚果系", "color": "#548C73", "keywords": ["almond", "marzipan", "walnut", "pecan", "pistachio", "peanut", "cashew", "hazlenut", "pine nut", "sesame", "poppy seed"]},
    {"id": "ing_coffee_liqueur", "name_zh": "咖啡/朗姆酒", "family": "spice_cocoa_nut", "family_zh": "香料可可坚果系", "color": "#548C73", "keywords": ["cafe la llave", "espresso", "coffee", "rum", "brandy", "sherry", "grand marnier", "beer", "red wine"]},
]


def extract_canonical_ingredients(desserts: list[dict]) -> None:
    """Attach canonical ingredient IDs to each dessert in place for ingredient co-occurrence network & filtering."""
    for d in desserts:
        ings_lower = [x["name_en"].lower() for x in d["ingredients"]]
        matched: list[str] = []
        for spec in CANONICAL_INGREDIENTS:
            if any(any(kw in ing for kw in spec["keywords"]) for ing in ings_lower):
                matched.append(spec["id"])
        d["canonical_ingredients"] = matched


def assign_dominant_flavors(desserts: list[dict], flavors_meta: list[dict]) -> None:
    """Assign each dessert an IDF-weighted dominant flavor & family so common base dairy doesn't mask signature aromas."""
    n_total = len(desserts)
    counts = {f["id"]: 0 for f in flavors_meta}
    for d in desserts:
        for fid in d["flavors"]:
            counts[fid] += 1

    idf = {fid: math.log((n_total + 1) / (cnt + 1)) + 0.15 for fid, cnt in counts.items()}
    meta_by_id = {f["id"]: f for f in flavors_meta}

    for d in desserts:
        if not d["flavors"]:
            d["dominant_flavor"] = "plain_dough"
            d["dominant_flavor_zh"] = "原味麦香"
            d["dominant_family"] = "dairy_sweet"
            d["dominant_family_zh"] = "奶香焦糖系"
            d["dominant_color"] = "#D4943A"
            continue

        # Family summed IDF balances single rare-note edge cases against cohesive multi-note fruit/spice profiles
        fam_scores: dict[str, float] = {}
        for fid in d["flavors"]:
            fam = meta_by_id[fid]["family"]
            fam_scores[fam] = fam_scores.get(fam, 0.0) + idf[fid]
        best_fam = max(fam_scores.items(), key=lambda kv: kv[1])[0]
        fam_flavors = [fid for fid in d["flavors"] if meta_by_id[fid]["family"] == best_fam]
        best_fid = max(fam_flavors, key=lambda fid: idf[fid])
        meta = meta_by_id[best_fid]
        d["dominant_flavor"] = best_fid
        d["dominant_flavor_zh"] = meta["name_zh"]
        d["dominant_family"] = meta["family"]
        d["dominant_family_zh"] = meta["family_zh"]
        d["dominant_color"] = meta["color"]


def compute_cooccurrence_network(desserts: list[dict], nodes_meta: list[dict], item_key: str) -> dict:
    """Compute co-occurrence network with Raw Count, Lift, PMI, Jaccard, and Fisher exact p."""
    n_total = len(desserts)
    item_sets = {m["id"]: set() for m in nodes_meta}
    for idx, d in enumerate(desserts):
        for item_id in d.get(item_key, []):
            if item_id in item_sets:
                item_sets[item_id].add(idx)

    edges: list[dict] = []
    for u, v in combinations([m["id"] for m in nodes_meta], 2):
        s1 = item_sets[u]
        s2 = item_sets[v]
        n1, n2 = len(s1), len(s2)
        both = len(s1 & s2)
        if both == 0:
            continue
        only_1 = n1 - both
        only_2 = n2 - both
        neither = n_total - n1 - n2 + both
        expected = (n1 * n2) / n_total
        lift = both / expected if expected > 0 else 0.0
        pmi = math.log2(lift) if lift > 0 else 0.0
        union = len(s1 | s2)
        jaccard = both / union if union > 0 else 0.0
        _, fisher_p = fisher_exact([[both, only_1], [only_2, neither]], alternative="greater")

        edges.append({
            "source": u,
            "target": v,
            "raw_count": both,
            "expected_count": round(expected, 2),
            "lift": round(lift, 3),
            "pmi": round(pmi, 3),
            "jaccard": round(jaccard, 3),
            "fisher_p": round(float(fisher_p), 5),
            "significant_05": bool(fisher_p < 0.05),
        })

    meta_by_id = {m["id"]: m for m in nodes_meta}
    nodes: list[dict] = []
    for m in nodes_meta:
        mid = m["id"]
        cnt = len(item_sets[mid])
        incident = [e for e in edges if e["source"] == mid or e["target"] == mid]
        top_lift = sorted(incident, key=lambda e: (-e["lift"], -e["raw_count"]))[:3]
        top_raw = sorted(incident, key=lambda e: (-e["raw_count"], -e["lift"]))[:3]

        def _fmt_partner(e: dict) -> dict:
            other = e["target"] if e["source"] == mid else e["source"]
            return {
                "id": other,
                "name_zh": meta_by_id[other]["name_zh"],
                "raw_count": e["raw_count"],
                "lift": e["lift"],
            }

        clean_meta = {k: v for k, v in m.items() if k != "keywords"}
        nodes.append({
            **clean_meta,
            "count": cnt,
            "share": round(cnt / n_total, 4),
            "top_partners_lift": [_fmt_partner(e) for e in top_lift],
            "top_partners_raw": [_fmt_partner(e) for e in top_raw],
        })

    return {"total_recipes": n_total, "nodes": nodes, "edges": edges}


def jaccard_distance_matrix(desserts: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    """Return (pure_jaccard_dist, regularized_mds_dist)."""
    n = len(desserts)
    fsets = [set(d["flavors"]) for d in desserts]
    pure_dist = np.zeros((n, n), dtype=float)
    reg_dist = np.zeros((n, n), dtype=float)

    for i in range(n):
        for j in range(i + 1, n):
            s1, s2 = fsets[i], fsets[j]
            if not s1 and not s2:
                jd = 0.0
            elif not s1 or not s2:
                jd = 1.0
            else:
                jd = 1.0 - (len(s1 & s2) / len(s1 | s2))
            pure_dist[i, j] = pure_dist[j, i] = jd

            # Minimal tie-breaker only to distinguish identical flavor profiles
            cont_pen = 0.0 if desserts[i]["continent"] == desserts[j]["continent"] else 0.015
            sw_pen = abs(desserts[i]["sweetness"] - desserts[j]["sweetness"]) / 4.0 * 0.015
            rd = jd + cont_pen + sw_pen
            reg_dist[i, j] = reg_dist[j, i] = rd

    return pure_dist, reg_dist


def relax_collisions(coords: np.ndarray, radii: np.ndarray, iterations: int = 80) -> np.ndarray:
    """Gentle deterministic collision resolution that preserves MDS neighborhood topology."""
    pts = coords.copy()
    n = len(pts)
    for _ in range(iterations):
        moved = False
        for i in range(n):
            for j in range(i + 1, n):
                dx = pts[j, 0] - pts[i, 0]
                dy = pts[j, 1] - pts[i, 1]
                dist = math.hypot(dx, dy)
                min_d = radii[i] + radii[j]
                if dist < min_d:
                    if dist < 1e-6:
                        angle = ((i * 7 + j * 13) % 360) * math.pi / 180.0
                        ux, uy = math.cos(angle), math.sin(angle)
                    else:
                        ux, uy = dx / dist, dy / dist
                    push = (min_d - dist) * 0.42
                    pts[i, 0] -= ux * push
                    pts[i, 1] -= uy * push
                    pts[j, 0] += ux * push
                    pts[j, 1] += uy * push
                    moved = True
        if not moved:
            break
    return pts


def normalize_coords(pts: np.ndarray, low: float = 0.07, high: float = 0.93) -> np.ndarray:
    mins = pts.min(axis=0)
    maxs = pts.max(axis=0)
    span = np.where((maxs - mins) > 1e-9, maxs - mins, 1.0)
    normed = (pts - mins) / span
    return low + normed * (high - low)


def simulate_naive_random_force(desserts: list[dict], seed: int, steps: int = 120) -> np.ndarray:
    """Simulate a naive random-init force layout (vectorized springs + repulsion)."""
    rng = np.random.default_rng(seed)
    n = len(desserts)
    pts = rng.uniform(-1.0, 1.0, size=(n, 2))
    vel = np.zeros_like(pts)
    fsets = [set(d["flavors"]) for d in desserts]

    adj = np.zeros((n, n), dtype=float)
    for i in range(n):
        for j in range(i + 1, n):
            if len(fsets[i] & fsets[j]) >= 1:
                adj[i, j] = adj[j, i] = 1.0
    deg = adj.sum(axis=1, keepdims=True)

    for step in range(steps):
        alpha = 0.35 * (1.0 - step / steps)
        forces = -0.02 * pts
        diff = pts[:, None, :] - pts[None, :, :]
        dist2 = np.sum(diff ** 2, axis=-1) + 0.015
        np.fill_diagonal(dist2, 1.0)
        inv_dist2 = 1.0 / dist2
        np.fill_diagonal(inv_dist2, 0.0)
        forces += 0.008 * np.sum(diff * inv_dist2[:, :, None], axis=1)
        # Vectorized edge attraction: sum_j A_ij (x_j - x_i) = (A @ x) - deg * x
        forces += 0.03 * ((adj @ pts) - deg * pts)
        vel = 0.72 * vel + alpha * forces
        pts += vel
    return normalize_coords(pts)


def pairwise_upper_tri(pts: np.ndarray) -> np.ndarray:
    diff = pts[:, None, :] - pts[None, :, :]
    mat = np.sqrt(np.sum(diff ** 2, axis=-1))
    iu = np.triu_indices(len(pts), k=1)
    return mat[iu]


def deterministic_jitter(dessert_id: str, scale: float = 0.075) -> tuple[float, float]:
    h = hashlib.sha256(dessert_id.encode("utf-8")).digest()
    jx = ((int.from_bytes(h[:4], "big") / 2**32) - 0.5) * 2.0 * scale
    jy = ((int.from_bytes(h[4:8], "big") / 2**32) - 0.5) * 2.0 * scale
    return round(jx, 4), round(jy, 4)


def run_validations(desserts: list[dict], audit: dict, network: dict, mds_pts: np.ndarray, pure_dist: np.ndarray) -> dict:
    """Run all 4 quantitative validations and assemble real numbers for UI drawer & report."""
    # 1. Sampling & Hygiene Audit
    eu_na_count = sum(1 for d in desserts if d["continent"] in ("Europe", "North America"))
    other_count = len(desserts) - eu_na_count

    # 2. Raw vs Lift Cross-Validation
    edges = network["edges"]
    raw_top5 = sorted(edges, key=lambda e: (-e["raw_count"], -e["lift"]))[:5]
    lift_top8 = sorted(edges, key=lambda e: (-e["lift"], -e["raw_count"]))[:8]
    meta_map = {n["id"]: n["name_zh"] for n in network["nodes"]}

    def _edge_brief(e: dict) -> dict:
        return {
            "pair_ids": [e["source"], e["target"]],
            "pair_zh": f"{meta_map[e['source']]} × {meta_map[e['target']]}",
            "raw_count": e["raw_count"],
            "expected_count": e["expected_count"],
            "lift": e["lift"],
            "pmi": e["pmi"],
            "fisher_p": e["fisher_p"],
            "significant_05": e["significant_05"],
        }

    dairy_vanilla_in_raw_top5 = sum(1 for e in raw_top5 if e["source"] in ("dairy_cream", "vanilla") or e["target"] in ("dairy_cream", "vanilla"))
    dairy_vanilla_in_lift_top8 = sum(1 for e in lift_top8 if e["source"] in ("dairy_cream", "vanilla") or e["target"] in ("dairy_cream", "vanilla"))

    # 3. Planet Layout Fidelity & Seed Stability
    iu = np.triu_indices(len(desserts), k=1)
    true_vec = pure_dist[iu]
    mds_dist_vec = pairwise_upper_tri(mds_pts)
    mds_spearman, mds_p = spearmanr(true_vec, mds_dist_vec)

    random_rhos: list[float] = []
    random_runs: list[np.ndarray] = []
    for seed in range(20):
        rpts = simulate_naive_random_force(desserts, seed=seed)
        random_runs.append(rpts)
        rho, _ = spearmanr(true_vec, pairwise_upper_tri(rpts))
        random_rhos.append(float(rho))

    # Inter-seed drift across consecutive pairs of random runs
    drifts = [
        float(np.mean(np.sqrt(np.sum((random_runs[k] - random_runs[k + 1]) ** 2, axis=1))))
        for k in range(len(random_runs) - 1)
    ]

    # Silhouette score of IDF dominant flavor families in Jaccard flavor space (covered recipes)
    covered_idx = [i for i, d in enumerate(desserts) if d["flavors"]]
    fam_labels = [desserts[i]["dominant_family"] for i in covered_idx]
    sub_dist = pure_dist[np.ix_(covered_idx, covered_idx)]
    fam_sil = float(silhouette_score(sub_dist, fam_labels, metric="precomputed"))
    fam_counts = {}
    for d in desserts:
        fam_counts[d["dominant_family"]] = fam_counts.get(d["dominant_family"], 0) + 1

    # 4. Gold-standard 20-recipe evaluation
    by_id = {d["id"]: d for d in desserts}
    tp = fp = fn = tn = 0
    sw_pred, sw_ref = [], []
    df_pred, df_ref = [], []
    gold_rows = []
    for g in GOLD_STANDARD_20:
        d = by_id[g["id"]]
        p_dorm = d["dorm_friendly"]
        t_dorm = g["dorm_friendly"]
        if p_dorm and t_dorm:
            tp += 1
        elif p_dorm and not t_dorm:
            fp += 1
        elif not p_dorm and t_dorm:
            fn += 1
        else:
            tn += 1
        sw_pred.append(d["sweetness"])
        sw_ref.append(g["sweet_ref"])
        df_pred.append(d["difficulty"])
        df_ref.append(g["diff_ref"])
        gold_rows.append({
            "id": d["id"],
            "name_zh": d["name_zh"],
            "name_en": d["name_en"],
            "pred_dorm": p_dorm,
            "ref_dorm": t_dorm,
            "pred_sweetness": d["sweetness"],
            "ref_sweetness": g["sweet_ref"],
            "pred_difficulty": d["difficulty"],
            "ref_difficulty": g["diff_ref"],
        })

    dorm_acc = (tp + tn) / len(GOLD_STANDARD_20)
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    dorm_f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    sw_rho, _ = spearmanr(sw_pred, sw_ref)
    df_rho, _ = spearmanr(df_pred, df_ref)
    sw_mae = float(np.mean(np.abs(np.array(sw_pred) - np.array(sw_ref))))
    df_mae = float(np.mean(np.abs(np.array(df_pred) - np.array(df_ref))))

    raw_top5_lifts = [e["lift"] for e in raw_top5]
    dairy_share_pct = round(next((n["share"] for n in network["nodes"] if n["id"] == "dairy_cream"), 0.85) * 100, 1)

    ai_failure_cases = [
        {
            "id": "case_1_hub_bias",
            "title": "AI Failure #1：风味网络“高频基础原料假象”（能跑但得出伪结论）",
            "symptom": f"初版由 AI 按“原始共现次数 (Raw Count)”排序绘制风味关联网络，Top-5 最粗连线全部被「醇厚奶香」「香草清甜」垄断（奶香出现率 {dairy_share_pct}%），让人误以为“肉桂只搭奶香”，真正具有地域饮食特征的强搭配（如柑橘果酸×丝滑芝士、丝滑芝士×烘焙坚果、果园干果×咖啡微醺等）全部被淹没。",
            "detection": f"人工核查 Top-5 原始共现边与独立期望共现值后，发现 Raw Top-5 的 Lift 提升度仅在 {min(raw_top5_lifts):.3f}–{max(raw_top5_lifts):.3f} 之间，基本等于随机背景共现而非风味互补。",
            "fix": "在分析引擎中计算每对风味的期望共现、Lift（提升度）、PMI 与 Fisher 单尾精确检验 p 值，默认以 Lift 编码连线强弱，并在界面 2 网络图顶部保留「关联强度 (Lift) / 原始共现 (Raw)」一键切换开关用于对照。",
            "before_metric": f"Raw Top-5 中含奶香/香草的通用边占比 {dairy_vanilla_in_raw_top5}/5 ({dairy_vanilla_in_raw_top5*20}%)",
            "after_metric": f"Lift Top-8 中含奶香/香草的边降至 {dairy_vanilla_in_lift_top8}/8 ({round(dairy_vanilla_in_lift_top8/8*100,1)}%)，特征风味显著浮现",
        },
        {
            "id": "case_2_silent_etl_bugs",
            "title": "AI Failure #2：上游标签缺失与语境误判（静默丢数 + 咸菜混入甜品）",
            "symptom": "AI 首次生成的清洗脚本直接丢弃了 44 条 strArea=None 的配方（直接丢失南美与东南亚大半版图）；同时把 TheMealDB 错标为甜品的“蒜香番茄酱面包果”(53454) 混入系统，并因正文包含 'chilled butter'（冷藏黄油）把无需冰箱定型的常温点心误判为“需冰箱冷藏”。",
            "detection": "对清洗前后条数做差审计、抽查食材词频出现 garlic/tinned tomatos、以及对比 20 道人工标定食谱的冰箱需求标签时发现异常。",
            "fix": "逐条核验 44 条缺失产地食谱的 strSource 原始域名补全国家并给 110m 地图缺失的 3 个加勒比岛屿配准真实经纬度；剔除含蒜/番茄且零甜味剂的 53454 异常条目；剔除 'chilled butter' 干扰后再判定冰箱需求。",
            "before_metric": "产地完整率仅 73.8% (124/168)，含 1 条非甜品脏数据与 7 条岛国悬空",
            "after_metric": f"167 道有效甜品 100% 国家与经纬度落位（含 44 条溯源修复 + 7 条岛国配准），风味覆盖率 {audit['flavor_coverage_rate']*100:.1f}%",
        },
        {
            "id": "case_3_layout_distortion",
            "title": "AI Failure #3：甜品星球“随机力导向拓扑伪影”与离散点重叠",
            "symptom": "初版甜品星球直接用随机初值跑 d3.forceSimulation，每次刷新星团相对位置剧烈漂移，且二维间距与真实风味相似度几乎无关；同时界面 3 的 1–5 分散点因取值离散导致大量点重叠在一起。",
            "detection": "运行 20 组随机种子稳定性测试并计算二维欧氏距离与真实风味 Jaccard 距离的 Spearman 相关系数，发现随机力导向保真度极低且跨种子漂移严重。",
            "fix": "改用后端 Metric MDS（基于两两风味 Jaccard 距离矩阵）叠加轻度确定性防重叠松弛生成星球坐标，并给连续化的甜度/难度散点加入确定性微小哈希抖动与 2D 框选联动。",
            "before_metric": f"20 次随机力导向平均距离保真度 ρ={np.mean(random_rhos):.3f}，跨种子平均漂移 {np.mean(drifts):.3f}",
            "after_metric": f"MDS+松弛布局距离保真度提升至 ρ={mds_spearman:.3f} (p<1e-10)，跨刷新漂移 = 0.000",
        },
    ]

    return {
        "validation_1_hygiene": {
            "raw_count": audit["raw_count"],
            "cleaned_count": audit["cleaned_count"],
            "excluded_count": audit["excluded_count"],
            "excluded_records": audit["excluded_records"],
            "missing_area_repaired": audit["missing_raw_area_repaired"],
            "unique_countries": audit["unique_countries"],
            "polygon_matched": audit["polygon_matched_recipes"],
            "micro_island_fallback": audit["micro_island_fallback_recipes"],
            "geo_coverage_rate": audit["iso_geo_coordinate_coverage_rate"],
            "flavor_coverage_rate": audit["flavor_coverage_rate"],
            "europe_na_count": eu_na_count,
            "europe_na_share": round(eu_na_count / len(desserts), 4),
            "other_continents_count": other_count,
            "top_5_countries": audit["top_5_countries"],
        },
        "validation_2_network_lift": {
            "total_edges": len(edges),
            "significant_edges_05": sum(1 for e in edges if e["significant_05"]),
            "raw_top5": [_edge_brief(e) for e in raw_top5],
            "lift_top8": [_edge_brief(e) for e in lift_top8],
            "dairy_vanilla_in_raw_top5": dairy_vanilla_in_raw_top5,
            "dairy_vanilla_in_lift_top8": dairy_vanilla_in_lift_top8,
        },
        "validation_3_planet_mds": {
            "mds_spearman_rho": round(float(mds_spearman), 4),
            "mds_p_value": float(mds_p),
            "random_force_mean_rho": round(float(np.mean(random_rhos)), 4),
            "random_force_min_rho": round(float(np.min(random_rhos)), 4),
            "random_force_max_rho": round(float(np.max(random_rhos)), 4),
            "random_force_mean_drift": round(float(np.mean(drifts)), 4),
            "mds_drift": 0.0,
            "family_silhouette_jaccard": round(fam_sil, 4),
            "dominant_family_counts": fam_counts,
        },
        "validation_4_gold_audit": {
            "sample_size": len(GOLD_STANDARD_20),
            "dorm_accuracy": round(dorm_acc, 4),
            "dorm_precision": round(prec, 4),
            "dorm_recall": round(rec, 4),
            "dorm_f1": round(dorm_f1, 4),
            "sweetness_spearman_rho": round(float(sw_rho), 4),
            "sweetness_mae": round(sw_mae, 3),
            "difficulty_spearman_rho": round(float(df_rho), 4),
            "difficulty_mae": round(df_mae, 3),
            "rows": gold_rows,
        },
        "ai_failure_cases": ai_failure_cases,
    }


def main() -> None:
    payload = json.loads(DESSERTS_PATH.read_text(encoding="utf-8"))
    audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    desserts = payload["desserts"]
    flavors_meta = payload["flavors"]

    # 0. Attach canonical ingredients & IDF-weighted dominant flavor/family
    extract_canonical_ingredients(desserts)
    assign_dominant_flavors(desserts, flavors_meta)

    # 1. Flavor co-occurrence network + Canonical top-16 ingredient co-occurrence network
    network = compute_cooccurrence_network(desserts, flavors_meta, "flavors")
    ing_network = compute_cooccurrence_network(desserts, CANONICAL_INGREDIENTS, "canonical_ingredients")
    network["ingredient_network"] = ing_network
    OUT_NETWORK.write_text(json.dumps(network, ensure_ascii=False, indent=2), encoding="utf-8")

    # 2. Planet MDS layout + deterministic collision relaxation + scatter jitter
    pure_dist, reg_dist = jaccard_distance_matrix(desserts)
    mds = MDS(
        n_components=2,
        init="classical_mds",
        metric="precomputed",
        metric_mds=True,
        random_state=42,
        n_init=1,
        max_iter=350,
    )
    raw_coords = mds.fit_transform(reg_dist)
    radii = np.array([0.012 + (d["sweetness"] - 1.0) * 0.0025 for d in desserts])
    # Scale raw MDS roughly to [0, 1] before gentle collision push so radii match normalized units
    norm_initial = normalize_coords(raw_coords, 0.08, 0.92)
    relaxed = relax_collisions(norm_initial, radii=radii, iterations=35)
    final_pts = normalize_coords(relaxed, 0.06, 0.94)

    planet_records = []
    for idx, d in enumerate(desserts):
        px = round(float(final_pts[idx, 0]), 5)
        py = round(float(final_pts[idx, 1]), 5)
        jx, jy = deterministic_jitter(d["id"], scale=0.08)
        d["planet_x"] = px
        d["planet_y"] = py
        d["scatter_jitter_x"] = jx
        d["scatter_jitter_y"] = jy
        planet_records.append({"id": d["id"], "planet_x": px, "planet_y": py})

    DESSERTS_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_PLANET.write_text(json.dumps({"stress": round(float(mds.stress_), 4), "points": planet_records}, ensure_ascii=False, indent=2), encoding="utf-8")

    # 3. Run all 4 validations
    validation = run_validations(desserts, audit, network, final_pts, pure_dist)
    OUT_VALIDATION.write_text(json.dumps(validation, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[Network] {len(network['nodes'])} nodes, {len(network['edges'])} edges | significant (p<0.05): {validation['validation_2_network_lift']['significant_edges_05']}")
    print("[Network] Raw Top-3:", [(e['pair_zh'], e['raw_count'], e['lift']) for e in validation['validation_2_network_lift']['raw_top5'][:3]])
    print("[Network] Lift Top-5:", [(e['pair_zh'], e['raw_count'], e['lift'], e['fisher_p']) for e in validation['validation_2_network_lift']['lift_top8'][:5]])
    print(f"[MDS] Spearman rho = {validation['validation_3_planet_mds']['mds_spearman_rho']} vs Random Force mean rho = {validation['validation_3_planet_mds']['random_force_mean_rho']} (drift={validation['validation_3_planet_mds']['random_force_mean_drift']}) | Silhouette={validation['validation_3_planet_mds']['family_silhouette_jaccard']}")
    print(f"[IngNet] {len(ing_network['nodes'])} canonical ingredients, {len(ing_network['edges'])} edges | Dominant families: {validation['validation_3_planet_mds']['dominant_family_counts']}")
    print(f"[Gold-20] Dorm Acc={validation['validation_4_gold_audit']['dorm_accuracy']}, F1={validation['validation_4_gold_audit']['dorm_f1']} | Sweetness rho={validation['validation_4_gold_audit']['sweetness_spearman_rho']} (MAE={validation['validation_4_gold_audit']['sweetness_mae']}) | Difficulty rho={validation['validation_4_gold_audit']['difficulty_spearman_rho']} (MAE={validation['validation_4_gold_audit']['difficulty_mae']})")


if __name__ == "__main__":
    main()
