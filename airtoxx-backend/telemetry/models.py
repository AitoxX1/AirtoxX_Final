from mongoengine import (
    Document, StringField, FloatField, IntField, DateTimeField, 
    BooleanField, UUIDField, ListField, DictField, EmbeddedDocument, 
    EmbeddedDocumentField
)
from datetime import datetime
import uuid


class DeviceCertificate(EmbeddedDocument):
    """Embedded document for device certificates"""
    certificate_id = StringField(required=True)
    certificate_pem = StringField()
    private_key = StringField()
    public_key = StringField()
    created_at = DateTimeField(default=datetime.utcnow)
    expires_at = DateTimeField()


class SensorDevice(Document):
    """Model for individual sensor devices with unique authentication"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Device identification
    device_id = StringField(required=True, unique=True, max_length=100)
    device_name = StringField(required=True, max_length=200)
    device_type = StringField(
        choices=[
            ('esp32', 'ESP32'),
            ('esp8266', 'ESP8266'),
            ('raspberry_pi', 'Raspberry Pi'),
            ('custom', 'Custom Device'),
            ('multi_sensor_array', 'Multi-Sensor Array')
        ],
        default='esp32'
    )
    
    # Device registration and ownership
    facility_id = StringField()  # Optional - can be assigned later
    organization_id = StringField()  # Optional - can be assigned later
    
    # Authentication
    device_secret = StringField(required=True, max_length=200)  # Unique secret for each device
    is_registered = BooleanField(default=False)  # Whether device completed registration
    registration_date = DateTimeField()
    
    # Device status
    is_active = BooleanField(default=True)
    last_seen = DateTimeField()
    firmware_version = StringField(default="1.0.0")
    
    # Location and deployment
    location_coordinates = DictField()  # Contains lat/lng
    installation_notes = StringField()
    
    # Security and certificates
    certificate = EmbeddedDocumentField(DeviceCertificate)
    security_level = IntField(default=1, min_value=1, max_value=5)  # 1-5 scale
    
    # Metadata
    metadata = DictField(default=dict)
    
    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    
    meta = {
        'collection': 'sensor_devices',
        'indexes': [
            'device_id',
            'facility_id', 
            'organization_id',
            'is_active',
            'last_seen',
            'created_at'
        ]
    }
    
    def __str__(self):
        return f"{self.device_name} ({self.device_id})"
    
    def update_last_seen(self):
        """Update the last seen timestamp"""
        self.last_seen = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        self.save()
    
    def is_online(self):
        """Check if device is online (communicated in last 10 minutes)"""
        if not self.last_seen:
            return False
        time_diff = datetime.utcnow() - self.last_seen
        return time_diff.total_seconds() < 65  # 2 missed cycles (2 × 30s) + 5s buffer
    
    def authenticate_device(self, provided_secret):
        """Authenticate device using its unique secret"""
        return self.device_secret == provided_secret


class GasReading(Document):
    """Gas sensor readings from ESP32 devices"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Device and facility information
    device_id = StringField(required=True)  # ESP32 device ID
    sensor_node_id = StringField(required=True)  # Sensor node ID
    facility_id = StringField(required=True)
    facility_name = StringField(required=True)
    organization_id = StringField(required=True)
    
    # Sensor readings
    timestamp = DateTimeField(required=True, default=datetime.utcnow)
    
    # Air Quality Sensors
    pm1_0 = FloatField() # PM1.0 concentration (μg/m³) - from PMS5003
    pm25 = FloatField()  # PM2.5 concentration (μg/m³)
    pm10 = FloatField()  # PM10 concentration (μg/m³)
    
    # Gas Sensors (MQ series)
    mq135_co2 = FloatField()  # CO2 from MQ-135 (ppm)
    mq135_co = FloatField()   # CO from MQ-135 (ppm)
    mq135_nh3 = FloatField()  # NH3 from MQ-135 (ppm)
    mq135_no2 = FloatField()  # NO2 from MQ-135 (ppm)
    
    mq7_co = FloatField()     # CO from MQ-7 (ppm)
    mq7_ch4 = FloatField()    # CH4 from MQ-7 (ppm)
    mq7_lpg = FloatField()    # LPG from MQ-7 (ppm)
    
    # VOC Sensor (SGP30)
    tvoc = FloatField()       # Total Volatile Organic Compounds (ppb)
    eco2 = FloatField()       # Equivalent CO2 (ppm)
    
    # Raw sensor data from ESP32 (for debugging and advanced processing)
    mq135_raw_adc = IntField()      # MQ-135 raw ADC value (0-4095)
    mq135_voltage = FloatField()    # MQ-135 voltage reading
    mq135_resistance = FloatField() # MQ-135 calculated resistance
    
    mq7_raw_adc = IntField()        # MQ-7 raw ADC value (0-4095)
    mq7_voltage = FloatField()      # MQ-7 voltage reading
    mq7_resistance = FloatField()   # MQ-7 calculated resistance
    
    # Environmental Sensors
    temperature = FloatField()  # Temperature (°C)
    humidity = FloatField()     # Relative Humidity (%)
    pressure = FloatField()     # Atmospheric Pressure (hPa)
    
    # Device status
    battery_level = FloatField()  # Battery percentage (0-100)
    signal_strength = IntField()  # WiFi signal strength (dBm)
    
    # Quality indicators
    aqi = IntField()  # Air Quality Index (0-500)
    aqi_category = StringField(
        choices=[
            ('good', 'Good (0-50)'),
            ('moderate', 'Moderate (51-100)'),
            ('unhealthy_sensitive', 'Unhealthy for Sensitive Groups (101-150)'),
            ('unhealthy', 'Unhealthy (151-200)'),
            ('very_unhealthy', 'Very Unhealthy (201-300)'),
            ('hazardous', 'Hazardous (301-500)')
        ],
        default='good'
    )
    
    # PEQS Compliance (Punjab Environmental Quality Standards)
    peqs_compliance = DictField(default=dict)  # Store compliance status for each parameter
    
    # IQAir reference AQI (from 3rd-party API)
    iqair_aqi = IntField()
    iqair_aqi_category = StringField(max_length=50)
    
    # AQI deviation % between sensor AQI and IQAir official AQI
    aqi_deviation_pct = FloatField()
    
    # Threshold violations
    violations = ListField(StringField(), default=list)  # List of violated parameters
    violation_severity = StringField(
        choices=[
            ('none', 'No Violations'),
            ('minor', 'Minor Violations'),
            ('major', 'Major Violations'),
            ('critical', 'Critical Violations')
        ],
        default='none'
    )
    
    # Data quality
    is_valid = BooleanField(default=True)
    data_quality = StringField(
        choices=[
            ('excellent', 'Excellent'),
            ('good', 'Good'),
            ('fair', 'Fair'),
            ('poor', 'Poor'),
            ('invalid', 'Invalid')
        ],
        default='good'
    )
    
    # Raw sensor data (for debugging)
    raw_data = DictField(default=dict)
    
    # Additional metadata
    metadata = DictField(default=dict)
    
    meta = {
        'collection': 'gas_readings',
        'indexes': [
            'device_id',
            'sensor_node_id',
            'facility_id',
            'organization_id',
            'timestamp',
            'aqi_category',
            'violation_severity',
            'is_valid',
            'data_quality'
        ]
    }
    
    def __str__(self):
        return f"Reading {self.device_id} at {self.timestamp}"
    
    def calculate_aqi(self):
        """Calculate Air Quality Index based on readings"""
        # Use configurable AQI breakpoints (DB-driven, falls back to EPA defaults)
        from enforcement.aqi_utils import get_aqi_from_pm25
        if self.pm25 is not None:
            aqi, category = get_aqi_from_pm25(self.pm25)
            if aqi is not None:
                self.aqi = aqi
                self.aqi_category = category

        return self.aqi, self.aqi_category
    
    def check_peqs_compliance(self):
        """Check compliance with Punjab Environmental Quality Standards"""
        # Use configurable PEQS thresholds (DB-driven, falls back to PEQS 2024 defaults)
        from enforcement.peqs_utils import check_peqs_compliance as do_check
        self.peqs_compliance, self.violations, self.violation_severity = do_check(self)
        return self.peqs_compliance, self.violations, self.violation_severity
    
    def validate_data_quality(self):
        """Validate data quality based on sensor readings"""
        # Check for at least some valid sensor data
        has_any_reading = (
            self.pm25 is not None or
            self.mq135_no2 is not None or
            self.mq135_co is not None or
            self.mq7_co is not None
        )
        
        if not has_any_reading:
            self.data_quality = 'poor'
            self.is_valid = False
            return self.data_quality, self.is_valid
        
        # Check for unrealistic values (if present)
        if self.pm25 is not None and (self.pm25 < 0 or self.pm25 > 1000):
            self.data_quality = 'invalid'
            self.is_valid = False
            return self.data_quality, self.is_valid
        
        if self.temperature is not None and (self.temperature < -50 or self.temperature > 60):
            self.data_quality = 'invalid'
            self.is_valid = False
            return self.data_quality, self.is_valid
        
        if self.humidity is not None and (self.humidity < 0 or self.humidity > 100):
            self.data_quality = 'invalid'
            self.is_valid = False
            return self.data_quality, self.is_valid
        
        # Check battery level
        if self.battery_level is not None and self.battery_level < 10:
            self.data_quality = 'fair'
        
        # Determine overall quality based on available readings
        valid_readings = 0
        total_readings = 0
        
        # Check all gas sensors
        for field in ['pm25', 'pm10', 'mq135_no2', 'mq135_co', 'mq135_nh3', 'mq7_co']:
            value = getattr(self, field)
            if value is not None:
                total_readings += 1
                # Consider it valid if it's a reasonable positive number
                if value >= 0 and value < 10000:  # Reasonable upper limit
                    valid_readings += 1
        
        # Also check environmental sensors if present
        if self.temperature is not None:
            total_readings += 1
            if -40 <= self.temperature <= 55:
                valid_readings += 1
        
        if self.humidity is not None:
            total_readings += 1
            if 5 <= self.humidity <= 95:
                valid_readings += 1
        
        if total_readings == 0:
            self.data_quality = 'poor'
            self.is_valid = False
        else:
            quality_ratio = valid_readings / total_readings
            if quality_ratio >= 0.9:
                self.data_quality = 'excellent'
                self.is_valid = True
            elif quality_ratio >= 0.7:
                self.data_quality = 'good'
                self.is_valid = True
            elif quality_ratio >= 0.5:
                self.data_quality = 'fair'
                self.is_valid = True
            else:
                self.data_quality = 'poor'
                self.is_valid = False
        
        return self.data_quality, self.is_valid

class SensorCalibration(Document):
    """Sensor calibration records"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Calibration information
    sensor_node_id = StringField(required=True)
    facility_id = StringField(required=True)
    organization_id = StringField(required=True)
    
    # Calibration details
    calibration_date = DateTimeField(required=True, default=datetime.utcnow)
    calibrated_by = StringField(required=True)  # User ID
    calibration_method = StringField(
        choices=[
            ('manual', 'Manual Calibration'),
            ('auto', 'Auto Calibration'),
            ('factory', 'Factory Calibration'),
            ('field', 'Field Calibration')
        ],
        default='manual'
    )
    
    # Calibration parameters
    calibration_data = DictField(required=True)  # Store calibration coefficients, etc.
    reference_values = DictField(default=dict)  # Reference gas concentrations
    
    # Calibration results
    pre_calibration_accuracy = FloatField()
    post_calibration_accuracy = FloatField()
    calibration_status = StringField(
        choices=[
            ('success', 'Success'),
            ('partial', 'Partial Success'),
            ('failed', 'Failed'),
            ('pending', 'Pending')
        ],
        default='success'
    )
    
    # Notes and comments
    notes = StringField(max_length=1000, default='')
    
    # Next calibration due
    next_calibration_due = DateTimeField()
    
    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    
    meta = {
        'collection': 'sensor_calibrations',
        'indexes': [
            'sensor_node_id',
            'facility_id',
            'organization_id',
            'calibration_date',
            'calibrated_by',
            'calibration_status',
            'next_calibration_due'
        ]
    }
    
    def __str__(self):
        return f"Calibration {self.sensor_node_id} - {self.calibration_date}"
    
    def set_next_calibration_due(self, months=6):
        """Set next calibration due date"""
        from datetime import timedelta
        self.next_calibration_due = self.calibration_date + timedelta(days=months*30)
        self.save()

class SensorHealth(Document):
    """Sensor health monitoring"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Sensor information
    sensor_node_id = StringField(required=True)
    facility_id = StringField(required=True)
    organization_id = StringField(required=True)
    
    # Health metrics
    timestamp = DateTimeField(required=True, default=datetime.utcnow)
    
    # Sensor performance
    sensor_drift = FloatField()  # Percentage drift from baseline
    response_time = FloatField()  # Time to reach stable reading (seconds)
    recovery_time = FloatField()  # Time to return to baseline (seconds)
    
    # Environmental factors
    temperature_stability = FloatField()  # Temperature coefficient
    humidity_sensitivity = FloatField()  # Humidity cross-sensitivity
    
    # Device health
    battery_health = FloatField()  # Battery health percentage
    memory_usage = FloatField()  # Memory usage percentage
    cpu_usage = FloatField()  # CPU usage percentage
    
    # Network health
    packet_loss = FloatField()  # Percentage packet loss
    latency = FloatField()  # Network latency (ms)
    
    # Overall health score
    health_score = FloatField()  # Overall health score (0-100)
    health_status = StringField(
        choices=[
            ('excellent', 'Excellent'),
            ('good', 'Good'),
            ('fair', 'Fair'),
            ('poor', 'Poor'),
            ('critical', 'Critical')
        ],
        default='good'
    )
    
    # Health indicators
    issues = ListField(StringField(), default=list)
    warnings = ListField(StringField(), default=list)
    
    # Recommendations
    recommendations = ListField(StringField(), default=list)
    
    # Additional metadata
    metadata = DictField(default=dict)
    
    meta = {
        'collection': 'sensor_health',
        'indexes': [
            'sensor_node_id',
            'facility_id',
            'organization_id',
            'timestamp',
            'health_status',
            'health_score'
        ]
    }
    
    def __str__(self):
        return f"Health {self.sensor_node_id} - {self.timestamp}"
    
    def calculate_health_score(self):
        """Calculate overall health score"""
        score = 100.0
        
        # Sensor drift penalty
        if self.sensor_drift is not None:
            if self.sensor_drift > 10:
                score -= 30
            elif self.sensor_drift > 5:
                score -= 20
            elif self.sensor_drift > 2:
                score -= 10
        
        # Battery health penalty
        if self.battery_health is not None:
            if self.battery_health < 20:
                score -= 25
            elif self.battery_health < 40:
                score -= 15
            elif self.battery_health < 60:
                score -= 10
        
        # Network health penalty
        if self.packet_loss is not None:
            if self.packet_loss > 10:
                score -= 20
            elif self.packet_loss > 5:
                score -= 10
        
        # Response time penalty
        if self.response_time is not None:
            if self.response_time > 30:
                score -= 15
            elif self.response_time > 15:
                score -= 10
        
        # Memory usage penalty
        if self.memory_usage is not None:
            if self.memory_usage > 90:
                score -= 20
            elif self.memory_usage > 80:
                score -= 10
        
        self.health_score = max(0, score)
        
        # Update health status
        if self.health_score >= 90:
            self.health_status = 'excellent'
        elif self.health_score >= 70:
            self.health_status = 'good'
        elif self.health_score >= 50:
            self.health_status = 'fair'
        elif self.health_score >= 30:
            self.health_status = 'poor'
        else:
            self.health_status = 'critical'
        
        return self.health_score, self.health_status