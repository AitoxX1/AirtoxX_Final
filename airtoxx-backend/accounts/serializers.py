from rest_framework import serializers
from .models import User, Organization
from mongoengine import DoesNotExist
import logging
from datetime import datetime
from .password_utils import make_password, check_password

logger = logging.getLogger(__name__)

class UserSerializer(serializers.Serializer):
    """
    User serializer for MongoDB User model.
    """
    id = serializers.CharField(read_only=True)
    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=50, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=50, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    role = serializers.ChoiceField(choices=User.ROLE_CHOICES, read_only=True)
    organization_id = serializers.CharField(read_only=True)
    organization_name = serializers.CharField(read_only=True)
    is_active = serializers.BooleanField(read_only=True)
    date_joined = serializers.DateTimeField(read_only=True)
    last_login = serializers.DateTimeField(read_only=True)
    full_name = serializers.SerializerMethodField()
    
    def get_full_name(self, obj):
        return obj.full_name
    
    def validate_email(self, value):
        """Validate email uniqueness."""
        if User.objects(email=value).first():
            raise serializers.ValidationError("Email already exists.")
        return value

class SuperAdminUserSerializer(serializers.Serializer):
    """
    User serializer for Super Admin operations - allows role assignment.
    """
    id = serializers.CharField(read_only=True)
    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=50, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=50, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    role = serializers.ChoiceField(choices=User.ROLE_CHOICES)
    organization_id = serializers.CharField()
    organization_name = serializers.CharField(read_only=True)
    is_active = serializers.BooleanField()
    date_joined = serializers.DateTimeField(read_only=True)
    last_login = serializers.DateTimeField(read_only=True)
    full_name = serializers.SerializerMethodField()
    
    def get_full_name(self, obj):
        return obj.full_name
    
    def validate_email(self, value):
        """Validate email uniqueness."""
        # Skip validation for existing users (when updating)
        if hasattr(self, 'instance') and self.instance and self.instance.email == value:
            return value
        if User.objects(email=value).first():
            raise serializers.ValidationError("Email already exists.")
        return value
    
    def validate_organization_id(self, value):
        """Validate organization exists."""
        try:
            Organization.objects.get(id=value)
        except DoesNotExist:
            raise serializers.ValidationError("Organization not found.")
        return value

class SuperAdminUserCreateSerializer(serializers.Serializer):
    """
    User creation serializer for Super Admin - allows role assignment and organization selection.
    """
    email = serializers.EmailField()
    password = serializers.CharField(min_length=8, write_only=True)
    first_name = serializers.CharField(max_length=50, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=50, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    role = serializers.ChoiceField(choices=User.ROLE_CHOICES)
    organization_id = serializers.CharField(required=False)
    is_active = serializers.BooleanField(default=True)

class UserRegistrationSerializer(serializers.Serializer):
    """
    User registration serializer.
    """
    email = serializers.EmailField()
    password = serializers.CharField(min_length=8, write_only=True)
    first_name = serializers.CharField(max_length=50, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=50, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    organization_name = serializers.CharField(max_length=200)
    organization_code = serializers.CharField(max_length=50)
    
    def validate_email(self, value):
        """Validate email uniqueness."""
        if User.objects(email=value).first():
            raise serializers.ValidationError("Email already exists.")
        return value
    
    def create(self, validated_data):
        """Create a new user with organization."""
        # Extract organization data
        org_name = validated_data.pop('organization_name')
        org_code = validated_data.pop('organization_code')
        user_email = validated_data['email']
        
        # Create organization
        organization = Organization(
            name=org_name,
            code=org_code,
            email=user_email,  # Use user's email as organization email
            is_active=True
        )
        organization.save()
        
        # Create user
        user = User(
            email=validated_data['email'],
            password=make_password(validated_data['password']),
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            phone=validated_data.get('phone', ''),
            organization_id=str(organization.id),
            organization_name=organization.name,
            role='facility_owner',
            is_active=True
        )
        user.save()
        
        return user

class PasswordChangeSerializer(serializers.Serializer):
    """
    Password change serializer.
    """
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(min_length=8, write_only=True)
    confirm_password = serializers.CharField(write_only=True)
    
    def validate_old_password(self, value):
        """Validate that the old password is correct."""
        user = self.context['request'].user
        if not check_password(value, user.password):
            raise serializers.ValidationError("Current password is incorrect.")
        return value
    
    def validate(self, attrs):
        """Validate password change."""
        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError("New passwords don't match.")
        return attrs
    
    def save(self):
        """Save the new password."""
        user = self.context['request'].user
        user.password = make_password(self.validated_data['new_password'])
        user.updated_at = datetime.utcnow()
        user.save()
        return user

class OrganizationSerializer(serializers.Serializer):
    """
    Organization serializer.
    """
    id = serializers.CharField(read_only=True)
    name = serializers.CharField(max_length=200)
    code = serializers.CharField(max_length=50)
    description = serializers.CharField(required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    state = serializers.CharField(max_length=100, required=False, allow_blank=True)
    zip_code = serializers.CharField(max_length=20, required=False, allow_blank=True)
    country = serializers.CharField(max_length=100, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    website = serializers.URLField(required=False, allow_blank=True)
    is_active = serializers.BooleanField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)