from mongoengine import Document, StringField, DateTimeField, BooleanField, DictField, ListField, FloatField, IntField, ReferenceField
from datetime import datetime
import uuid


class Zone(Document):
    """Zone model for geographic/administrative zones within an organization"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Basic information
    name = StringField(required=True, max_length=200)
    code = StringField(required=True, unique=True, max_length=50)
    
    # Organization relationship
    organization_id = StringField(required=True)
    organization_name = StringField(required=True)
    
    # Zone details
    zone_type = StringField(
        choices=[
            ('industrial', 'Industrial Zone'),
            ('residential', 'Residential Zone'),
            ('commercial', 'Commercial Zone'),
            ('mixed', 'Mixed Use Zone'),
            ('rural', 'Rural Zone'),
            ('special', 'Special Economic Zone'),
            ('other', 'Other')
        ],
        default='industrial'
    )
    
    # Location information
    city = StringField(max_length=100, default='')
    state = StringField(max_length=100, default='')
    country = StringField(max_length=100, default='Pakistan')
    
    # Geographic boundaries (simplified as center point + radius)
    latitude = FloatField()
    longitude = FloatField()
    radius_km = FloatField(default=5.0)
    
    # Risk assessment
    risk_level = StringField(
        choices=[
            ('low', 'Low Risk'),
            ('medium', 'Medium Risk'),
            ('high', 'High Risk'),
            ('critical', 'Critical Risk')
        ],
        default='medium'
    )
    
    # Status
    is_active = BooleanField(default=True)
    
    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    
    # Additional metadata
    metadata = DictField(default=dict)
    
    meta = {
        'collection': 'zones',
        'indexes': [
            'code',
            'organization_id',
            'zone_type',
            'is_active',
            'risk_level',
            'created_at'
        ]
    }
    
    def __str__(self):
        return f"{self.name} ({self.code})"


class IndustrialFacility(Document):
    """Industrial facility model for AirToxX"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Basic information
    name = StringField(required=True, max_length=200)
    code = StringField(unique=True, max_length=50, default='')
    
    # Organization/tenant information
    organization_id = StringField(required=True)
    organization_name = StringField(required=True)
    
    # Zone relationship
    zone_id = StringField(default='')
    zone_name = StringField(default='')
    
    # Facility details
    facility_type = StringField(
        choices=[
            ('industrial', 'Industrial Facility'),
            ('commercial', 'Commercial Facility'),
            ('residential', 'Residential Facility'),
            ('institutional', 'Institutional Facility'),
            ('other', 'Other')
        ],
        default='industrial'
    )
    
    # Location information
    address = StringField(max_length=500, default='')
    city = StringField(max_length=100, default='')
    state = StringField(max_length=100, default='')
    country = StringField(max_length=100, default='Pakistan')
    postal_code = StringField(max_length=20, default='')
    
    # Geographic coordinates
    latitude = FloatField()
    longitude = FloatField()
    
    # IQAir sensor locator (assigned during facility creation)
    iqair_city = StringField(max_length=100, default='')
    iqair_state = StringField(max_length=100, default='')
    iqair_country = StringField(max_length=100, default='Pakistan')
    
    # Contact information
    contact_person = StringField(max_length=100, default='')
    contact_email = StringField(max_length=100, default='')
    contact_phone = StringField(max_length=20, default='')
    
    # Environmental compliance
    environmental_license = StringField(max_length=100, default='')
    license_expiry = DateTimeField(null=True)
    peqs_compliance_status = StringField(
        choices=[
            ('compliant', 'Compliant'),
            ('non_compliant', 'Non-Compliant'),
            ('under_review', 'Under Review'),
            ('suspended', 'Suspended')
        ],
        default='compliant'
    )
    
    # Facility status
    is_active = BooleanField(default=True)
    is_verified = BooleanField(default=False)
    operational_status = StringField(
        choices=[
            ('operational', 'Operational'),
            ('under_construction', 'Under Construction'),
            ('shutdown', 'Shutdown'),
            ('maintenance', 'Maintenance')
        ],
        default='operational'
    )
    
    # Risk assessment
    risk_level = StringField(
        choices=[
            ('low', 'Low Risk'),
            ('medium', 'Medium Risk'),
            ('high', 'High Risk'),
            ('critical', 'Critical Risk')
        ],
        default='medium'
    )
    
    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    
    # Additional metadata
    metadata = DictField(default=dict)
    
    meta = {
        'collection': 'industrial_facilities',
        'indexes': [
            'code',
            'organization_id',
            'facility_type',
            'is_active',
            'is_verified',
            'operational_status',
            'peqs_compliance_status',
            'risk_level',
            'created_at'
        ]
    }
    
    def __str__(self):
        return f"{self.name} ({self.code})"
    
    @property
    def location_string(self):
        """Get location as a formatted string"""
        location_parts = []
        if self.city:
            location_parts.append(self.city)
        if self.state:
            location_parts.append(self.state)
        if self.country:
            location_parts.append(self.country)
        return ', '.join(location_parts)
    
    def is_license_expired(self):
        """Check if environmental license is expired"""
        if not self.license_expiry:
            return False
        return datetime.utcnow() > self.license_expiry

class SensorNode(Document):
    """Sensor node model for monitoring equipment"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Node identification
    node_id = StringField(required=True, unique=True, max_length=50)
    name = StringField(required=True, max_length=100)
    
    # Facility relationship
    facility_id = StringField(required=True)
    facility_name = StringField(required=True)
    organization_id = StringField(required=True)
    zone_id = StringField(default='')
    
    # Sensor specifications
    sensor_type = StringField(
        choices=[
            ('mq135', 'MQ-135 Air Quality'),
            ('mq7', 'MQ-7 Carbon Monoxide'),
            ('pm25', 'PM2.5 Particulate Matter'),
            ('sgp30', 'SGP30 TVOC/eCO2'),
            ('dht22', 'DHT22 Temperature/Humidity'),
            ('multi', 'Multi-sensor Array'),
            ('custom', 'Custom Sensor')
        ],
        default='multi'
    )
    
    # Location within facility
    location_description = StringField(max_length=200, default='')
    floor_level = StringField(max_length=50, default='')
    department = StringField(max_length=100, default='')
    
    # Geographic coordinates
    latitude = FloatField()
    longitude = FloatField()
    
    # Sensor configuration
    sampling_interval = IntField(default=60)  # seconds
    reporting_interval = IntField(default=300)  # seconds (5 minutes)
    calibration_date = DateTimeField(null=True)
    
    # Threshold settings (PEQS standards)
    pm25_threshold = FloatField(default=75.0)  # μg/m³ (PEQS standard)
    co_threshold = FloatField(default=10.0)   # ppm (PEQS standard)
    voc_threshold = FloatField(default=500.0) # ppb (PEQS standard)
    temperature_range = DictField(default={'min': -10.0, 'max': 50.0})
    humidity_range = DictField(default={'min': 10.0, 'max': 90.0})
    
    # Node status
    is_active = BooleanField(default=True)
    battery_level = FloatField(default=100.0)
    signal_strength = IntField(default=100)
    last_communication = DateTimeField(null=True)
    
    # Operational status
    status = StringField(
        choices=[
            ('online', 'Online'),
            ('offline', 'Offline'),
            ('maintenance', 'Maintenance'),
            ('error', 'Error'),
            ('calibrating', 'Calibrating')
        ],
        default='online'
    )
    
    # Timestamps
    installed_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    
    # Additional metadata
    metadata = DictField(default=dict)
    
    meta = {
        'collection': 'sensor_nodes',
        'indexes': [
            'node_id',
            'facility_id',
            'organization_id',
            'sensor_type',
            'is_active',
            'status',
            'installed_at',
            'last_communication'
        ]
    }
    
    def __str__(self):
        return f"{self.name} ({self.node_id})"
    
    def is_online(self):
        """Check if sensor node is online"""
        if not self.last_communication:
            return False
        
        # Consider offline if no communication for more than 1 hour
        time_diff = datetime.utcnow() - self.last_communication
        return time_diff.total_seconds() < 3600
    
    def needs_calibration(self):
        """Check if sensor needs calibration"""
        if not self.calibration_date:
            return True
        
        # Calibrate every 6 months
        time_diff = datetime.utcnow() - self.calibration_date
        return time_diff.days > 180
    
    def get_battery_status(self):
        """Get battery status description"""
        if self.battery_level > 80:
            return 'excellent'
        elif self.battery_level > 60:
            return 'good'
        elif self.battery_level > 40:
            return 'fair'
        elif self.battery_level > 20:
            return 'low'
        else:
            return 'critical'

class FacilityAlert(Document):
    """Facility alerts and notifications"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Alert information
    alert_type = StringField(
        choices=[
            ('threshold_exceeded', 'Threshold Exceeded'),
            ('sensor_offline', 'Sensor Offline'),
            ('license_expiry', 'License Expiry'),
            ('maintenance_required', 'Maintenance Required'),
            ('violation_detected', 'Violation Detected'),
            ('system_error', 'System Error')
        ],
        required=True
    )
    
    # Related entities
    facility_id = StringField(required=True)
    facility_name = StringField(required=True)
    organization_id = StringField(required=True)
    sensor_node_id = StringField()  # Optional
    
    # Alert details
    title = StringField(required=True, max_length=200)
    message = StringField(required=True, max_length=1000)
    severity = StringField(
        choices=[
            ('info', 'Info'),
            ('warning', 'Warning'),
            ('critical', 'Critical'),
            ('emergency', 'Emergency')
        ],
        default='warning'
    )
    
    # Alert status
    is_resolved = BooleanField(default=False)
    is_acknowledged = BooleanField(default=False)
    acknowledged_by = StringField()  # User ID
    acknowledged_at = DateTimeField(null=True)
    resolved_by = StringField()  # User ID
    resolved_at = DateTimeField(null=True)
    
    # Alert data
    alert_data = DictField(default=dict)  # Store sensor readings, thresholds, etc.
    
    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    
    meta = {
        'collection': 'facility_alerts',
        'indexes': [
            'facility_id',
            'organization_id',
            'alert_type',
            'severity',
            'is_resolved',
            'is_acknowledged',
            'created_at'
        ]
    }
    
    def __str__(self):
        return f"{self.title} ({self.facility_name})"
    
    def acknowledge(self, user_id):
        """Acknowledge the alert"""
        self.is_acknowledged = True
        self.acknowledged_by = user_id
        self.acknowledged_at = datetime.utcnow()
        self.save()
    
    def resolve(self, user_id):
        """Resolve the alert"""
        self.is_resolved = True
        self.resolved_by = user_id
        self.resolved_at = datetime.utcnow()
        self.save()

class FacilityCompliance(Document):
    """Facility compliance tracking"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Facility information
    facility_id = StringField(required=True)
    facility_name = StringField(required=True)
    organization_id = StringField(required=True)
    
    # Compliance period
    compliance_period = StringField(required=True)  # e.g., "2024-Q1"
    start_date = DateTimeField(required=True)
    end_date = DateTimeField(required=True)
    
    # Compliance metrics
    total_readings = IntField(default=0)
    compliant_readings = IntField(default=0)
    non_compliant_readings = IntField(default=0)
    compliance_percentage = FloatField(default=0.0)
    
    # Violation summary
    total_violations = IntField(default=0)
    critical_violations = IntField(default=0)
    major_violations = IntField(default=0)
    minor_violations = IntField(default=0)
    
    # PEQS standards
    pm25_compliance = FloatField(default=100.0)
    co_compliance = FloatField(default=100.0)
    voc_compliance = FloatField(default=100.0)
    
    # Overall status
    overall_status = StringField(
        choices=[
            ('excellent', 'Excellent'),
            ('good', 'Good'),
            ('fair', 'Fair'),
            ('poor', 'Poor'),
            ('critical', 'Critical')
        ],
        default='good'
    )
    
    # Recommendations
    recommendations = ListField(StringField(), default=list)
    
    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    
    meta = {
        'collection': 'facility_compliance',
        'indexes': [
            'facility_id',
            'organization_id',
            'compliance_period',
            'start_date',
            'end_date',
            'overall_status',
            'compliance_percentage'
        ]
    }
    
    def __str__(self):
        return f"{self.facility_name} - {self.compliance_period}"
    
    def calculate_compliance_percentage(self):
        """Calculate compliance percentage"""
        if self.total_readings > 0:
            self.compliance_percentage = (self.compliant_readings / self.total_readings) * 100
        else:
            self.compliance_percentage = 100.0
        return self.compliance_percentage
    
    def update_overall_status(self):
        """Update overall compliance status"""
        if self.compliance_percentage >= 95:
            self.overall_status = 'excellent'
        elif self.compliance_percentage >= 85:
            self.overall_status = 'good'
        elif self.compliance_percentage >= 70:
            self.overall_status = 'fair'
        elif self.compliance_percentage >= 50:
            self.overall_status = 'poor'
        else:
            self.overall_status = 'critical'
        
        self.save()