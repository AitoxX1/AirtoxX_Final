from mongoengine import Document, StringField, DateTimeField, FloatField, DictField, ListField, IntField, BooleanField
from datetime import datetime
import uuid


class FuzzyVariableConfig(Document):
    """
    Stores fuzzy logic variable configurations (inputs + output).
    Auto-seeded with defaults on first application startup.
    """
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Variable identity
    variable_type = StringField(required=True, choices=[('input', 'Input'), ('output', 'Output')])
    name = StringField(required=True, max_length=50)  # pm25, pm10, co, no2, aqi
    label = StringField(max_length=100, default='')  # Human-readable: PM2.5, PM10, etc.
    
    # Range
    range_min = FloatField(required=True, default=0)
    range_max = FloatField(required=True, default=500)
    resolution = FloatField(required=True, default=1.0)
    unit = StringField(max_length=20, default='')  # µg/m³, ppm, ppb
    
    # Membership sets: [
    #   {"label": "good", "type": "trimf", "params": [0, 0, 12]},
    #   {"label": "moderate", "type": "trimf", "params": [10, 25, 55]}
    # ]
    membership_sets = ListField(DictField(), required=True, default=list)
    
    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    
    meta = {
        'collection': 'fuzzy_variable_configs',
        'indexes': [
            'name',
            'variable_type'
        ]
    }
    
    def __str__(self):
        return f"FuzzyVar: {self.name} ({self.variable_type})"


class FuzzyRuleConfig(Document):
    """
    Stores fuzzy logic IF-THEN rules.
    Single document contains all rules for the system.
    """
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Rules: [
    #   {
    #     "antecedents": [
    #       {"var": "pm25", "set": "good"},
    #       {"var": "co", "set": "low"}
    #     ],
    #     "operator": "and",  # or "and"
    #     "consequent": {"var": "aqi", "set": "good"}
    #   }
    # ]
    rules = ListField(DictField(), required=True, default=list)
    rule_count = IntField(default=0)
    
    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    version = IntField(default=1)
    
    meta = {
        'collection': 'fuzzy_rule_configs',
    }
    
    def __str__(self):
        return f"FuzzyRules v{self.version} ({self.rule_count} rules)"


class MLModel(Document):
    """Machine Learning Model for Air Quality Prediction"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Model information
    model_name = StringField(required=True, max_length=100)
    model_type = StringField(
        required=True,
        choices=[
            ('aqi_prediction', 'AQI Prediction'),
            ('anomaly_detection', 'Anomaly Detection'),
            ('trend_forecasting', 'Trend Forecasting'),
            ('sensor_calibration', 'Sensor Calibration')
        ]
    )
    model_version = StringField(required=True, max_length=20)
    
    # Model performance metrics
    accuracy = FloatField()
    precision = FloatField()
    recall = FloatField()
    f1_score = FloatField()
    rmse = FloatField()  # Root Mean Square Error
    mae = FloatField()   # Mean Absolute Error
    
    # Model metadata
    training_data_size = IntField()
    feature_count = IntField()
    hyperparameters = DictField(default=dict)
    
    # Model status
    status = StringField(
        choices=[
            ('training', 'Training'),
            ('ready', 'Ready'),
            ('deployed', 'Deployed'),
            ('retired', 'Retired'),
            ('failed', 'Failed')
        ],
        default='training'
    )
    
    # Deployment information
    deployment_date = DateTimeField()
    last_used = DateTimeField()
    usage_count = IntField(default=0)
    
    # Model file information
    model_file_path = StringField()
    model_size_bytes = IntField()
    
    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    
    meta = {
        'collection': 'ml_models',
        'indexes': [
            'model_name',
            'model_type',
            'model_version',
            'status',
            'deployment_date',
            'last_used',
            'usage_count'
        ]
    }
    
    def __str__(self):
        return f"{self.model_name} v{self.model_version}"
    
    def increment_usage(self):
        """Increment model usage counter"""
        self.usage_count += 1
        self.last_used = datetime.utcnow()
        self.save()

class PredictionResult(Document):
    """Store ML prediction results"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Prediction information
    model_id = StringField(required=True)
    model_name = StringField(required=True)
    prediction_type = StringField(required=True)
    
    # Input data
    input_data = DictField(required=True)
    facility_id = StringField(required=True)
    organization_id = StringField(required=True)
    
    # Prediction results
    predictions = DictField(required=True)
    confidence_scores = DictField()
    
    # Additional metadata
    prediction_timestamp = DateTimeField(default=datetime.utcnow)
    processing_time_ms = FloatField()
    
    # Quality indicators
    confidence_level = StringField(
        choices=[
            ('high', 'High Confidence'),
            ('medium', 'Medium Confidence'),
            ('low', 'Low Confidence'),
            ('uncertain', 'Uncertain')
        ],
        default='medium'
    )
    
    # Validation status
    is_validated = BooleanField(default=False)
    validation_result = DictField()
    
    meta = {
        'collection': 'prediction_results',
        'indexes': [
            'model_id',
            'facility_id',
            'organization_id',
            'prediction_timestamp',
            'prediction_type',
            'confidence_level'
        ]
    }
    
    def __str__(self):
        return f"Prediction {self.id} - {self.model_name}"

class AnomalyDetection(Document):
    """Anomaly detection results"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Detection information
    facility_id = StringField(required=True)
    organization_id = StringField(required=True)
    sensor_node_id = StringField(required=True)
    
    # Anomaly details
    anomaly_type = StringField(
        required=True,
        choices=[
            ('spike', 'Spike Anomaly'),
            ('trend', 'Trend Anomaly'),
            ('seasonal', 'Seasonal Anomaly'),
            ('multivariate', 'Multivariate Anomaly'),
            ('sensor_drift', 'Sensor Drift'),
            ('equipment_failure', 'Equipment Failure')
        ]
    )
    
    # Anomaly metrics
    severity_score = FloatField(required=True)  # 0-1 scale
    anomaly_score = FloatField(required=True)  # Raw anomaly score
    
    # Time information
    detection_timestamp = DateTimeField(default=datetime.utcnow)
    anomaly_start_time = DateTimeField(required=True)
    anomaly_end_time = DateTimeField()  # Optional, for resolved anomalies
    
    # Affected parameters
    affected_parameters = ListField(StringField(), required=True)
    baseline_values = DictField()  # Expected normal values
    actual_values = DictField()    # Measured anomalous values
    
    # Root cause analysis
    potential_causes = ListField(StringField(), default=list)
    recommended_actions = ListField(StringField(), default=list)
    
    # Status
    status = StringField(
        choices=[
            ('detected', 'Detected'),
            ('investigating', 'Investigating'),
            ('resolved', 'Resolved'),
            ('false_positive', 'False Positive')
        ],
        default='detected'
    )
    
    # Validation
    is_validated = BooleanField(default=False)
    validation_notes = StringField(max_length=1000, default='')
    
    # Additional metadata
    detection_method = StringField(
        choices=[
            ('statistical', 'Statistical'),
            ('machine_learning', 'Machine Learning'),
            ('rule_based', 'Rule Based'),
            ('hybrid', 'Hybrid')
        ],
        default='machine_learning'
    )
    
    meta = {
        'collection': 'anomaly_detections',
        'indexes': [
            'facility_id',
            'organization_id',
            'sensor_node_id',
            'detection_timestamp',
            'anomaly_type',
            'status',
            'severity_score'
        ]
    }
    
    def __str__(self):
        return f"Anomaly {self.id} - {self.anomaly_type}"

class AQIForecast(Document):
    """AQI Forecasting results"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Forecast information
    facility_id = StringField(required=True)
    organization_id = StringField(required=True)
    
    # Forecast details
    forecast_timestamp = DateTimeField(default=datetime.utcnow)
    forecast_horizon_hours = IntField(required=True)  # How many hours ahead
    forecast_base_time = DateTimeField(required=True)  # Time the forecast is based on
    
    # Forecast values
    predicted_aqi = ListField(IntField(), required=True)  # AQI values for each hour
    predicted_aqi_category = ListField(StringField(), required=True)
    confidence_intervals = ListField(DictField(), required=True)
    
    # Input features
    input_features = DictField(required=True)  # Weather, historical data, etc.
    
    # Model information
    model_id = StringField(required=True)
    model_version = StringField(required=True)
    
    # Forecast quality
    forecast_accuracy = FloatField()  # Historical accuracy for this model
    confidence_level = StringField(
        choices=[
            ('high', 'High'),
            ('medium', 'Medium'),
            ('low', 'Low')
        ],
        default='medium'
    )
    
    # Validation
    is_validated = BooleanField(default=False)
    actual_aqi = ListField(IntField())  # Actual AQI values (filled later)
    
    meta = {
        'collection': 'aqi_forecasts',
        'indexes': [
            'facility_id',
            'organization_id',
            'forecast_timestamp',
            'forecast_horizon_hours',
            'model_id',
            'confidence_level'
        ]
    }
    
    def __str__(self):
        return f"AQI Forecast {self.id} - {self.forecast_horizon_hours}h ahead"