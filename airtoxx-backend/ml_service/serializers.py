from rest_framework import serializers
from .models import MLModel, PredictionResult, AnomalyDetection, AQIForecast, FuzzyVariableConfig, FuzzyRuleConfig


class MLModelSerializer(serializers.Serializer):
    """Serializer for MLModel."""
    
    id = serializers.CharField(read_only=True)
    model_name = serializers.CharField(max_length=100)
    model_type = serializers.ChoiceField(
        choices=[
            ('aqi_prediction', 'AQI Prediction'),
            ('anomaly_detection', 'Anomaly Detection'),
            ('trend_forecasting', 'Trend Forecasting'),
            ('sensor_calibration', 'Sensor Calibration')
        ]
    )
    model_version = serializers.CharField(max_length=20)
    
    # Model performance metrics
    accuracy = serializers.FloatField(required=False, allow_null=True)
    precision = serializers.FloatField(required=False, allow_null=True)
    recall = serializers.FloatField(required=False, allow_null=True)
    f1_score = serializers.FloatField(required=False, allow_null=True)
    rmse = serializers.FloatField(required=False, allow_null=True)
    mae = serializers.FloatField(required=False, allow_null=True)
    
    # Model metadata
    training_data_size = serializers.IntegerField(required=False, allow_null=True)
    feature_count = serializers.IntegerField(required=False, allow_null=True)
    hyperparameters = serializers.DictField(required=False, default=dict)
    
    # Model status
    status = serializers.ChoiceField(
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
    deployment_date = serializers.DateTimeField(read_only=True)
    last_used = serializers.DateTimeField(read_only=True)
    usage_count = serializers.IntegerField(read_only=True)
    
    # Model file information
    model_file_path = serializers.CharField(read_only=True)
    model_size_bytes = serializers.IntegerField(read_only=True)
    
    # Timestamps
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)


class PredictionResultSerializer(serializers.Serializer):
    """Serializer for PredictionResult."""
    
    id = serializers.CharField(read_only=True)
    model_id = serializers.CharField(read_only=True)
    model_name = serializers.CharField(read_only=True)
    prediction_type = serializers.CharField(read_only=True)
    
    # Input data
    input_data = serializers.DictField(read_only=True)
    facility_id = serializers.CharField(read_only=True)
    organization_id = serializers.CharField(read_only=True)
    
    # Prediction results
    predictions = serializers.DictField(read_only=True)
    confidence_scores = serializers.DictField(read_only=True)
    
    # Additional metadata
    prediction_timestamp = serializers.DateTimeField(read_only=True)
    processing_time_ms = serializers.FloatField(read_only=True)
    
    # Quality indicators
    confidence_level = serializers.ChoiceField(
        choices=[
            ('high', 'High Confidence'),
            ('medium', 'Medium Confidence'),
            ('low', 'Low Confidence'),
            ('uncertain', 'Uncertain')
        ],
        read_only=True
    )
    
    # Validation status
    is_validated = serializers.BooleanField(read_only=True)
    validation_result = serializers.DictField(read_only=True)


class AnomalyDetectionSerializer(serializers.Serializer):
    """Serializer for AnomalyDetection."""
    
    id = serializers.CharField(read_only=True)
    facility_id = serializers.CharField(read_only=True)
    organization_id = serializers.CharField(read_only=True)
    sensor_node_id = serializers.CharField(read_only=True)
    
    # Anomaly details
    anomaly_type = serializers.ChoiceField(
        choices=[
            ('spike', 'Spike Anomaly'),
            ('trend', 'Trend Anomaly'),
            ('seasonal', 'Seasonal Anomaly'),
            ('multivariate', 'Multivariate Anomaly'),
            ('sensor_drift', 'Sensor Drift'),
            ('equipment_failure', 'Equipment Failure')
        ],
        read_only=True
    )
    
    # Anomaly metrics
    severity_score = serializers.FloatField(read_only=True)
    anomaly_score = serializers.FloatField(read_only=True)
    
    # Time information
    detection_timestamp = serializers.DateTimeField(read_only=True)
    anomaly_start_time = serializers.DateTimeField(read_only=True)
    anomaly_end_time = serializers.DateTimeField(read_only=True, allow_null=True)
    
    # Affected parameters
    affected_parameters = serializers.ListField(read_only=True)
    baseline_values = serializers.DictField(read_only=True)
    actual_values = serializers.DictField(read_only=True)
    
    # Root cause analysis
    potential_causes = serializers.ListField(read_only=True)
    recommended_actions = serializers.ListField(read_only=True)
    
    # Status
    status = serializers.ChoiceField(
        choices=[
            ('detected', 'Detected'),
            ('investigating', 'Investigating'),
            ('resolved', 'Resolved'),
            ('false_positive', 'False Positive')
        ],
        default='detected'
    )
    
    # Validation
    is_validated = serializers.BooleanField(read_only=True)
    validation_notes = serializers.CharField(read_only=True)
    
    # Additional metadata
    detection_method = serializers.ChoiceField(
        choices=[
            ('statistical', 'Statistical'),
            ('machine_learning', 'Machine Learning'),
            ('rule_based', 'Rule Based'),
            ('hybrid', 'Hybrid')
        ],
        read_only=True
    )


class AQIForecastSerializer(serializers.Serializer):
    """Serializer for AQIForecast."""
    
    id = serializers.CharField(read_only=True)
    facility_id = serializers.CharField(read_only=True)
    organization_id = serializers.CharField(read_only=True)
    
    # Forecast details
    forecast_timestamp = serializers.DateTimeField(read_only=True)
    forecast_horizon_hours = serializers.IntegerField(read_only=True)
    forecast_base_time = serializers.DateTimeField(read_only=True)
    
    # Forecast values
    predicted_aqi = serializers.ListField(read_only=True)
    predicted_aqi_category = serializers.ListField(read_only=True)
    confidence_intervals = serializers.ListField(read_only=True)
    
    # Input features
    input_features = serializers.DictField(read_only=True)
    
    # Model information
    model_id = serializers.CharField(read_only=True)
    model_version = serializers.CharField(read_only=True)
    
    # Forecast quality
    forecast_accuracy = serializers.FloatField(read_only=True, allow_null=True)
    confidence_level = serializers.ChoiceField(
        choices=[
            ('high', 'High'),
            ('medium', 'Medium'),
            ('low', 'Low')
        ],
        read_only=True
    )
    
    # Validation
    is_validated = serializers.BooleanField(read_only=True)
    actual_aqi = serializers.ListField(read_only=True, allow_null=True)


class AQIPredictionRequestSerializer(serializers.Serializer):
    """Serializer for AQI prediction requests."""
    
    facility_id = serializers.CharField(required=True)
    prediction_hours = serializers.IntegerField(min_value=1, max_value=72, default=24)
    include_weather = serializers.BooleanField(default=True)
    include_historical = serializers.BooleanField(default=True)
    
    def validate_prediction_hours(self, value):
        """Validate prediction hours."""
        if value < 1 or value > 72:
            raise serializers.ValidationError("Prediction hours must be between 1 and 72.")
        return value


class AnomalyDetectionRequestSerializer(serializers.Serializer):
    """Serializer for anomaly detection requests."""
    
    facility_id = serializers.CharField(required=True)
    sensor_node_id = serializers.CharField(required=True)
    detection_window_hours = serializers.IntegerField(min_value=1, max_value=168, default=24)
    sensitivity = serializers.ChoiceField(
        choices=[
            ('low', 'Low Sensitivity'),
            ('medium', 'Medium Sensitivity'),
            ('high', 'High Sensitivity')
        ],
        default='medium'
    )
    
    def validate_detection_window_hours(self, value):
        """Validate detection window hours."""
        if value < 1 or value > 168:
            raise serializers.ValidationError("Detection window must be between 1 and 168 hours.")
        return value


class FuzzyPredictionRequestSerializer(serializers.Serializer):
    """Serializer for fuzzy AQI prediction requests."""
    
    facility_id = serializers.CharField(required=True)
    prediction_hours = serializers.IntegerField(min_value=1, max_value=72, default=24)

    def validate_prediction_hours(self, value):
        if value < 1 or value > 72:
            raise serializers.ValidationError("Prediction hours must be between 1 and 72.")
        return value


class FuzzyPredictionResponseSerializer(serializers.Serializer):
    """Serializer for fuzzy AQI prediction response."""
    
    status = serializers.CharField(read_only=True)
    message = serializers.CharField(read_only=True)
    method = serializers.CharField(read_only=True)
    data = serializers.DictField(read_only=True)


class FuzzyVariableConfigSerializer(serializers.Serializer):
    """Serializer for FuzzyVariableConfig."""
    
    id = serializers.CharField(read_only=True)
    name = serializers.CharField(max_length=50)
    variable_type = serializers.ChoiceField(choices=[('input', 'Input'), ('output', 'Output')])
    label = serializers.CharField(max_length=100, allow_blank=True, default='')
    range_min = serializers.FloatField()
    range_max = serializers.FloatField()
    resolution = serializers.FloatField()
    unit = serializers.CharField(max_length=20, allow_blank=True, default='')
    membership_sets = serializers.ListField()
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)


class FuzzyRuleConfigSerializer(serializers.Serializer):
    """Serializer for FuzzyRuleConfig."""
    
    id = serializers.CharField(read_only=True)
    rules = serializers.ListField()
    rule_count = serializers.IntegerField(read_only=True)
    version = serializers.IntegerField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)