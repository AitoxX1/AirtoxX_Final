from rest_framework import serializers
from .models import GasReading, SensorCalibration, SensorHealth
from datetime import timezone as dt_timezone, timedelta

# Pakistan Standard Time (UTC+5)
PAKISTAN_TZ = dt_timezone(timedelta(hours=5))


class GasReadingSerializer(serializers.Serializer):
    """Serializer for GasReading model with basic sensor data."""
    
    # Basic device information
    device_id = serializers.CharField(max_length=100, required=False)
    sensor_node_id = serializers.CharField(max_length=100, required=False)
    facility_id = serializers.CharField(max_length=100, required=False)
    facility_name = serializers.CharField(max_length=200, required=False)
    organization_id = serializers.CharField(max_length=100, required=False)
    
    # Gas sensor readings - MQ-135
    mq135_co2 = serializers.FloatField(required=False, allow_null=True)
    mq135_no2 = serializers.FloatField(required=False, allow_null=True)
    mq135_co = serializers.FloatField(required=False, allow_null=True)
    mq135_nh3 = serializers.FloatField(required=False, allow_null=True)
    
    # Gas sensor readings - MQ-7
    mq7_co = serializers.FloatField(required=False, allow_null=True)
    mq7_ch4 = serializers.FloatField(required=False, allow_null=True)
    mq7_lpg = serializers.FloatField(required=False, allow_null=True)
    
    # VOC Sensor
    tvoc = serializers.FloatField(required=False, allow_null=True)
    eco2 = serializers.FloatField(required=False, allow_null=True)
    
    # Raw sensor data (for debugging and advanced processing)
    mq135_raw_adc = serializers.IntegerField(required=False, allow_null=True)
    mq135_voltage = serializers.FloatField(required=False, allow_null=True)
    mq135_resistance = serializers.FloatField(required=False, allow_null=True)
    mq7_raw_adc = serializers.IntegerField(required=False, allow_null=True)
    mq7_voltage = serializers.FloatField(required=False, allow_null=True)
    mq7_resistance = serializers.FloatField(required=False, allow_null=True)
    
    # Environmental sensors
    dht22_temperature = serializers.FloatField(required=False, allow_null=True)
    dht22_humidity = serializers.FloatField(required=False, allow_null=True)
    
    # Particulate matter
    pm1_0 = serializers.FloatField(required=False, allow_null=True)
    pm25 = serializers.FloatField(required=False, allow_null=True)
    pm10 = serializers.FloatField(required=False, allow_null=True)
    
    # Additional environmental sensors
    temperature = serializers.FloatField(required=False, allow_null=True)
    humidity = serializers.FloatField(required=False, allow_null=True)
    pressure = serializers.FloatField(required=False, allow_null=True)
    
    # Calculated values
    aqi = serializers.FloatField(required=False, allow_null=True)
    aqi_category = serializers.CharField(max_length=50, required=False)
    
    # IQAir reference AQI
    iqair_aqi = serializers.FloatField(required=False, allow_null=True)
    iqair_aqi_category = serializers.CharField(max_length=50, required=False)

    # AQI deviation % between sensor AQI and IQAir reference
    aqi_deviation_pct = serializers.FloatField(required=False, allow_null=True)
    
    # PEQS Compliance
    peqs_compliance = serializers.DictField(required=False, default=dict)
    
    # Violations
    violations = serializers.ListField(required=False, default=list)
    violation_severity = serializers.CharField(max_length=20, required=False)
    
    # Data quality
    is_valid = serializers.BooleanField(required=False)
    data_quality = serializers.CharField(max_length=20, required=False)
    data_quality_score = serializers.FloatField(required=False, allow_null=True)
    is_valid_data = serializers.BooleanField(required=False)
    
    # Timestamp and metadata
    timestamp = serializers.DateTimeField(required=False)
    metadata = serializers.DictField(required=False)
    
    def to_representation(self, instance):
        """Convert UTC timestamps to Pakistan time (UTC+5)."""
        data = super().to_representation(instance)
        
        # Convert naive UTC timestamp to Pakistan time with timezone offset
        if instance.timestamp:
            aware_utc = instance.timestamp.replace(tzinfo=dt_timezone.utc)
            aware_pkt = aware_utc.astimezone(PAKISTAN_TZ)
            data['timestamp'] = aware_pkt.isoformat()
        
        # Add calculated fields that are not in the model directly
        if hasattr(instance, 'calculated_aqi'):
            data['calculated_aqi'] = instance.calculated_aqi
        if hasattr(instance, 'calculated_category'):
            data['calculated_category'] = instance.calculated_category
        return data


class SensorCalibrationSerializer(serializers.Serializer):
    """Serializer for sensor calibration data."""
    
    # Basic identification
    sensor_node_id = serializers.CharField(max_length=100)
    facility_id = serializers.CharField(max_length=100)
    organization_id = serializers.CharField(max_length=100)
    
    # Calibration metadata
    calibration_date = serializers.DateTimeField()
    calibrated_by = serializers.CharField(max_length=100)
    calibration_type = serializers.ChoiceField(
        choices=['manual', 'auto', 'factory', 'field'],
        default='manual'
    )
    
    # Calibration data
    calibration_data = serializers.DictField()
    reference_values = serializers.DictField(required=False)
    
    # Results
    pre_calibration_accuracy = serializers.FloatField(required=False)
    post_calibration_accuracy = serializers.FloatField(required=False)
    calibration_status = serializers.ChoiceField(
        choices=['success', 'partial', 'failed', 'pending'],
        default='success',
        required=False
    )
    
    # Audit information
    notes = serializers.CharField(max_length=1000, required=False)
    created_at = serializers.DateTimeField(required=False)
    updated_at = serializers.DateTimeField(required=False)


class SensorHealthSerializer(serializers.Serializer):
    """Serializer for sensor health monitoring."""
    
    # Identification
    sensor_node_id = serializers.CharField(max_length=100)
    facility_id = serializers.CharField(max_length=100)
    organization_id = serializers.CharField(max_length=100)
    
    # Timestamp
    timestamp = serializers.DateTimeField(required=False)
    
    # Sensor health metrics
    sensor_drift = serializers.FloatField(required=False)
    response_time = serializers.FloatField(required=False)
    recovery_time = serializers.FloatField(required=False)
    
    # Environmental factors
    temperature_stability = serializers.FloatField(required=False)
    humidity_sensitivity = serializers.FloatField(required=False)
    
    # Device health
    battery_health = serializers.FloatField(required=False)
    memory_usage = serializers.FloatField(required=False)
    cpu_usage = serializers.FloatField(required=False)
    
    # Network health
    network_rtt = serializers.FloatField(required=False)
    packet_loss_rate = serializers.FloatField(required=False)
    signal_strength = serializers.FloatField(required=False)
    
    # Overall health
    health_score = serializers.FloatField(required=False)
    status = serializers.CharField(max_length=20, required=False)
    
    # Audit information
    created_at = serializers.DateTimeField(required=False)
    updated_at = serializers.DateTimeField(required=False)