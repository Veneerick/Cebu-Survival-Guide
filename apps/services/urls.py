from django.urls import path
from . import views

app_name = 'services'

urlpatterns = [
    path('', views.services, name='services'),
    path('places/', views.places, name='places'),
    path('places/<slug:slug>/', views.place_detail, name='place'),
]
