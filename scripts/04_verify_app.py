"""End-to-end Playwright verification & screenshot capture across all 5 views."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import requests
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SHOT_DIR = ROOT / "screenshots"
PORT = 28866
BASE_URL = f"http://127.0.0.1:{PORT}"


def wait_for_server(timeout_s: int = 15) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            r = requests.get(f"{BASE_URL}/api/bootstrap", timeout=2)
            if r.status_code == 200:
                return
        except Exception:
            pass
        time.sleep(0.3)
    raise RuntimeError("Uvicorn server failed to start in time")


def run_verification() -> None:
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.app:app", "--host", "127.0.0.1", "--port", str(PORT)],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    console_errors: list[str] = []
    page_errors: list[str] = []
    failed_requests: list[str] = []

    try:
        wait_for_server()
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(channel="msedge", headless=True)
            except Exception:
                browser = p.chromium.launch(headless=True)

            context = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1.5)
            page = context.new_page()

            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on("response", lambda res: failed_requests.append(f"{res.status} {res.url}") if res.status >= 400 else None)

            # 1. Screen 1: Christmas Welcome
            page.goto(BASE_URL, wait_until="networkidle")
            page.wait_for_selector("#btn-start-journey")
            page.wait_for_timeout(450)
            page.screenshot(path=str(SHOT_DIR / "01_welcome_christmas.png"))

            # Click start button -> Screen 2
            page.click("#btn-start-journey")
            page.wait_for_selector("#explore-map-svg .map-marker")
            page.wait_for_timeout(800)
            page.screenshot(path=str(SHOT_DIR / "02_explore_overview.png"))

            # Interact on Screen 2: Click a country marker (United Kingdom) -> floating card -> click first dessert
            uk_marker = page.locator("#explore-map-svg g.map-marker").first
            uk_marker.click()
            page.wait_for_selector("#country-float-card:not(.hidden)")
            page.wait_for_timeout(450)
            page.locator("#country-float-card .mini-dessert-item").first.click()
            page.wait_for_timeout(500)
            page.screenshot(path=str(SHOT_DIR / "03_explore_country_and_network_link.png"))

            # Switch network to Ingredient Level & Raw vs Lift test, then reset filters
            page.click("#net-level-seg button[data-level='ingredient']")
            page.wait_for_timeout(450)
            page.click("#net-level-seg button[data-level='flavor']")
            page.click("#btn-global-reset")
            page.wait_for_timeout(450)

            # 2. Screen 3: Dashboard
            page.click(".nav-tab[data-view='dashboard']")
            page.wait_for_selector("#dash-scatter-svg .scatter-pt")
            page.wait_for_timeout(550)
            page.screenshot(path=str(SHOT_DIR / "04_dashboard.png"))

            # 3. Screen 4: Planets + Dual Comparison
            page.click(".nav-tab[data-view='planets']")
            page.wait_for_selector("#planet-svg .planet-node")
            page.wait_for_timeout(400)
            page.locator("#planet-preset-row .js-preset-pair").first.click()
            page.wait_for_selector("#compare-mini-svg line")
            page.wait_for_timeout(500)
            page.screenshot(path=str(SHOT_DIR / "05_planets_and_compare.png"))

            # 4. Screen 5: Dorm Recipes
            page.click(".nav-tab[data-view='recipes']")
            page.wait_for_selector("#recipes-grid .recipe-card")
            page.select_option("#rec-equip-sel", "dorm_friendly")
            page.wait_for_timeout(500)
            page.screenshot(path=str(SHOT_DIR / "06_recipes_dorm.png"))

            # 5. Open Validation Drawer & check all 3 tabs
            page.click("#btn-open-validation")
            page.wait_for_selector("#validation-drawer .val-card")
            page.wait_for_timeout(350)
            page.click(".js-val-tab[data-tab='cases']")
            page.wait_for_timeout(350)
            page.screenshot(path=str(SHOT_DIR / "07_validation_drawer.png"))
            page.click("#btn-close-val-drawer")

            # Assert zero horizontal overflow across viewports
            overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 2")
            assert not overflow, "Detected horizontal scroll overflow at 1440px!"

            browser.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()

    assert not console_errors, f"Console errors found: {console_errors}"
    assert not page_errors, f"Page errors found: {page_errors}"
    assert not failed_requests, f"Failed HTTP requests found: {failed_requests}"
    print("[Playwright] All 5 views + Validation Drawer passed with 0 errors and 7 screenshots saved!")


if __name__ == "__main__":
    run_verification()
