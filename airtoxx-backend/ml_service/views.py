from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from datetime import datetime, timedelta
import logging
import random
from accounts.authentication import CustomJWTAuthentication
from .models import MLModel, PredictionResult, AnomalyDetection, AQIForecast, FuzzyVariableConfig, FuzzyRuleConfig
from .serializers import (
    MLModelSerializer,
    PredictionResultSerializer,
    AnomalyDetectionSerializer,
    AQIForecastSerializer,
    AQIPredictionRequestSerializer,
    AnomalyDetectionRequestSerializer,
    FuzzyPredictionRequestSerializer,
    FuzzyPredictionResponseSerializer,
    FuzzyVariableConfigSerializer,
    FuzzyRuleConfigSerializer
)
from .inference import predict_aqi as real_predict_aqi, detect_anomalies as real_detect_anomalies
from .xgboost_trainer import train_aqi_prediction_model, train_anomaly_detection_model
from .fuzzy_predictor import predict_aqi_fuzzy, FUZZY_AVAILABLE, rebuild_fuzzy_system
from telemetry.models import GasReading

logger = logging.getLogger(__name__)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def predict_aqi(request):
    """
    Predict AQI for a facility using ML models.
    """
    auth = CustomJWTAuthentication()
    user, _ = auth.authenticate(request)
    
    if request.method == 'POST':
        serializer = AQIPredictionRequestSerializer(data=request.data)
        if serializer.is_valid():
            facility_id = serializer.validated_data['facility_id']
            prediction_hours = serializer.validated_data['prediction_hours']
            include_weather = serializer.validated_data['include_weather']
            include_historical = serializer.validated_data['include_historical']
            
            # Check if facility belongs to user's organization
            # EPA Authority and Super Admin can access any facility
            from facilities.models import IndustrialFacility
            if user.role in ['super_admin', 'epa_authority']:
                facility = IndustrialFacility.objects(
                    id=facility_id,
                    is_active=True
                ).first()
            else:
                facility = IndustrialFacility.objects(
                    id=facility_id,
                    organization_id=user.organization_id,
                    is_active=True
                ).first()
            
            if not facility:
                return Response({
                    'status': 'error',
                    'message': 'Facility not found or not accessible'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Get deployed AQI prediction model
            model = MLModel.objects(
                model_type='aqi_prediction',
                status='deployed'
            ).first()
            
            if not model:
                return Response({
                    'status': 'error',
                    'message': 'No deployed AQI prediction model found'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Get recent telemetry readings for this facility
            from telemetry.models import GasReading
            if user.role in ['super_admin', 'epa_authority']:
                facility_readings = GasReading.objects(
                    facility_id=facility_id
                )
            else:
                facility_readings = GasReading.objects(
                    facility_id=facility_id,
                    organization_id=user.organization_id
                )

            # Make real prediction using XGBoost
            predicted_aqi_values = real_predict_aqi(facility_readings, prediction_hours)
            if predicted_aqi_values is None:
                return Response({
                    'status': 'error',
                    'message': 'Insufficient sensor data or model not trained. Train the model first.'
                }, status=status.HTTP_400_BAD_REQUEST)

            predicted_categories = []
            for aqi in predicted_aqi_values:
                if aqi <= 50:
                    category = "Good"
                elif aqi <= 100:
                    category = "Moderate"
                elif aqi <= 150:
                    category = "Unhealthy for Sensitive Groups"
                elif aqi <= 200:
                    category = "Unhealthy"
                elif aqi <= 300:
                    category = "Very Unhealthy"
                else:
                    category = "Hazardous"
                predicted_categories.append(category)

            confidence_intervals = []
            for aqi in predicted_aqi_values:
                margin = max(5, int(aqi * 0.1))
                interval = {'lower': max(0, aqi - margin), 'upper': min(500, aqi + margin)}
                confidence_intervals.append(interval)
            
            # Create forecast record
            forecast = AQIForecast(
                facility_id=facility_id,
                organization_id=user.organization_id,
                forecast_horizon_hours=prediction_hours,
                forecast_base_time=datetime.utcnow(),
                predicted_aqi=predicted_aqi_values,
                predicted_aqi_category=predicted_categories,
                confidence_intervals=confidence_intervals,
                input_features={
                    'include_weather': include_weather,
                    'include_historical': include_historical,
                    'facility_type': facility.facility_type,
                    'location': f"{facility.latitude}, {facility.longitude}"
                },
                model_id=str(model.id),
                model_version=model.model_version,
                forecast_accuracy=model.accuracy or 0.85,
                confidence_level='high' if (model.accuracy or 0.85) > 0.8 else 'medium'
            )
            forecast.save()
            
            # Increment model usage
            model.increment_usage()
            
            # Log the prediction
            logger.info(f"AQI prediction made for facility {facility_id} by user {user.email}")
            
            return Response({
                'status': 'success',
                'message': 'AQI prediction completed successfully',
                'data': AQIForecastSerializer(forecast).data
            }, status=status.HTTP_201_CREATED)
        
        return Response({
            'status': 'error',
            'message': 'Invalid request data',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    elif request.method == 'GET':
        # EPA Authority and Super Admin can see all forecasts
        if user.role in ['super_admin', 'epa_authority']:
            forecasts = AQIForecast.objects().order_by('-forecast_timestamp').limit(50)
        else:
            forecasts = AQIForecast.objects(
                organization_id=user.organization_id
            ).order_by('-forecast_timestamp').limit(50)
        
        serializer = AQIForecastSerializer(forecasts, many=True)
        return Response({
            'status': 'success',
            'count': len(forecasts),
            'data': serializer.data
        })


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def detect_anomaly(request):
    """
    Detect anomalies in sensor data using ML models.
    """
    auth = CustomJWTAuthentication()
    user, _ = auth.authenticate(request)
    
    if request.method == 'POST':
        serializer = AnomalyDetectionRequestSerializer(data=request.data)
        if serializer.is_valid():
            facility_id = serializer.validated_data['facility_id']
            sensor_node_id = serializer.validated_data['sensor_node_id']
            detection_window_hours = serializer.validated_data['detection_window_hours']
            sensitivity = serializer.validated_data['sensitivity']
            
            # Check if facility belongs to user's organization
            # EPA Authority and Super Admin can access any facility
            from facilities.models import IndustrialFacility
            if user.role in ['super_admin', 'epa_authority']:
                facility = IndustrialFacility.objects(
                    id=facility_id,
                    is_active=True
                ).first()
            else:
                facility = IndustrialFacility.objects(
                    id=facility_id,
                    organization_id=user.organization_id,
                    is_active=True
                ).first()
            
            if not facility:
                return Response({
                    'status': 'error',
                    'message': 'Facility not found or not accessible'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Get deployed anomaly detection model
            model = MLModel.objects(
                model_type='anomaly_detection',
                status='deployed'
            ).first()
            
            if not model:
                return Response({
                    'status': 'error',
                    'message': 'No deployed anomaly detection model found'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Get recent telemetry readings for this facility
            from telemetry.models import GasReading
            window_start = datetime.utcnow() - timedelta(hours=detection_window_hours)
            if user.role in ['super_admin', 'epa_authority']:
                recent_readings = GasReading.objects(
                    facility_id=facility_id,
                    timestamp__gte=window_start
                ).order_by('-timestamp')[:200]
            else:
                recent_readings = GasReading.objects(
                    facility_id=facility_id,
                    organization_id=user.organization_id,
                    timestamp__gte=window_start
                ).order_by('-timestamp')[:200]

            # Run real anomaly detection using IsolationForest
            detected_anomalies_list, total_readings = real_detect_anomalies(recent_readings)
            detected_anomalies = []

            if detected_anomalies_list is None:
                return Response({
                    'status': 'error',
                    'message': 'Anomaly detection model not trained. Train the model first.'
                }, status=status.HTTP_400_BAD_REQUEST)

            for anomaly_data in detected_anomalies_list:
                anomaly = AnomalyDetection(
                    facility_id=facility_id,
                    organization_id=user.organization_id,
                    sensor_node_id=sensor_node_id,
                    anomaly_type='spike',
                    severity_score=anomaly_data['severity'],
                    anomaly_score=anomaly_data['anomaly_score'],
                    anomaly_start_time=anomaly_data['timestamp'],
                    affected_parameters=['pm25', 'pm10', 'co', 'no2', 'tvoc'],
                    baseline_values={'pm25': 35, 'pm10': 75, 'co': 5, 'no2': 40, 'tvoc': 0.5},
                    actual_values={
                        'pm25': anomaly_data['pm25'] or 0,
                        'co': anomaly_data['co'] or 0,
                        'no2': anomaly_data['no2'] or 0,
                        'tvoc': anomaly_data['tvoc'] or 0,
                    },
                    potential_causes=['Sensor reading deviation', 'Environmental anomaly'],
                    recommended_actions=['Review sensor readings', 'Check equipment status'],
                    detection_method='machine_learning'
                )
                anomaly.save()
                detected_anomalies.append(anomaly)

            # Increment model usage
            model.increment_usage()
            
            # Log the detection
            logger.info(f"Anomaly detection performed for facility {facility_id} by user {user.email}")
            
            return Response({
                'status': 'success',
                'message': f'Anomaly detection completed. Found {len(detected_anomalies)} anomalies.',
                'data': {
                    'anomalies_count': len(detected_anomalies),
                    'anomalies': AnomalyDetectionSerializer(detected_anomalies, many=True).data,
                    'detection_summary': {
                        'facility_id': facility_id,
                        'sensor_node_id': sensor_node_id,
                        'detection_window_hours': detection_window_hours,
                        'sensitivity': sensitivity,
                        'model_used': model.model_name,
                        'detection_timestamp': datetime.utcnow().isoformat()
                    }
                }
            }, status=status.HTTP_201_CREATED)
        
        return Response({
            'status': 'error',
            'message': 'Invalid request data',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    elif request.method == 'GET':
        # EPA Authority and Super Admin can see all anomalies
        if user.role in ['super_admin', 'epa_authority']:
            anomalies = AnomalyDetection.objects().order_by('-detection_timestamp').limit(50)
        else:
            anomalies = AnomalyDetection.objects(
                organization_id=user.organization_id
            ).order_by('-detection_timestamp').limit(50)
        
        serializer = AnomalyDetectionSerializer(anomalies, many=True)
        return Response({
            'status': 'success',
            'count': len(anomalies),
            'data': serializer.data
        })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def train_models(request):
    """Train or retrain ML models on historical sensor data."""
    auth = CustomJWTAuthentication()
    user, _ = auth.authenticate(request)

    if user.role not in ['super_admin', 'epa_authority']:
        return Response({'status': 'error', 'message': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

    from telemetry.models import GasReading

    model_type = request.data.get('model_type', 'aqi_prediction')
    all_readings = GasReading.objects()

    results = {}

    if model_type in ['aqi_prediction', 'all']:
        aqi_metrics = train_aqi_prediction_model(all_readings)
        if aqi_metrics:
            import uuid
            model = MLModel.objects(model_type='aqi_prediction', status='deployed').first()
            if not model:
                model = MLModel(
                    id=str(uuid.uuid4()),
                    model_name='AQI Prediction Model (XGBoost)',
                    model_type='aqi_prediction',
                    model_version=f'v1_{datetime.utcnow().strftime("%Y%m%d%H%M%S")}',
                    status='deployed',
                    deployment_date=datetime.utcnow(),
                    created_at=datetime.utcnow(),
                )
            model.accuracy = aqi_metrics['r2']
            model.rmse = aqi_metrics['rmse']
            model.mae = aqi_metrics['mae']
            model.training_data_size = aqi_metrics['training_samples']
            model.feature_count = len(aqi_metrics.get('feature_names', [])) or 12
            model.status = 'deployed'
            model.updated_at = datetime.utcnow()
            model.save()
            results['aqi_prediction'] = aqi_metrics

    if model_type in ['anomaly_detection', 'all']:
        anomaly_metrics = train_anomaly_detection_model(all_readings)
        if anomaly_metrics:
            import uuid
            model = MLModel.objects(model_type='anomaly_detection', status='deployed').first()
            if not model:
                model = MLModel(
                    id=str(uuid.uuid4()),
                    model_name='Anomaly Detection Model (IsolationForest)',
                    model_type='anomaly_detection',
                    model_version=f'v1_{datetime.utcnow().strftime("%Y%m%d%H%M%S")}',
                    status='deployed',
                    deployment_date=datetime.utcnow(),
                    created_at=datetime.utcnow(),
                )
            model.training_data_size = anomaly_metrics['training_samples']
            model.status = 'deployed'
            model.updated_at = datetime.utcnow()
            model.save()
            results['anomaly_detection'] = anomaly_metrics

    return Response({
        'status': 'success',
        'message': f'Training completed for {model_type}',
        'results': results
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def ml_models_list(request):
    """
    List available ML models.
    """
    auth = CustomJWTAuthentication()
    user, _ = auth.authenticate(request)
    
    # Get all ML models (not organization-specific as they're shared)
    models = MLModel.objects().order_by('-created_at')
    
    serializer = MLModelSerializer(models, many=True)
    return Response({
        'status': 'success',
        'count': len(models),
        'data': serializer.data
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def ml_dashboard(request):
    """
    Get ML service dashboard data.
    """
    auth = CustomJWTAuthentication()
    user, _ = auth.authenticate(request)
    
    
    # EPA Authority and Super Admin see all data; others see only their org
    if user.role in ['super_admin', 'epa_authority']:
        prediction_count = PredictionResult.objects().count()
        anomaly_count = AnomalyDetection.objects().count()
        forecast_count = AQIForecast.objects().count()
        
        recent_predictions = PredictionResult.objects().order_by('-prediction_timestamp').limit(5)
        recent_anomalies = AnomalyDetection.objects().order_by('-detection_timestamp').limit(5)
        recent_forecasts = AQIForecast.objects().order_by('-forecast_timestamp').limit(5)
        org_id = 'all'
    else:
        org_id = user.organization_id
        prediction_count = PredictionResult.objects(organization_id=org_id).count()
        anomaly_count = AnomalyDetection.objects(organization_id=org_id).count()
        forecast_count = AQIForecast.objects(organization_id=org_id).count()
        
        recent_predictions = PredictionResult.objects(
            organization_id=org_id
        ).order_by('-prediction_timestamp').limit(5)
        
        recent_anomalies = AnomalyDetection.objects(
            organization_id=org_id
        ).order_by('-detection_timestamp').limit(5)
        
        recent_forecasts = AQIForecast.objects(
            organization_id=org_id
        ).order_by('-forecast_timestamp').limit(5)
    
    # Get active models
    active_models = MLModel.objects(status='deployed').count()
    
    # Get models by type
    model_stats = {}
    for model_type, label in MLModel.model_type.choices:
        count = MLModel.objects(model_type=model_type).count()
        deployed = MLModel.objects(model_type=model_type, status='deployed').count()
        model_stats[model_type] = {
            'total': count,
            'deployed': deployed
        }
    
    return Response({
        'status': 'success',
        'data': {
            'summary': {
                'total_predictions': prediction_count,
                'total_anomalies': anomaly_count,
                'total_forecasts': forecast_count,
                'active_models': active_models,
                'model_stats': model_stats
            },
            'recent_activity': {
                'predictions': PredictionResultSerializer(recent_predictions, many=True).data,
                'anomalies': AnomalyDetectionSerializer(recent_anomalies, many=True).data,
                'forecasts': AQIForecastSerializer(recent_forecasts, many=True).data
            },
            'organization_id': org_id
        }
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def fuzzy_predict(request):
    """
    Predict AQI using fuzzy logic inference.
    Works immediately without any training data.
    """
    auth = CustomJWTAuthentication()
    user, _ = auth.authenticate(request)
    
    serializer = FuzzyPredictionRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({
            'status': 'error',
            'message': 'Invalid request data',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    facility_id = serializer.validated_data['facility_id']
    prediction_hours = serializer.validated_data['prediction_hours']
    
    # Check facility access
    from facilities.models import IndustrialFacility
    if user.role in ['super_admin', 'epa_authority']:
        facility = IndustrialFacility.objects(
            id=facility_id,
            is_active=True
        ).first()
    else:
        facility = IndustrialFacility.objects(
            id=facility_id,
            organization_id=user.organization_id,
            is_active=True
        ).first()
    
    if not facility:
        return Response({
            'status': 'error',
            'message': 'Facility not found or not accessible'
        }, status=status.HTTP_404_NOT_FOUND)
    
    if not FUZZY_AVAILABLE:
        return Response({
            'status': 'error',
            'message': 'Fuzzy logic library (scikit-fuzzy) not installed. Run: pip install scikit-fuzzy'
        }, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    
    # Get the latest sensor reading for this facility
    if user.role in ['super_admin', 'epa_authority']:
        latest_reading = GasReading.objects(
            facility_id=facility_id
        ).order_by('-timestamp').first()
    else:
        latest_reading = GasReading.objects(
            facility_id=facility_id,
            organization_id=user.organization_id
        ).order_by('-timestamp').first()
    
    if not latest_reading:
        return Response({
            'status': 'error',
            'message': 'No sensor data available for this facility'
        }, status=status.HTTP_404_NOT_FOUND)
    
    # Run fuzzy prediction
    result = predict_aqi_fuzzy(
        pm25_val=latest_reading.pm25 or 0,
        pm10_val=latest_reading.pm10 or 0,
        co_val=latest_reading.mq7_co or 0,
        no2_val=latest_reading.mq135_no2 or 0,
        hours_ahead=prediction_hours
    )
    
    if result is None:
        return Response({
            'status': 'error',
            'message': 'Fuzzy prediction failed'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    # Include facility + sensor info
    result['facility_id'] = facility_id
    result['facility_name'] = facility.name
    result['sensor_timestamp'] = latest_reading.timestamp.isoformat() if latest_reading.timestamp else None
    
    logger.info(f"Fuzzy AQI prediction made for facility {facility_id} by user {user.email}")
    
    return Response({
        'status': 'success',
        'message': 'Fuzzy AQI prediction completed',
        'method': 'fuzzy_logic',
        'data': result
    }, status=status.HTTP_200_OK)


@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def fuzzy_config(request):
    """
    GET: Returns current fuzzy logic variable configs + rules.
    PUT: Updates fuzzy logic variable configs and rules (EPA/Super Admin only).
    Rebuilds the fuzzy system immediately after updating.
    """
    auth = CustomJWTAuthentication()
    user, _ = auth.authenticate(request)

    if request.method == 'GET':
        # Load variables
        variables = FuzzyVariableConfig.objects().order_by('name')
        var_serializer = FuzzyVariableConfigSerializer(variables, many=True)

        # Load rules
        rule_doc = FuzzyRuleConfig.objects().first()
        rules_data = FuzzyRuleConfigSerializer(rule_doc).data if rule_doc else {'rules': [], 'rule_count': 0, 'version': 0}

        return Response({
            'status': 'success',
            'data': {
                'variables': var_serializer.data,
                'rules': rules_data
            }
        })

    elif request.method == 'PUT':
        # Only EPA Authority and Super Admin can update
        if user.role not in ['super_admin', 'epa_authority']:
            return Response({
                'status': 'error',
                'message': 'Permission denied. Only EPA Authority and Super Admin can modify fuzzy config.'
            }, status=status.HTTP_403_FORBIDDEN)

        variables_data = request.data.get('variables', [])
        rules_data = request.data.get('rules', {})

        if not variables_data:
            return Response({
                'status': 'error',
                'message': 'variables list is required'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Update variables - delete all existing and re-create
        FuzzyVariableConfig.objects().delete()
        for var_data in variables_data:
            FuzzyVariableConfig(
                name=var_data['name'],
                variable_type=var_data.get('variable_type', 'input'),
                label=var_data.get('label', ''),
                range_min=var_data.get('range_min', 0),
                range_max=var_data.get('range_max', 500),
                resolution=var_data.get('resolution', 1),
                unit=var_data.get('unit', ''),
                membership_sets=var_data.get('membership_sets', [])
            ).save()

        # Update rules - delete all existing and re-create
        FuzzyRuleConfig.objects().delete()
        new_rules = FuzzyRuleConfig(
            rules=rules_data.get('rules', []),
            rule_count=len(rules_data.get('rules', [])),
            version=(FuzzyRuleConfig.objects().count() or 0) + 1
        )
        new_rules.save()

        # Rebuild the fuzzy system with new config
        rebuild_success = rebuild_fuzzy_system()

        logger.info(f"Fuzzy config updated by user {user.email}. Rebuild: {'success' if rebuild_success else 'failed'}")

        # Re-fetch fresh data
        variables = FuzzyVariableConfig.objects().order_by('name')
        var_serializer = FuzzyVariableConfigSerializer(variables, many=True)
        updated_rule_doc = FuzzyRuleConfig.objects().first()
        updated_rules_data = FuzzyRuleConfigSerializer(updated_rule_doc).data if updated_rule_doc else {}

        return Response({
            'status': 'success',
            'message': 'Fuzzy config updated successfully. System rebuilt.' if rebuild_success else 'Config saved but fuzzy system rebuild failed.',
            'data': {
                'variables': var_serializer.data,
                'rules': updated_rules_data
            }
        })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def predict_xgb(request):
    """
    Predict AQI using XGBoost ML model.
    Returns the same flat format as fuzzy-predict for interchangeable widgets.
    """
    auth = CustomJWTAuthentication()
    user, _ = auth.authenticate(request)

    serializer = FuzzyPredictionRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({
            'status': 'error',
            'message': 'Invalid request data',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    facility_id = serializer.validated_data['facility_id']
    prediction_hours = serializer.validated_data['prediction_hours']

    # Check facility access
    from facilities.models import IndustrialFacility
    if user.role in ['super_admin', 'epa_authority']:
        facility = IndustrialFacility.objects(id=facility_id, is_active=True).first()
    else:
        facility = IndustrialFacility.objects(id=facility_id, organization_id=user.organization_id, is_active=True).first()

    if not facility:
        return Response({
            'status': 'error',
            'message': 'Facility not found or not accessible'
        }, status=status.HTTP_404_NOT_FOUND)

    # Check if XGBoost model exists
    model = MLModel.objects(model_type='aqi_prediction', status='deployed').first()
    if not model:
        return Response({
            'status': 'error',
            'message': 'No trained XGBoost model available. Train the model first.',
            'method': 'xgboost',
            'model_status': 'not_trained'
        }, status=status.HTTP_404_NOT_FOUND)

    # Get the latest sensor reading for this facility
    from telemetry.models import GasReading
    if user.role in ['super_admin', 'epa_authority']:
        latest_reading = GasReading.objects(facility_id=facility_id).order_by('-timestamp').first()
    else:
        latest_reading = GasReading.objects(facility_id=facility_id, organization_id=user.organization_id).order_by('-timestamp').first()

    if not latest_reading:
        return Response({
            'status': 'error',
            'message': 'No sensor data available for this facility'
        }, status=status.HTTP_404_NOT_FOUND)

    # Run XGBoost prediction via inference module
    from .inference import predict_aqi as xgb_predict
    facility_readings = GasReading.objects(facility_id=facility_id).order_by('-timestamp')
    predicted_values = xgb_predict(facility_readings, prediction_hours)

    if predicted_values is None:
        return Response({
            'status': 'error',
            'message': 'XGBoost prediction failed. Try training the model.',
            'method': 'xgboost',
            'model_status': 'error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    # Build response in flat format (same as fuzzy)
    predicted_categories = []
    confidence_intervals = []
    for val in predicted_values:
        if val <= 50:
            cat = 'Good'
        elif val <= 100:
            cat = 'Moderate'
        elif val <= 150:
            cat = 'Unhealthy for Sensitive Groups'
        elif val <= 200:
            cat = 'Unhealthy'
        elif val <= 300:
            cat = 'Very Unhealthy'
        else:
            cat = 'Hazardous'
        predicted_categories.append(cat)
        margin = max(5, int(val * 0.1))
        confidence_intervals.append({'lower': max(0, val - margin), 'upper': min(500, val + margin)})

    base_aqi = predicted_values[0] if predicted_values else 0
    confidence = 'high' if (model.accuracy or 0) > 0.8 else ('medium' if (model.accuracy or 0) > 0.6 else 'low')

    result = {
        'predicted_aqi': predicted_values,
        'predicted_aqi_category': predicted_categories,
        'confidence_intervals': confidence_intervals,
        'confidence_level': confidence,
        'base_sensor_aqi': base_aqi,
        'method': 'xgboost',
        'model_accuracy': round(model.accuracy, 4) if model.accuracy else None,
        'model_status': 'trained',
        'inputs': {
            'pm25': latest_reading.pm25 or 0,
            'pm10': latest_reading.pm10 or 0,
            'co': latest_reading.mq7_co or 0,
            'no2': latest_reading.mq135_no2 or 0,
        }
    }

    result['facility_id'] = facility_id
    result['facility_name'] = facility.name
    result['sensor_timestamp'] = latest_reading.timestamp.isoformat() if latest_reading.timestamp else None

    logger.info(f"XGBoost AQI prediction for facility {facility_id} by user {user.email}")

    return Response({
        'status': 'success',
        'message': 'XGBoost AQI prediction completed',
        'method': 'xgboost',
        'data': result
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def epa_summary(request):
    """
    Get cross-organization summary for EPA Authority.
    Returns total facilities, readings count, model status, org breakdown.
    """
    auth = CustomJWTAuthentication()
    user, _ = auth.authenticate(request)

    if user.role not in ['super_admin', 'epa_authority']:
        return Response({
            'status': 'error',
            'message': 'Permission denied. Only EPA Authority and Super Admin can access this.'
        }, status=status.HTTP_403_FORBIDDEN)

    # Cross-org stats
    from facilities.models import IndustrialFacility
    from telemetry.models import GasReading
    from accounts.models import Organization

    total_facilities = IndustrialFacility.objects(is_active=True).count()
    total_readings = GasReading.objects().count()
    total_organizations = Organization.objects().count()

    # XGBoost model status
    deployed_model = MLModel.objects(model_type='aqi_prediction', status='deployed').first()
    all_models = MLModel.objects(model_type='aqi_prediction').order_by('-created_at')

    if deployed_model:
        xgboost_status = 'trained'
        xgboost_accuracy = deployed_model.accuracy
        xgboost_trained_at = deployed_model.updated_at.isoformat() if deployed_model.updated_at else None
    else:
        xgboost_status = 'not_trained'
        xgboost_accuracy = None
        xgboost_trained_at = None

    # Fuzzy status
    from .fuzzy_predictor import FUZZY_AVAILABLE
    from .models import FuzzyRuleConfig
    fuzzy_has_rules = FuzzyRuleConfig.objects().count() > 0

    # Violations count (PEQS + AQI)
    from enforcement.models import ViolationTicket
    total_violations = ViolationTicket.objects().count()
    open_violations = ViolationTicket.objects(status__in=['open', 'under_review']).count()

    # Org breakdown
    orgs = Organization.objects()
    org_breakdown = []
    for org in orgs:
        org_facilities = IndustrialFacility.objects(organization_id=org.id).count()
        org_readings = GasReading.objects(organization_id=str(org.id)).count()
        org_breakdown.append({
            'org_id': org.id,
            'org_name': org.name,
            'facilities': org_facilities,
            'readings': org_readings,
        })

    return Response({
        'status': 'success',
        'data': {
            'total_organizations': total_organizations,
            'total_facilities': total_facilities,
            'total_readings': total_readings,
            'total_violations': total_violations,
            'open_violations': open_violations,
            'xgboost': {
                'status': xgboost_status,
                'accuracy': xgboost_accuracy,
                'trained_at': xgboost_trained_at,
                'model_count': len(all_models),
            },
            'fuzzy': {
                'available': FUZZY_AVAILABLE,
                'has_rules': fuzzy_has_rules,
                'rule_count': FuzzyRuleConfig.objects().first().rule_count if fuzzy_has_rules else 0,
            },
            'org_breakdown': org_breakdown,
        }
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def epa_predictions(request):
    """
    Get AQI predictions (Fuzzy + XGBoost) for ALL facilities.
    EPA Authority and Super Admin only.
    """
    auth = CustomJWTAuthentication()
    user, _ = auth.authenticate(request)

    if user.role not in ['super_admin', 'epa_authority']:
        return Response({
            'status': 'error',
            'message': 'Permission denied. Only EPA Authority and Super Admin can access this.'
        }, status=status.HTTP_403_FORBIDDEN)

    from facilities.models import IndustrialFacility
    from telemetry.models import GasReading

    facilities = IndustrialFacility.objects(is_active=True).order_by('name')
    xgb_model = MLModel.objects(model_type='aqi_prediction', status='deployed').first()

    results = []
    for facility in facilities:
        try:
            latest = GasReading.objects(facility_id=facility.id).order_by('-timestamp').first()
            if not latest:
                continue

            facility_entry = {
                'facility_id': facility.id,
                'facility_name': facility.name,
                'organization_name': getattr(facility, 'organization_name', ''),
                'sensor_timestamp': latest.timestamp.isoformat() if latest.timestamp else None,
                'inputs': {
                    'pm25': latest.pm25 or 0,
                    'pm10': latest.pm10 or 0,
                    'co': latest.mq7_co or 0,
                    'no2': latest.mq135_no2 or 0,
                },
            }

            # --- Fuzzy prediction ---
            try:
                fuzzy_result = predict_aqi_fuzzy(
                    pm25_val=latest.pm25 or 0,
                    pm10_val=latest.pm10 or 0,
                    co_val=latest.mq7_co or 0,
                    no2_val=latest.mq135_no2 or 0,
                    hours_ahead=24
                )
                if fuzzy_result and fuzzy_result.get('predicted_aqi'):
                    facility_entry['fuzzy'] = {
                        'predicted_aqi': fuzzy_result['predicted_aqi'],
                        'predicted_aqi_category': fuzzy_result.get('predicted_aqi_category', []),
                        'base_sensor_aqi': fuzzy_result.get('base_sensor_aqi'),
                        'method': 'fuzzy',
                    }
                else:
                    facility_entry['fuzzy'] = None
            except Exception:
                facility_entry['fuzzy'] = None

            # --- XGBoost prediction ---
            try:
                if xgb_model:
                    from .inference import predict_aqi as xgb_predict
                    facility_readings = GasReading.objects(facility_id=facility.id).order_by('-timestamp')
                    predicted_values = xgb_predict(facility_readings, 24)
                    if predicted_values:
                        predicted_categories = []
                        for val in predicted_values:
                            if val <= 50:
                                cat = 'Good'
                            elif val <= 100:
                                cat = 'Moderate'
                            elif val <= 150:
                                cat = 'Unhealthy for Sensitive Groups'
                            elif val <= 200:
                                cat = 'Unhealthy'
                            elif val <= 300:
                                cat = 'Very Unhealthy'
                            else:
                                cat = 'Hazardous'
                            predicted_categories.append(cat)

                        facility_entry['xgboost'] = {
                            'predicted_aqi': predicted_values,
                            'predicted_aqi_category': predicted_categories,
                            'base_sensor_aqi': predicted_values[0] if predicted_values else 0,
                            'method': 'xgboost',
                            'model_accuracy': round(xgb_model.accuracy, 4) if xgb_model.accuracy else None,
                        }
                    else:
                        logger.warning(f"[XGBoost Predict] Prediction returned None for facility {facility.id}")
                        facility_entry['xgboost'] = None
                else:
                    logger.warning(f"[XGBoost Predict] No deployed model found for facility {facility.id}")
                    facility_entry['xgboost'] = None
            except Exception as e:
                logger.warning(f"[XGBoost Predict] Error for facility {facility.id}: {e}")
                facility_entry['xgboost'] = None

            results.append(facility_entry)

        except Exception as e:
            logger.warning(f"[EPA Predictions] Skipped facility {facility.id}: {e}")
            continue

    return Response({
        'status': 'success',
        'count': len(results),
        'data': results,
    })