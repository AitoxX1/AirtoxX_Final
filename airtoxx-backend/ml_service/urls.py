from django.urls import path
from . import views

app_name = 'ml_service'

urlpatterns = [
    path('predict/', views.predict_aqi, name='predict_aqi'),
    path('predict-xgb/', views.predict_xgb, name='predict_xgb'),
    path('fuzzy-predict/', views.fuzzy_predict, name='fuzzy_predict'),
    path('fuzzy-config/', views.fuzzy_config, name='fuzzy_config'),
    path('epa-summary/', views.epa_summary, name='epa_summary'),
    path('epa-predictions/', views.epa_predictions, name='epa_predictions'),
    path('anomaly/', views.detect_anomaly, name='detect_anomaly'),
    path('train/', views.train_models, name='train_models'),
    path('models/', views.ml_models_list, name='ml_models_list'),
    path('dashboard/', views.ml_dashboard, name='ml_dashboard'),
]