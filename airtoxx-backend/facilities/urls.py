from django.urls import path
from . import views
from .iqair_views import iqair_states, iqair_cities, iqair_city_data, iqair_nearest

app_name = 'facilities'

urlpatterns = [
    # IQAir API proxy endpoints
    path('iqair/states/', iqair_states, name='iqair_states'),
    path('iqair/cities/', iqair_cities, name='iqair_cities'),
    path('iqair/city-data/', iqair_city_data, name='iqair_city_data'),
    path('iqair/nearest/', iqair_nearest, name='iqair_nearest'),
    
    # Zone endpoints
    path('zones/', views.zone_list, name='zone_list'),
    path('zones/<str:zone_id>/', views.zone_detail, name='zone_detail'),
    
    # Facility endpoints
    path('', views.facility_list, name='facility_list'),
    path('<str:facility_id>/', views.facility_detail, name='facility_detail'),
]