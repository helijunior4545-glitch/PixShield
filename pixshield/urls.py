from django.urls import path
from .views import home, analyze_api
urlpatterns = [path("",home),path("api/analyze/",analyze_api)]
