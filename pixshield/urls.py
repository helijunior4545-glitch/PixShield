from django.urls import path
from .views import home, analyze_api
from .studio import studio, studio_api
urlpatterns = [path("",studio),path("inspector/",home),path("api/analyze/",analyze_api),path("api/studio/",studio_api)]
