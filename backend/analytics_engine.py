"""In-memory analytics engine for filtering, network re-computation, comparison, and validation."""

from __future__ import annotations

import json
import math
from collections import Counter
from itertools import combinations
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "data" / "processed"
RAW_DIR = ROOT / "data" / "raw"

CANONICAL_INGREDIENT_META = [
    {"id": "ing_butter_cream", "name_zh": "黄油/奶油", "family": "dairy_sweet", "family_zh": "奶香焦糖系", "color": "#D4943A"},
    {"id": "ing_milk_condensed", "name_zh": "牛奶/炼乳", "family": "dairy_sweet", "family_zh": "奶香焦糖系", "color": "#D4943A"},
    {"id": "ing_egg", "name_zh": "鸡蛋", "family": "dairy_sweet", "family_zh": "奶香焦糖系", "color": "#D4943A"},
    {"id": "ing_vanilla", "name_zh": "香草", "family": "dairy_sweet", "family_zh": "奶香焦糖系", "color": "#D4943A"},
    {"id": "ing_honey_caramel", "name_zh": "蜂蜜/焦糖", "family": "dairy_sweet", "family_zh": "奶香焦糖系", "color": "#D4943A"},
    {"id": "ing_cheese_yogurt", "name_zh": "芝士/酸奶", "family": "dairy_sweet", "family_zh": "奶香焦糖系", "color": "#D4943A"},
    {"id": "ing_citrus", "name_zh": "柠檬/橙", "family": "fruit", "family_zh": "果香系", "color": "#D96B78"},
    {"id": "ing_berry", "name_zh": "草莓/浆果", "family": "fruit", "family_zh": "果香系", "color": "#D96B78"},
    {"id": "ing_apple_pear", "name_zh": "苹果/桃梨", "family": "fruit", "family_zh": "果香系", "color": "#D96B78"},
    {"id": "ing_coconut", "name_zh": "椰浆/椰蓉", "family": "fruit", "family_zh": "果香系", "color": "#D96B78"},
    {"id": "ing_tropical_fruit", "name_zh": "香蕉/芒果", "family": "fruit", "family_zh": "果香系", "color": "#D96B78"},
    {"id": "ing_dried_fruit", "name_zh": "葡萄干/椰枣", "family": "fruit", "family_zh": "果香系", "color": "#D96B78"},
    {"id": "ing_chocolate", "name_zh": "黑巧/可可", "family": "spice_cocoa_nut", "family_zh": "香料可可坚果系", "color": "#548C73"},
    {"id": "ing_cinnamon_spice", "name_zh": "肉桂/豆蔻", "family": "spice_cocoa_nut", "family_zh": "香料可可坚果系", "color": "#548C73"},
    {"id": "ing_nuts", "name_zh": "杏仁/坚果", "family": "spice_cocoa_nut", "family_zh": "香料可可坚果系", "color": "#548C73"},
    {"id": "ing_coffee_liqueur", "name_zh": "咖啡/朗姆酒", "family": "spice_cocoa_nut", "family_zh": "香料可可坚果系", "color": "#548C73"},
]


def _parse_bool(val: str | None) -> bool | None:
    if val is None or val == "" or val.lower() == "all":
        return None
    if val.lower() in ("true", "1", "yes"):
        return True
    if val.lower() in ("false", "0", "no"):
        return False
    return None


def _parse_csv(val: str | None) -> list[str]:
    if not val:
        return []
    return [x.strip() for x in val.split(",") if x.strip()]


def _parse_float(val: str | None, default: float) -> float:
    if val is None or val == "":
        return default
    try:
        return float(val)
    except ValueError:
        return default


def _parse_int(val: str | None, default: int) -> int:
    if val is None or val == "":
        return default
    try:
        return int(val)
    except ValueError:
        return default


class DessertAnalyticsEngine:
    """Fast in-memory query and cross-view aggregation engine."""

    def __init__(self) -> None:
        desserts_payload = json.loads((PROCESSED_DIR / "desserts.json").read_text(encoding="utf-8"))
        self.flavor_families: list[dict] = desserts_payload["flavor_families"]
        self.flavors_meta: list[dict] = desserts_payload["flavors"]
        self.continents_meta: list[dict] = desserts_payload["continents"]
        self.desserts: list[dict] = desserts_payload["desserts"]
        self.desserts_by_id: dict[str, dict] = {d["id"]: d for d in self.desserts}

        self.flavor_by_id: dict[str, dict] = {f["id"]: f for f in self.flavors_meta}
        self.ing_by_id: dict[str, dict] = {m["id"]: m for m in CANONICAL_INGREDIENT_META}
        self.continent_by_id: dict[str, dict] = {c["id"]: c for c in self.continents_meta}

        network_payload = json.loads((PROCESSED_DIR / "flavor_network.json").read_text(encoding="utf-8"))
        self.global_flavor_network: dict = {
            "nodes": network_payload["nodes"],
            "edges": network_payload["edges"],
        }
        self.global_ingredient_network: dict = network_payload["ingredient_network"]
        self.cleaning_audit: dict = json.loads((PROCESSED_DIR / "cleaning_audit.json").read_text(encoding="utf-8"))
        self.validation_report: dict = json.loads((PROCESSED_DIR / "validation_report.json").read_text(encoding="utf-8"))
        self.world_map: dict = json.loads((RAW_DIR / "world-110m.json").read_text(encoding="utf-8"))

        # Precompute country directory
        country_map: dict[str, dict] = {}
        for d in self.desserts:
            ce = d["country_en"]
            if ce not in country_map:
                country_map[ce] = {
                    "country_en": ce,
                    "country_zh": d["country_zh"],
                    "country_iso": d["country_iso"],
                    "continent": d["continent"],
                    "continent_zh": d["continent_zh"],
                    "has_polygon": d["has_polygon"],
                    "coords": d["country_coords"],
                    "total_count": 0,
                }
            country_map[ce]["total_count"] += 1
        self.countries_list = sorted(country_map.values(), key=lambda c: (-c["total_count"], c["country_zh"]))

    def get_bootstrap(self) -> dict[str, Any]:
        return {
            "total_count": len(self.desserts),
            "flavor_families": self.flavor_families,
            "flavors": self.flavors_meta,
            "canonical_ingredients": CANONICAL_INGREDIENT_META,
            "continents": self.continents_meta,
            "countries": self.countries_list,
            "recommended_pairs": [
                {
                    "id_a": "52853",
                    "id_b": "53475",
                    "label": "英式牛油果生巧慕斯 × 巴西炼乳松露球（双强可可免烤组）",
                },
                {
                    "id_a": "52988",
                    "id_b": "53292",
                    "label": "英式圣诞布丁 × 波兰蜂蜜姜饼（欧陆节庆香料对比）",
                },
                {
                    "id_a": "52791",
                    "id_b": "53082",
                    "label": "伊顿草莓蛋白霜 × 俄式橙香草莓杯（宿舍免火鲜果对比）",
                },
            ],
        }

    def get_world_map(self) -> dict[str, Any]:
        return self.world_map

    def get_validation(self) -> dict[str, Any]:
        return {
            "cleaning_audit": self.cleaning_audit,
            "validation_report": self.validation_report,
        }

    def _matches_non_country_filters(self, d: dict, filters: dict[str, Any]) -> bool:
        if filters["continents"] and d["continent"] not in filters["continents"]:
            return False
        if filters["flavors"]:
            fset = set(d["flavors"])
            req = filters["flavors"]
            if filters["flavor_mode"] == "or":
                if not any(f in fset for f in req):
                    return False
            else:
                if not all(f in fset for f in req):
                    return False
        if filters["ingredients"]:
            iset = set(d.get("canonical_ingredients", []))
            if not all(ing in iset for ing in filters["ingredients"]):
                return False
        if filters["dorm_friendly"] is not None and d["dorm_friendly"] is not filters["dorm_friendly"]:
            return False
        if filters["dorm_status"] and d["dorm_status"] not in filters["dorm_status"]:
            return False
        if filters["festive_only"] is True and not d["is_festive"]:
            return False
        if filters["needs_fridge"] is not None and d["needs_fridge"] is not filters["needs_fridge"]:
            return False
        if filters["needs_open_flame"] is not None and d["needs_open_flame"] is not filters["needs_open_flame"]:
            return False
        if not (filters["sweetness_min"] <= d["sweetness"] <= filters["sweetness_max"]):
            return False
        if not (filters["difficulty_min"] <= d["difficulty"] <= filters["difficulty_max"]):
            return False
        q = filters["search"]
        if q:
            hay = " ".join([
                d["name_zh"], d["name_en"], d["country_zh"], d["country_en"],
                *(x["name_zh"] for x in d["ingredients"]),
                *(x["name_en"] for x in d["ingredients"]),
            ]).lower()
            if q not in hay:
                return False
        return True

    def _serialize_summary(self, d: dict) -> dict[str, Any]:
        return {
            "id": d["id"],
            "name_zh": d["name_zh"],
            "name_en": d["name_en"],
            "country_en": d["country_en"],
            "country_zh": d["country_zh"],
            "country_iso": d["country_iso"],
            "continent": d["continent"],
            "continent_zh": d["continent_zh"],
            "flavors": d["flavors"],
            "canonical_ingredients": d.get("canonical_ingredients", []),
            "dominant_flavor": d["dominant_flavor"],
            "dominant_flavor_zh": d["dominant_flavor_zh"],
            "dominant_family": d["dominant_family"],
            "dominant_family_zh": d["dominant_family_zh"],
            "dominant_color": d["dominant_color"],
            "sweetness": d["sweetness"],
            "difficulty": d["difficulty"],
            "needs_oven": d["needs_oven"],
            "needs_open_flame": d["needs_open_flame"],
            "needs_fridge": d["needs_fridge"],
            "needs_mixer": d["needs_mixer"],
            "needs_deep_fry": d["needs_deep_fry"],
            "dorm_friendly": d["dorm_friendly"],
            "dorm_status": d["dorm_status"],
            "tools_zh": d["tools_zh"],
            "is_festive": d["is_festive"],
            "festive_note": d["festive_note"],
            "planet_x": d["planet_x"],
            "planet_y": d["planet_y"],
            "scatter_jitter_x": d["scatter_jitter_x"],
            "scatter_jitter_y": d["scatter_jitter_y"],
            "ingredient_count": d["ingredient_count"],
            "ingredients": d["ingredients"],
            "dorm_steps_zh": d["dorm_steps_zh"],
            "flavor_evidence": d["flavor_evidence"],
        }

    def _compute_active_network(
        self,
        subset: list[dict],
        level: str,
        metric: str,
        min_cooccurrence: int,
    ) -> dict[str, Any]:
        is_ing = level == "ingredient"
        base = self.global_ingredient_network if is_ing else self.global_flavor_network
        key = "canonical_ingredients" if is_ing else "flavors"
        meta_map = self.ing_by_id if is_ing else self.flavor_by_id
        n_sub = len(subset)

        # Map precomputed global stats so global view preserves exact Fisher p & Lift
        global_edge_lookup = {
            tuple(sorted((e["source"], e["target"]))): e
            for e in base["edges"]
        }

        if n_sub == len(self.desserts):
            nodes = [
                {**n, "active_count": n["count"], "global_count": n["count"]}
                for n in base["nodes"]
            ]
            edges = [
                e for e in base["edges"] if e["raw_count"] >= min_cooccurrence
            ]
            return {
                "level": level,
                "metric": metric,
                "subset_count": n_sub,
                "nodes": nodes,
                "edges": edges,
            }

        item_sets: dict[str, set[int]] = {n["id"]: set() for n in base["nodes"]}
        for idx, d in enumerate(subset):
            for item_id in d.get(key, []):
                if item_id in item_sets:
                    item_sets[item_id].add(idx)

        edges: list[dict] = []
        if n_sub > 0:
            for u, v in combinations([n["id"] for n in base["nodes"]], 2):
                s1 = item_sets[u]
                s2 = item_sets[v]
                both = len(s1 & s2)
                if both < min_cooccurrence or both == 0:
                    continue
                n1, n2 = len(s1), len(s2)
                expected = (n1 * n2) / n_sub if n_sub > 0 else 0.0
                lift = (both / expected) if expected > 0 else 0.0
                pmi = math.log2(lift) if lift > 0 else 0.0
                g_edge = global_edge_lookup.get(tuple(sorted((u, v))))
                edges.append({
                    "source": u,
                    "target": v,
                    "raw_count": both,
                    "expected_count": round(expected, 2),
                    "lift": round(lift, 3),
                    "pmi": round(pmi, 3),
                    "global_lift": g_edge["lift"] if g_edge else round(lift, 3),
                    "fisher_p": g_edge["fisher_p"] if g_edge else 1.0,
                    "significant_05": g_edge["significant_05"] if g_edge else False,
                })

        nodes: list[dict] = []
        for n in base["nodes"]:
            nid = n["id"]
            act_cnt = len(item_sets[nid])
            incident = [e for e in edges if e["source"] == nid or e["target"] == nid]
            sort_key = (lambda e: (-e["raw_count"], -e["lift"])) if metric == "raw" else (lambda e: (-e["lift"], -e["raw_count"]))
            top_partners = [
                {
                    "id": e["target"] if e["source"] == nid else e["source"],
                    "name_zh": meta_map[e["target"] if e["source"] == nid else e["source"]]["name_zh"],
                    "raw_count": e["raw_count"],
                    "lift": e["lift"],
                }
                for e in sorted(incident, key=sort_key)[:3]
            ]
            nodes.append({
                "id": nid,
                "name_zh": n["name_zh"],
                "family": n["family"],
                "family_zh": n["family_zh"],
                "color": n["color"],
                "global_count": n["count"],
                "active_count": act_cnt,
                "count": act_cnt,
                "share": round(act_cnt / n_sub, 4) if n_sub > 0 else 0.0,
                "top_partners": top_partners,
                "top_partners_lift": n["top_partners_lift"],
                "top_partners_raw": n["top_partners_raw"],
            })

        return {
            "level": level,
            "metric": metric,
            "subset_count": n_sub,
            "nodes": nodes,
            "edges": edges,
        }

    def _build_dashboard(self, subset: list[dict]) -> dict[str, Any]:
        cont_counts = Counter(d["continent"] for d in subset)
        cont_dorm = Counter(d["continent"] for d in subset if d["dorm_friendly"])
        continent_bars = [
            {
                "id": c["id"],
                "name_zh": c["name_zh"],
                "color": c["color"],
                "count": cont_counts.get(c["id"], 0),
                "dorm_count": cont_dorm.get(c["id"], 0),
            }
            for c in self.continents_meta
        ]

        # Word cloud: merge flavors + top non-trivial Chinese ingredients
        term_entries: list[dict] = []
        f_cnt = Counter(f for d in subset for f in d["flavors"])
        for f in self.flavors_meta:
            cnt = f_cnt.get(f["id"], 0)
            if cnt > 0:
                term_entries.append({
                    "term": f["name_zh"],
                    "count": cnt,
                    "category": "flavor",
                    "color": f["color"],
                    "filter_type": "flavor",
                    "filter_id": f["id"],
                })

        ing_cnt = Counter(cid for d in subset for cid in d.get("canonical_ingredients", []))
        for im in CANONICAL_INGREDIENT_META:
            cnt = ing_cnt.get(im["id"], 0)
            if cnt > 0:
                term_entries.append({
                    "term": im["name_zh"],
                    "count": cnt,
                    "category": "ingredient",
                    "color": im["color"],
                    "filter_type": "ingredient",
                    "filter_id": im["id"],
                })

        term_entries.sort(key=lambda x: (-x["count"], x["term"]))
        # Deduplicate conceptually identical labels by preferring distinct terms up to 24
        word_cloud = term_entries[:24]

        n = len(subset)
        dorm_cnt = sum(1 for d in subset if d["dorm_friendly"])
        dorm_low_sugar_zone = sum(1 for d in subset if d["sweetness"] <= 3.3 and d["difficulty"] <= 2.6)
        avg_sw = round(sum(d["sweetness"] for d in subset) / n, 2) if n else 0.0
        avg_df = round(sum(d["difficulty"] for d in subset) / n, 2) if n else 0.0
        festive_cnt = sum(1 for d in subset if d["is_festive"])

        top_cont = max(continent_bars, key=lambda c: c["count"])
        top_flav_id, top_flav_num = f_cnt.most_common(1)[0] if f_cnt else (None, 0)
        top_flav_zh = self.flavor_by_id[top_flav_id]["name_zh"] if top_flav_id else "暂无"

        insights = [
            f"当前筛选共 {n} 款甜品，平均甜度 {avg_sw} 分、平均难度 {avg_df} 分；其中 {dorm_cnt} 款（{round(dorm_cnt/n*100,1) if n else 0}%）可在学生宿舍复刻。",
            f"散点图左下「低糖易做区（甜度≤3.3 & 难度≤2.6）」共有 {dorm_low_sugar_zone} 款甜品，适合轻量低负担手作。",
            f"当前子集集中分布于{top_cont['name_zh']}（{top_cont['count']} 款），高频风味为「{top_flav_zh}」（{top_flav_num} 款），含节庆款 {festive_cnt} 道。",
        ]

        return {
            "continent_bars": continent_bars,
            "dorm_friendly_count": dorm_cnt,
            "dorm_low_sugar_zone_count": dorm_low_sugar_zone,
            "festive_count": festive_cnt,
            "avg_sweetness": avg_sw,
            "avg_difficulty": avg_df,
            "word_cloud": word_cloud,
            "insights": insights,
        }

    def query_explore(self, query_params: dict[str, str]) -> dict[str, Any]:
        filters = {
            "countries": set(_parse_csv(query_params.get("countries"))),
            "continents": set(_parse_csv(query_params.get("continents"))),
            "flavors": _parse_csv(query_params.get("flavors")),
            "flavor_mode": query_params.get("flavor_mode", "and").lower(),
            "ingredients": _parse_csv(query_params.get("ingredients")),
            "dorm_friendly": _parse_bool(query_params.get("dorm_friendly")),
            "dorm_status": set(_parse_csv(query_params.get("dorm_status"))),
            "festive_only": _parse_bool(query_params.get("festive_only")),
            "needs_fridge": _parse_bool(query_params.get("needs_fridge")),
            "needs_open_flame": _parse_bool(query_params.get("needs_open_flame")),
            "sweetness_min": _parse_float(query_params.get("sweetness_min"), 1.0),
            "sweetness_max": _parse_float(query_params.get("sweetness_max"), 5.0),
            "difficulty_min": _parse_float(query_params.get("difficulty_min"), 1.0),
            "difficulty_max": _parse_float(query_params.get("difficulty_max"), 5.0),
            "search": (query_params.get("search") or "").strip().lower(),
        }
        metric = query_params.get("metric", "lift").lower()
        if metric not in ("lift", "raw", "pmi"):
            metric = "lift"
        network_level = query_params.get("network_level", "flavor").lower()
        if network_level not in ("flavor", "ingredient"):
            network_level = "flavor"
        min_cooc = max(1, _parse_int(query_params.get("min_cooccurrence"), 1))

        # 1. Base matches (all filters EXCEPT country) -> powers map markers so other countries remain clickable
        non_country_matches = [d for d in self.desserts if self._matches_non_country_filters(d, filters)]

        # Build country aggregation from non_country_matches
        country_buckets: dict[str, list[dict]] = {}
        for d in non_country_matches:
            country_buckets.setdefault(d["country_en"], []).append(d)

        map_countries: list[dict] = []
        for c in self.countries_list:
            ce = c["country_en"]
            items = country_buckets.get(ce, [])
            if not items:
                continue
            map_countries.append({
                "country_en": ce,
                "country_zh": c["country_zh"],
                "country_iso": c["country_iso"],
                "continent": c["continent"],
                "continent_zh": c["continent_zh"],
                "has_polygon": c["has_polygon"],
                "coords": c["coords"],
                "count": len(items),
                "dorm_friendly_count": sum(1 for x in items if x["dorm_friendly"]),
                "festive_count": sum(1 for x in items if x["is_festive"]),
                "selected": ce in filters["countries"],
                "top_desserts": [
                    {
                        "id": x["id"],
                        "name_zh": x["name_zh"],
                        "name_en": x["name_en"],
                        "sweetness": x["sweetness"],
                        "difficulty": x["difficulty"],
                        "dorm_friendly": x["dorm_friendly"],
                        "dorm_status": x["dorm_status"],
                        "is_festive": x["is_festive"],
                        "flavors": x["flavors"],
                        "dominant_color": x["dominant_color"],
                    }
                    for x in items
                ],
            })

        # 2. Apply country filter for the rest of the workspace
        if filters["countries"]:
            filtered = [d for d in non_country_matches if d["country_en"] in filters["countries"]]
        else:
            filtered = non_country_matches

        flavor_network = self._compute_active_network(filtered, network_level, metric, min_cooc)
        dashboard = self._build_dashboard(filtered)

        return {
            "total_count": len(self.desserts),
            "filtered_count": len(filtered),
            "desserts": [self._serialize_summary(d) for d in filtered],
            "map_countries": map_countries,
            "flavor_network": flavor_network,
            "dashboard": dashboard,
        }

    def get_dessert_detail(self, dessert_id: str) -> dict[str, Any] | None:
        d = self.desserts_by_id.get(dessert_id)
        if not d:
            return None
        return {
            **self._serialize_summary(d),
            "instructions_en": d["instructions_en"],
            "thumb_url": d["thumb_url"],
            "source_url": d["source_url"],
            "tags": d["tags"],
        }

    def compare_desserts(self, id_a: str, id_b: str) -> dict[str, Any] | None:
        a = self.desserts_by_id.get(id_a)
        b = self.desserts_by_id.get(id_b)
        if not a or not b:
            return None

        fa = set(a["flavors"])
        fb = set(b["flavors"])
        shared_f = sorted(fa & fb)
        only_a_f = sorted(fa - fb)
        only_b_f = sorted(fb - fa)
        union_f = fa | fb
        jaccard = round(len(shared_f) / len(union_f), 3) if union_f else 0.0

        ing_a = {x["name_zh"] for x in a["ingredients"]}
        ing_b = {x["name_zh"] for x in b["ingredients"]}
        shared_ing = sorted(ing_a & ing_b)

        def _fmt_f(fid: str) -> dict:
            m = self.flavor_by_id[fid]
            return {"id": fid, "name_zh": m["name_zh"], "family": m["family"], "color": m["color"]}

        # Embedded mini flavor network for A vs B
        mini_nodes = []
        for fid in sorted(union_f):
            m = self.flavor_by_id[fid]
            owner = "both" if (fid in fa and fid in fb) else ("a" if fid in fa else "b")
            mini_nodes.append({
                "id": fid,
                "name_zh": m["name_zh"],
                "family": m["family"],
                "color": m["color"],
                "owner": owner,
            })

        mini_edges = []
        shared_edges = []
        global_edge_lookup = {
            tuple(sorted((e["source"], e["target"]))): e
            for e in self.global_flavor_network["edges"]
        }
        for u, v in combinations(sorted(union_f), 2):
            in_a = (u in fa and v in fa)
            in_b = (u in fb and v in fb)
            if not (in_a or in_b):
                continue
            ge = global_edge_lookup.get(tuple(sorted((u, v))))
            shared_by = "both" if (in_a and in_b) else ("a" if in_a else "b")
            edge_obj = {
                "source": u,
                "target": v,
                "shared_by": shared_by,
                "global_lift": ge["lift"] if ge else 1.0,
                "global_raw": ge["raw_count"] if ge else 1,
            }
            mini_edges.append(edge_obj)
            if shared_by == "both":
                shared_edges.append([u, v])

        # Generate clear data-driven comparison advice
        adv_parts = []
        if a["dorm_friendly"] != b["dorm_friendly"]:
            easier = a if a["dorm_friendly"] else b
            harder = b if a["dorm_friendly"] else a
            adv_parts.append(f"宿舍复刻首选「{easier['name_zh']}」（免烤箱可做），「{harder['name_zh']}」需{'油炸' if harder['needs_deep_fry'] else '烤箱'}。")
        elif a["dorm_friendly"] and b["dorm_friendly"]:
            easiest = a if a["difficulty"] <= b["difficulty"] else b
            adv_parts.append(f"两款均支持宿舍复刻，其中「{easiest['name_zh']}」难度更低（{easiest['difficulty']} 分 vs {max(a['difficulty'], b['difficulty'])} 分）。")
        else:
            adv_parts.append("两款均需家用厨房烘焙或油炸设备。")

        sw_diff = abs(a["sweetness"] - b["sweetness"])
        if sw_diff >= 0.4:
            lighter = a if a["sweetness"] < b["sweetness"] else b
            adv_parts.append(f"控糖优选「{lighter['name_zh']}」（甜度低 {sw_diff:.1f} 分）。")
        else:
            adv_parts.append("两款甜度接近，可依据风味偏好挑选。")

        if shared_f:
            shared_names = "、".join(self.flavor_by_id[fid]["name_zh"] for fid in shared_f)
            adv_parts.append(f"风味交集为「{shared_names}」（Jaccard 相似度 {jaccard:.2f}），可共用部分基础风味原料。")
        else:
            adv_parts.append("两者风味路径完全互补，适合一次体验两种截然不同的地域甜点。")

        return {
            "a": self._serialize_summary(a),
            "b": self._serialize_summary(b),
            "shared_flavors": [_fmt_f(fid) for fid in shared_f],
            "only_a_flavors": [_fmt_f(fid) for fid in only_a_f],
            "only_b_flavors": [_fmt_f(fid) for fid in only_b_f],
            "shared_ingredients": shared_ing,
            "jaccard_similarity": jaccard,
            "shared_edges": shared_edges,
            "mini_network": {"nodes": mini_nodes, "edges": mini_edges},
            "recommendation_zh": "".join(adv_parts),
        }
