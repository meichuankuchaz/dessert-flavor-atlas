"""Starlette web application serving REST analytics APIs and static frontend."""

from __future__ import annotations

from pathlib import Path

from starlette.applications import Starlette
from starlette.responses import FileResponse, JSONResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from backend.analytics_engine import DessertAnalyticsEngine

ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT / "frontend"

engine = DessertAnalyticsEngine()


async def index_page(request):  # noqa: ANN001
    return FileResponse(FRONTEND_DIR / "index.html")


async def api_bootstrap(request):  # noqa: ANN001
    return JSONResponse(engine.get_bootstrap())


async def api_world_map(request):  # noqa: ANN001
    return JSONResponse(engine.get_world_map())


async def api_explore(request):  # noqa: ANN001
    params = dict(request.query_params)
    return JSONResponse(engine.query_explore(params))


async def api_dessert_detail(request):  # noqa: ANN001
    did = request.path_params["dessert_id"]
    detail = engine.get_dessert_detail(did)
    if detail is None:
        return JSONResponse({"error": f"Dessert {did} not found"}, status_code=404)
    return JSONResponse(detail)


async def api_compare(request):  # noqa: ANN001
    id_a = request.query_params.get("id_a", "").strip()
    id_b = request.query_params.get("id_b", "").strip()
    if not id_a or not id_b:
        return JSONResponse({"error": "Both id_a and id_b query parameters are required"}, status_code=400)
    res = engine.compare_desserts(id_a, id_b)
    if res is None:
        return JSONResponse({"error": "One or both dessert IDs were not found"}, status_code=404)
    return JSONResponse(res)


async def api_validation(request):  # noqa: ANN001
    return JSONResponse(engine.get_validation())


async def favicon(request):  # noqa: ANN001
    return Response(status_code=204)


routes = [
    Route("/", endpoint=index_page, methods=["GET"]),
    Route("/favicon.ico", endpoint=favicon, methods=["GET"]),
    Route("/api/bootstrap", endpoint=api_bootstrap, methods=["GET"]),
    Route("/api/world-map", endpoint=api_world_map, methods=["GET"]),
    Route("/api/explore", endpoint=api_explore, methods=["GET"]),
    Route("/api/desserts/{dessert_id}", endpoint=api_dessert_detail, methods=["GET"]),
    Route("/api/compare", endpoint=api_compare, methods=["GET"]),
    Route("/api/validation", endpoint=api_validation, methods=["GET"]),
    Mount("/css", app=StaticFiles(directory=FRONTEND_DIR / "css"), name="css"),
    Mount("/js", app=StaticFiles(directory=FRONTEND_DIR / "js"), name="js"),
    Mount("/lib", app=StaticFiles(directory=FRONTEND_DIR / "lib"), name="lib"),
]

app = Starlette(debug=False, routes=routes)
