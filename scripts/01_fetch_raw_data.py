"""Fetch real dessert recipes from TheMealDB and world TopoJSON assets from npm."""

from __future__ import annotations

import argparse
import io
import json
import sys
import tarfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
FRONTEND_LIB_DIR = ROOT / "frontend" / "lib"

THEMEALDB_FILTER_URL = "https://www.themealdb.com/api/json/v1/1/filter.php?c=Dessert"
THEMEALDB_LOOKUP_URL = "https://www.themealdb.com/api/json/v1/1/lookup.php?i={meal_id}"


def fetch_json_with_retry(url: str, timeout: int = 12, retries: int = 3) -> dict:
    """Fetch JSON from URL with simple exponential backoff."""
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            resp = requests.get(url, timeout=timeout)
            resp.raise_for_status()
            return resp.json()
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if attempt < retries - 1:
                time.sleep(0.5 * (2**attempt))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}") from last_err


def fetch_all_desserts(force: bool = False) -> Path:
    """Download all Dessert category recipes from TheMealDB."""
    out_path = RAW_DIR / "themealdb_desserts_raw.json"
    if out_path.exists() and not force:
        existing = json.loads(out_path.read_text(encoding="utf-8"))
        meals = existing.get("meals", []) if isinstance(existing, dict) else existing
        if len(meals) >= 80:
            print(f"[cache] Reusing {out_path} ({len(meals)} meals)")
            return out_path

    listing = fetch_json_with_retry(THEMEALDB_FILTER_URL)
    stubs = listing.get("meals") or []
    meal_ids = [m["idMeal"] for m in stubs if m.get("idMeal")]
    print(f"[fetch] Found {len(meal_ids)} dessert IDs on TheMealDB. Fetching details...")

    details: list[dict] = []
    failed_ids: list[str] = []

    def _lookup(mid: str) -> tuple[str, dict | None]:
        data = fetch_json_with_retry(THEMEALDB_LOOKUP_URL.format(meal_id=mid))
        items = data.get("meals") or []
        return mid, (items[0] if items else None)

    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = {pool.submit(_lookup, mid): mid for mid in meal_ids}
        for fut in as_completed(futures):
            mid = futures[fut]
            try:
                _, item = fut.result()
                if item:
                    details.append(item)
                else:
                    failed_ids.append(mid)
            except Exception as exc:  # noqa: BLE001
                print(f"[warn] Meal {mid} lookup failed: {exc}", file=sys.stderr)
                failed_ids.append(mid)

    details.sort(key=lambda x: str(x.get("strMeal", "")).lower())
    payload = {
        "source": "TheMealDB Public API (category=Dessert)",
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
        "count": len(details),
        "failed_ids": failed_ids,
        "meals": details,
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[saved] {out_path} -> {len(details)} desserts (failed: {len(failed_ids)})")
    return out_path


def extract_from_npm_tarball(package_name: str, target_member_suffix: str, dest_path: Path, force: bool = False) -> Path:
    """Download an npm package tarball and extract a specific file."""
    if dest_path.exists() and not force and dest_path.stat().st_size > 1000:
        print(f"[cache] Reusing {dest_path} ({dest_path.stat().st_size} bytes)")
        return dest_path

    meta = fetch_json_with_retry(f"https://registry.npmjs.org/{package_name}/latest")
    tarball_url = meta["dist"]["tarball"]
    version = meta.get("version", "unknown")
    print(f"[fetch] {package_name}@{version} <- {tarball_url}")

    resp = requests.get(tarball_url, timeout=30)
    resp.raise_for_status()

    extracted_bytes: bytes | None = None
    with tarfile.open(fileobj=io.BytesIO(resp.content), mode="r:gz") as tf:
        for member in tf.getmembers():
            norm_name = member.name.replace("\\", "/")
            if norm_name.endswith(target_member_suffix) and member.isfile():
                fh = tf.extractfile(member)
                if fh is not None:
                    extracted_bytes = fh.read()
                    break

    if extracted_bytes is None:
        raise RuntimeError(f"Could not find {target_member_suffix} in {package_name}@{version}")

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    dest_path.write_bytes(extracted_bytes)
    print(f"[saved] {dest_path} ({len(extracted_bytes)} bytes)")
    return dest_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch TheMealDB desserts and npm world map assets.")
    parser.add_argument("--force", action="store_true", help="Re-download even if cached locally.")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    FRONTEND_LIB_DIR.mkdir(parents=True, exist_ok=True)

    desserts_path = fetch_all_desserts(force=args.force)
    world_path = extract_from_npm_tarball(
        "world-atlas",
        "countries-110m.json",
        RAW_DIR / "world-110m.json",
        force=args.force,
    )
    topo_path = extract_from_npm_tarball(
        "topojson-client",
        "dist/topojson-client.min.js",
        FRONTEND_LIB_DIR / "topojson-client.min.js",
        force=args.force,
    )

    # Validate JSON files
    desserts_data = json.loads(desserts_path.read_text(encoding="utf-8"))
    world_data = json.loads(world_path.read_text(encoding="utf-8"))
    geoms = world_data.get("objects", {}).get("countries", {}).get("geometries", [])
    print(f"[verify] Desserts loaded: {len(desserts_data['meals'])}; World geometries: {len(geoms)}; topojson JS: {topo_path.stat().st_size} bytes")


if __name__ == "__main__":
    main()
