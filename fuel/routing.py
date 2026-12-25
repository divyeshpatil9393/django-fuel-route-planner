"""One OSRM road route request; all fuel calculations run locally."""
import os
from functools import lru_cache
import requests

@lru_cache(maxsize=64)
def road_route(start, finish):
    base = os.environ.get("ROUTER_URL", "https://router.project-osrm.org").rstrip("/")
    coordinates = f"{start[1]},{start[0]};{finish[1]},{finish[0]}"
    try:
        response = requests.get(f"{base}/route/v1/driving/{coordinates}",
                                params={"overview": "full", "geometries": "geojson", "steps": "false"},
                                headers={"User-Agent": "FuelRoutePlanner-educational-demo/1.0"}, timeout=18)
        response.raise_for_status()
        result = response.json()
        route = result["routes"][0]
        return {"distance_miles": route["distance"] / 1609.344,
                "duration_hours": route["duration"] / 3600,
                "geometry": route["geometry"]}
    except (requests.RequestException, ValueError, KeyError, IndexError) as exc:
        raise RuntimeError("Routing service unavailable or no drivable route found.") from exc
