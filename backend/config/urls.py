from django.contrib import admin
from django.urls import include, path
from rest_framework.decorators import api_view, authentication_classes
from rest_framework.response import Response


@api_view(["GET"])
@authentication_classes([])
# El endpoint de salud permite comprobar el proceso sin exigir una cuenta de Supabase.
def health(request):
    return Response({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", health),
    path("api/v1/", include("api.urls")),
]
