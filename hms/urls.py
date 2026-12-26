from django.contrib import admin
from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter
from core import api

r = DefaultRouter()
for name in ["patients", "doctors", "appointments", "consultations", "bills"]:
    r.register(name, getattr(api, name.title()), basename=name)
for name, view in [("medicines", api.Medicines), ("labtests", api.LabTests), ("emergencies", api.Emergencies),
                   ("beds", api.Beds), ("notifications", api.Notifications), ("staff", api.Staff)]:
    r.register(name, view, basename=name)

urlpatterns = [path("admin/", admin.site.urls), path("api/login/", obtain_auth_token), path("api/me/", api.me), path("api/summary/", api.summary), path("api/", include(r.urls))]

from django.db import connection
from django.http import JsonResponse

def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return JsonResponse({"status": "ok"})

urlpatterns.append(path("api/health/", health))
