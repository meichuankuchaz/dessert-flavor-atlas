"""Automated tests for Dessert Analytics Engine and Starlette REST APIs."""

from __future__ import annotations

import sys
from pathlib import Path

from starlette.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.app import app  # noqa: E402

client = TestClient(app)


def test_bootstrap_and_world_map() -> None:
    r = client.get("/api/bootstrap")
    assert r.status_code == 200
    data = r.json()
    assert data["total_count"] == 167
    assert len(data["flavors"]) == 12
    assert len(data["canonical_ingredients"]) == 16
    assert len(data["continents"]) == 6
    assert len(data["countries"]) == 44

    wm = client.get("/api/world-map")
    assert wm.status_code == 200
    assert len(wm.json()["objects"]["countries"]["geometries"]) == 177


def test_explore_filters_and_bidirectional_map() -> None:
    base = client.get("/api/explore?metric=lift&network_level=flavor").json()
    assert base["total_count"] == 167
    assert base["filtered_count"] == 167
    assert len(base["flavor_network"]["nodes"]) == 12

    # Country selection filters desserts but keeps all valid map countries clickable
    uk = client.get("/api/explore?countries=United%20Kingdom").json()
    assert uk["filtered_count"] == 28
    assert all(d["country_en"] == "United Kingdom" for d in uk["desserts"])
    assert len(uk["map_countries"]) == 44

    # Flavor AND vs OR filtering
    both_and = client.get("/api/explore?flavors=citrus,cheese&flavor_mode=and").json()
    both_or = client.get("/api/explore?flavors=citrus,cheese&flavor_mode=or").json()
    assert both_and["filtered_count"] == 8
    assert both_or["filtered_count"] > both_and["filtered_count"]
    assert all("citrus" in d["flavors"] and "cheese" in d["flavors"] for d in both_and["desserts"])

    # Ingredient network level & ingredient filter
    ing_net = client.get("/api/explore?network_level=ingredient&ingredients=ing_chocolate").json()
    assert len(ing_net["flavor_network"]["nodes"]) == 16
    assert ing_net["filtered_count"] > 0
    assert all("ing_chocolate" in d["canonical_ingredients"] for d in ing_net["desserts"])

    # Dorm friendly & sweetness/difficulty range
    dorm = client.get("/api/explore?dorm_friendly=true&sweetness_max=3.3&difficulty_max=2.6").json()
    assert dorm["filtered_count"] > 0
    assert all(d["dorm_friendly"] and d["sweetness"] <= 3.3 and d["difficulty"] <= 2.6 for d in dorm["desserts"])


def test_detail_and_compare_endpoints() -> None:
    d_ok = client.get("/api/desserts/52853")
    assert d_ok.status_code == 200
    detail = d_ok.json()
    assert detail["name_zh"] == "英式牛油果生巧慕斯"
    assert len(detail["flavor_evidence"]) > 0
    assert len(detail["instructions_en"]) > 20

    d_missing = client.get("/api/desserts/9999999")
    assert d_missing.status_code == 404

    cmp_ok = client.get("/api/compare?id_a=52853&id_b=53475")
    assert cmp_ok.status_code == 200
    c = cmp_ok.json()
    assert 0.0 <= c["jaccard_similarity"] <= 1.0
    assert len(c["shared_flavors"]) >= 2
    assert len(c["shared_edges"]) >= 1
    assert len(c["mini_network"]["nodes"]) > 0


def test_validation_endpoint_integrity() -> None:
    v = client.get("/api/validation")
    assert v.status_code == 200
    rep = v.json()["validation_report"]
    assert rep["validation_1_hygiene"]["cleaned_count"] == 167
    assert rep["validation_4_gold_audit"]["dorm_accuracy"] >= 0.9
    assert len(rep["ai_failure_cases"]) == 3
