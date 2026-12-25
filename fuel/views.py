import json
from pathlib import Path
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from fuel.data import resolve, source_label
from fuel.routing import road_route
from fuel.planner import fuel_plan

def health(request):
    return JsonResponse({"status": "ok"})

def demo(request):
    return HttpResponse(Path(__file__).with_name("demo.html").read_text(encoding="utf-8"))

@csrf_exempt
@require_POST
def plan_route(request):
    try:
        body = json.loads(request.body)
        if not isinstance(body, dict):
            raise ValueError("JSON object required.")
        start_label, finish_label = body.get("start"),body.get("finish")
        start, finish = resolve(start_label),resolve(finish_label)
        route = road_route(start,finish)
        result = fuel_plan(start,route)
        if source_label() == "synthetic_demo":
            result["assumptions"][1] = "DEMO ONLY: prices and fuel stops are fictional, not real fuel stations or prices."
        return JsonResponse({"start":start_label,"finish":finish_label,
            **result,"data_source":source_label(),"route_geojson":route["geometry"]})
    except (ValueError, TypeError) as exc:
        return JsonResponse({"error":str(exc)}, status=400)
    except RuntimeError as exc:
        return JsonResponse({"error":str(exc)}, status=503)
