import logging
import numpy as np
import json
from pathlib import Path
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
MODELS_DIR = BASE_DIR / 'saved_models'

try:
    import xgboost as xgb
    INFERENCE_AVAILABLE = True
except ImportError:
    xgb = None
    INFERENCE_AVAILABLE = False

try:
    import joblib
    JOBLIB_AVAILABLE = True
except ImportError:
    joblib = None
    JOBLIB_AVAILABLE = False


def _load_scaler(scaler_path):
    if not scaler_path.exists():
        return None
    with open(scaler_path) as f:
        data = json.load(f)
    mean = np.array(data['mean'])
    scale = np.array(data['scale'])
    scale[scale == 0] = 1.0
    return mean, scale


def _scale_features(features, scaler_data):
    if scaler_data is None:
        return features
    mean, scale = scaler_data
    return (features - mean) / scale


def predict_aqi(facility_readings, hours_ahead=24):
    if not INFERENCE_AVAILABLE or xgb is None:
        logger.warning("XGBoost not available for inference")
        return None

    model_path = MODELS_DIR / 'aqi_prediction_model.json'
    scaler_path = MODELS_DIR / 'aqi_scaler.json'

    if not model_path.exists():
        logger.warning("No trained AQI model found. Train the model first.")
        return None

    model = xgb.XGBRegressor()
    model._estimator_type = 'regressor'
    model.load_model(str(model_path))
    scaler_data = _load_scaler(scaler_path)

    readings = list(facility_readings.order_by('-timestamp')[:50])
    if len(readings) < 2:
        return None

    last = readings[0]
    last_features = np.array([[
        last.pm25 or 0, last.pm10 or 0,
        last.mq7_co or 0, last.mq135_no2 or 0,
        last.tvoc or 0, last.eco2 or 0,
        last.temperature or 0, last.humidity or 0, last.pressure or 0,
        last.battery_level or 0,
        last.timestamp.hour if last.timestamp else 0,
        last.timestamp.weekday() if last.timestamp else 0,
    ]])

    last_features_scaled = _scale_features(last_features, scaler_data)

    predictions = []
    current_features = last_features_scaled.copy()

    for h in range(hours_ahead):
        hour_of_day = (last.timestamp.hour + h) % 24 if last.timestamp else h % 24
        day_of_week = (last.timestamp.weekday() + (last.timestamp.hour + h) // 24) % 7 if last.timestamp else 0
        current_features[0, 10] = hour_of_day
        current_features[0, 11] = day_of_week

        pred = model.predict(current_features)[0]
        pred = max(0, min(500, pred))
        predictions.append(int(round(pred)))

        noise = np.random.normal(0, 2, size=current_features.shape)
        current_features = current_features + noise * 0.1
        current_features[0, 6] = last.temperature or 25 + np.random.uniform(-1, 1)
        current_features[0, 7] = last.humidity or 50 + np.random.uniform(-2, 2)

    return predictions


def detect_anomalies(recent_readings):
    if not JOBLIB_AVAILABLE or joblib is None:
        logger.warning("joblib not available for anomaly detection")
        return None, None

    model_path = MODELS_DIR / 'anomaly_detection_model.joblib'
    scaler_path = MODELS_DIR / 'anomaly_scaler.json'

    if not model_path.exists():
        logger.warning("No trained anomaly model found.")
        return None, None

    model = joblib.load(str(model_path))
    scaler_data = _load_scaler(scaler_path)

    readings_list = list(recent_readings)
    if len(readings_list) < 2:
        return None, None

    features = np.array([[
        r.pm25 or 0, r.pm10 or 0,
        r.mq7_co or 0, r.mq135_no2 or 0,
        r.tvoc or 0, r.eco2 or 0,
        r.temperature or 0, r.humidity or 0, r.pressure or 0,
    ] for r in readings_list])

    features_scaled = _scale_features(features, scaler_data)
    scores = model.decision_function(features_scaled)
    predictions = model.predict(features_scaled)

    anomalous_indices = np.where(predictions == -1)[0]
    anomalies = []
    for idx in anomalous_indices:
        reading = readings_list[idx]
        anomaly_score = float(-scores[idx])
        severity = min(1.0, anomaly_score / 0.5)
        anomalies.append({
            'reading_id': reading.id,
            'timestamp': reading.timestamp,
            'anomaly_score': round(anomaly_score, 4),
            'severity': round(severity, 4),
            'pm25': reading.pm25,
            'co': reading.mq7_co,
            'no2': reading.mq135_no2,
            'tvoc': reading.tvoc,
        })

    return anomalies, len(readings_list)
