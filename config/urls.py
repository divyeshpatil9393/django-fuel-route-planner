from django.urls import path
from fuel.views import plan_route, health, demo

urlpatterns = [
    path("", demo),
    path("api/health/", health),
    path("api/route/", plan_route),
]
