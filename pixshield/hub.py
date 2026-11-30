from django.shortcuts import render
from django.views.decorators.http import require_GET

@require_GET
def hub(request):
    return render(request,"pixshield/hub.html")
