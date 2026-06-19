from rest_framework import serializers
from .models import IndustrialFacility, Zone


class ZoneSerializer(serializers.Serializer):
    """Serializer for Zone model."""
    
    id = serializers.CharField(read_only=True)
    name = serializers.CharField(max_length=200)
    code = serializers.CharField(max_length=50)
    organization_id = serializers.CharField(read_only=True)
    organization_name = serializers.CharField(read_only=True)
    zone_type = serializers.ChoiceField(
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
    city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    state = serializers.CharField(max_length=100, required=False, allow_blank=True)
    country = serializers.CharField(default='Pakistan')
    latitude = serializers.FloatField(required=False)
    longitude = serializers.FloatField(required=False)
    radius_km = serializers.FloatField(default=5.0)
    risk_level = serializers.ChoiceField(
        choices=[
            ('low', 'Low Risk'),
            ('medium', 'Medium Risk'),
            ('high', 'High Risk'),
            ('critical', 'Critical Risk')
        ],
        default='medium'
    )
    is_active = serializers.BooleanField(default=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)
    
    def validate_code(self, value):
        """Validate zone code uniqueness."""
        existing_zone = Zone.objects(code=value).first()
        if existing_zone:
            if self.instance and str(existing_zone.id) == str(self.instance.id):
                return value
            raise serializers.ValidationError("Zone with this code already exists.")
        return value
    
    def validate_latitude(self, value):
        """Validate latitude range."""
        if value is not None and not (-90 <= value <= 90):
            raise serializers.ValidationError("Latitude must be between -90 and 90.")
        return value
    
    def validate_longitude(self, value):
        """Validate longitude range."""
        if value is not None and not (-180 <= value <= 180):
            raise serializers.ValidationError("Longitude must be between -180 and 180.")
        return value


class IndustrialFacilitySerializer(serializers.Serializer):
    """Serializer for IndustrialFacility model."""
    
    id = serializers.CharField(read_only=True)
    name = serializers.CharField(max_length=200)
    code = serializers.CharField(max_length=50, required=False, allow_blank=True)
    organization_id = serializers.CharField(read_only=True)
    organization_name = serializers.CharField(read_only=True)
    zone_id = serializers.CharField(required=False, allow_blank=True)
    zone_name = serializers.CharField(required=False, allow_blank=True)
    facility_type = serializers.ChoiceField(
        choices=[
            ('industrial', 'Industrial Facility'),
            ('commercial', 'Commercial Facility'),
            ('residential', 'Residential Facility'),
            ('institutional', 'Institutional Facility'),
            ('other', 'Other')
        ],
        default='industrial'
    )
    address = serializers.CharField(max_length=500, required=False, allow_blank=True)
    city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    state = serializers.CharField(max_length=100, required=False, allow_blank=True)
    country = serializers.CharField(max_length=100, default='Pakistan')
    postal_code = serializers.CharField(max_length=20, required=False, allow_blank=True)
    latitude = serializers.FloatField(required=False)
    longitude = serializers.FloatField(required=False)
    
    # IQAir sensor locator
    iqair_city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    iqair_state = serializers.CharField(max_length=100, required=False, allow_blank=True)
    iqair_country = serializers.CharField(max_length=100, required=False, allow_blank=True)
    
    contact_person = serializers.CharField(max_length=100, required=False, allow_blank=True)
    contact_email = serializers.EmailField(max_length=100, required=False, allow_blank=True)
    contact_phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    is_active = serializers.BooleanField(default=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)
    
    def validate_code(self, value):
        """Validate facility code uniqueness — skip if blank (auto-generated)."""
        if not value:
            return value
        # Check if facility with this code already exists
        existing_facility = IndustrialFacility.objects(code=value).first()
        if existing_facility:
            # If this is an update, allow the same code for the same facility
            if self.instance and str(existing_facility.id) == str(self.instance.id):
                return value
            raise serializers.ValidationError("Facility with this code already exists.")
        return value
    
    def validate_latitude(self, value):
        """Validate latitude range."""
        if value is not None and not (-90 <= value <= 90):
            raise serializers.ValidationError("Latitude must be between -90 and 90.")
        return value
    
    def validate_longitude(self, value):
        """Validate longitude range."""
        if value is not None and not (-180 <= value <= 180):
            raise serializers.ValidationError("Longitude must be between -180 and 180.")
        return value