from django.urls import path
from . import views

app_name = 'telemetry'

urlpatterns = [
    path('dashboard/', views.telemetry_dashboard, name='telemetry_dashboard'),
    path('', views.telemetry_data_list, name='telemetry_data_list'),
    path('<uuid:data_id>/', views.telemetry_data_detail, name='telemetry_data_detail'),
    path('hardware/sensor-data/', views.hardware_sensor_data, name='hardware_sensor_data'),
    path('devices/register/', views.register_sensor_device, name='register_sensor_device'),
    path('devices/auto-register/', views.auto_register_device, name='auto_register_device'),
    path('devices/online-unassigned/', views.get_online_unassigned_devices, name='get_online_unassigned_devices'),
    path('devices/<str:device_id>/assign/', views.assign_device_to_facility, name='assign_device_to_facility'),
    path('devices/<str:device_id>/', views.delete_sensor_device, name='delete_sensor_device'),
    path('devices/', views.get_sensor_devices, name='get_sensor_devices'),
]