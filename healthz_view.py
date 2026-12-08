# Add this to your urls.py: path("healthz", healthz)
from django.http import HttpResponse


def healthz(request):
    return HttpResponse("ok")
