from django.contrib import admin
from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter
from core import api

r = DefaultRouter()
for name in ["patients", "doctors", "appointments", "consultations", "bills"]:
    r.register(name, getattr(api, name.title()), basename=name)

urlpatterns = [path("admin/", admin.site.urls), path("api/login/", obtain_auth_token), path("api/", include(r.urls))]
