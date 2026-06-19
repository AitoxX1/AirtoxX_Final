import logging
import numpy as np
from pathlib import Path
import json

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
MODELS_DIR = BASE_DIR / 'saved_models'
MODELS_DIR.mkdir(exist_ok=True)

try:
    import xgboost as xgb
    from sklearn.ensemble import IsolationForest
    from sklearn.preprocessing import StandardScaler
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
    ML_AVAILABLE = True
except ImportError:
    xgb = None; IsolationForest = None; StandardScaler = None
    train_test_split = None; mean_squared_error = None
    mean_absolute_error = None; r2_score = None
    ML_AVAILABLE = False
    logger.warning("scikit-learn/xgboost not available. ML training disabled.")


FEATURE_NAMES = [
    'pm25', 'pm10', 'co', 'no2', 'tvoc', 'eco2',
    'temperature', 'humidity', 'pressure', 'battery',
    'hour', 'day_of_week'
]


def _extract_features(readings):
    features, targets = [], []
    for i in range(len(readings) - 1):
        r, n = readings[i], readings[i + 1]
        features.append([
            r.pm25 or 0, r.pm10 or 0,
            r.mq7_co or 0, r.mq135_no2 or 0,
            r.tvoc or 0, r.eco2 or 0,
            r.temperature or 0, r.humidity or 0, r.pressure or 0,
            r.battery_level or 0,
            r.timestamp.hour if r.timestamp else 0,
            r.timestamp.weekday() if r.timestamp else 0,
        ])
        targets.append(n.aqi or 0)
    return np.array(features), np.array(targets)


def _build_anomaly_features(readings):
    features = []
    for r in readings:
        features.append([
            r.pm25 or 0, r.pm10 or 0,
            r.mq7_co or 0, r.mq135_no2 or 0,
            r.tvoc or 0, r.eco2 or 0,
            r.temperature or 0, r.humidity or 0, r.pressure or 0,
        ])
    return np.array(features)


def train_aqi_prediction_model(readings_queryset):
    if not ML_AVAILABLE:
        logger.error("XGBoost not available. Cannot train AQI model.")
        return None
    readings = list(readings_queryset.order_by('timestamp'))
    if len(readings) < 50:
        logger.error(f"Not enough readings to train: {len(readings)} < 50")
        return None
    X, y = _extract_features(readings)
    if len(X) < 10:
        logger.error("Not enough feature rows")
        return None
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)
    model = xgb.XGBRegressor(
        n_estimators=200, max_depth=6, learning_rate=0.1,
        subsample=0.8, colsample_bytree=0.8, random_state=42,
        objective='reg:squarederror'
    )
    # Fix for newer XGBoost versions: ensure _estimator_type is set
    model._estimator_type = 'regressor'
    model.fit(X_train_s, y_train, eval_set=[(X_test_s, y_test)], verbose=False)
    y_pred = model.predict(X_test_s)
    metrics = {
        'rmse': float(np.sqrt(mean_squared_error(y_test, y_pred))),
        'mae': float(mean_absolute_error(y_test, y_pred)),
        'r2': float(r2_score(y_test, y_pred)),
        'training_samples': len(X_train),
        'test_samples': len(X_test),
    }
    model.save_model(str(MODELS_DIR / 'aqi_prediction_model.json'))
    with open(MODELS_DIR / 'aqi_scaler.json', 'w') as f:
        json.dump({'mean': scaler.mean_.tolist(), 'scale': scaler.scale_.tolist()}, f)
    logger.info(f"AQI model trained successfully: RMSE={metrics['rmse']:.2f}")
    return metrics


def train_anomaly_detection_model(readings_queryset):
    if not ML_AVAILABLE or IsolationForest is None:
        logger.error("IsolationForest not available.")
        return None
    readings = list(readings_queryset.order_by('-timestamp')[:5000])
    if len(readings) < 50:
        logger.error(f"Not enough readings: {len(readings)}")
        return None
    X = _build_anomaly_features(readings)
    scaler = StandardScaler()
    X_s = scaler.fit_transform(X)
    model = IsolationForest(n_estimators=100, contamination=0.05, random_state=42, bootstrap=True)
    model.fit(X_s)
    import joblib
    joblib.dump(model, str(MODELS_DIR / 'anomaly_detection_model.joblib'))
    with open(MODELS_DIR / 'anomaly_scaler.json', 'w') as f:
        json.dump({'mean': scaler.mean_.tolist(), 'scale': scaler.scale_.tolist()}, f)
    logger.info(f"Anomaly model trained on {len(X)} samples")
    return {'training_samples': len(X), 'contamination': 0.05}
