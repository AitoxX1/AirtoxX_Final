from mongoengine import Document, StringField, DateTimeField, BooleanField, ListField, DictField
from datetime import datetime
import uuid

class User(Document):
    """Custom User model using MongoEngine - No migrations needed!"""
    
    # Primary key
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Authentication fields
    email = StringField(required=True, unique=True)
    password = StringField(required=True)
    
    # User profile
    first_name = StringField(max_length=50, default='')
    last_name = StringField(max_length=50, default='')
    phone = StringField(max_length=20, default='')
    
    # Role-based access control
    ROLE_CHOICES = [
        ('super_admin', 'Super Admin'),
        ('epa_authority', 'EPA Authority'),
        ('enforcement_officer', 'Enforcement Officer'),
        ('facility_owner', 'Facility Owner'),
        ('facility_manager', 'Facility Manager'),
    ]
    role = StringField(choices=ROLE_CHOICES, default='facility_manager')
    
    # Organization/tenant information
    organization_id = StringField()  # Optional for regulatory roles (epa_authority, enforcement_officer)
    organization_name = StringField()
    
    # Status and permissions
    is_active = BooleanField(default=True)
    is_staff = BooleanField(default=False)
    is_superuser = BooleanField(default=False)
    
    # Timestamps
    date_joined = DateTimeField(default=datetime.utcnow)
    last_login = DateTimeField(null=True)
    updated_at = DateTimeField(default=datetime.utcnow)
    
    # Additional metadata
    metadata = DictField(default=dict)
    
    # Meta class for MongoDB
    meta = {
        'collection': 'users',
        'indexes': [
            'email',
            'organization_id',
            'role',
            'is_active',
            'date_joined'
        ]
    }
    
    def __str__(self):
        return f"{self.email} ({self.role})"
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()
    
    @property
    def is_authenticated(self):
        """Always return True for authenticated users (required by Django REST Framework)"""
        return True
    
    @property
    def is_anonymous(self):
        """Always return False for authenticated users (required by Django REST Framework)"""
        return False
    
    def has_role(self, role):
        """Check if user has specific role"""
        return self.role == role
    
    def has_any_role(self, roles):
        """Check if user has any of the specified roles"""
        return self.role in roles
    
    def is_epa_authority(self):
        """Check if user is EPA Authority"""
        return self.role == 'epa_authority'
    
    def is_facility_owner(self):
        """Check if user is Facility Owner"""
        return self.role == 'facility_owner'
    
    def is_facility_staff(self):
        """Check if user is any facility staff role"""
        return self.role in ['facility_owner', 'facility_manager']
    
    def can_manage_facilities(self):
        """Check if user can manage facilities"""
        return self.role in ['epa_authority', 'enforcement_officer', 'facility_owner', 'facility_manager']
    
    def can_view_all_facilities(self):
        """Check if user can view all facilities"""
        return self.role in ['super_admin', 'epa_authority', 'enforcement_officer']
    
    def can_create_violations(self):
        """Check if user can create violations"""
        return self.role in ['super_admin', 'epa_authority', 'enforcement_officer']
    
    def can_manage_violations(self):
        """Check if user can manage violations"""
        return self.role in ['super_admin', 'epa_authority', 'enforcement_officer', 'facility_owner']

class Organization(Document):
    """Organization/Tenant model for multi-tenancy"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    name = StringField(required=True, max_length=200)
    code = StringField(required=True, unique=True, max_length=50)
    
    # Organization type
    TYPE_CHOICES = [
        ('epa', 'Environmental Protection Agency'),
        ('industrial', 'Industrial Facility'),
        ('consulting', 'Consulting Firm'),
        ('government', 'Government Agency'),
    ]
    org_type = StringField(choices=TYPE_CHOICES, default='industrial')
    
    # Contact information
    email = StringField(required=True)
    phone = StringField(max_length=20, default='')
    address = StringField(max_length=500, default='')
    
    # Status
    is_active = BooleanField(default=True)
    verified = BooleanField(default=False)
    
    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    
    # Additional metadata
    metadata = DictField(default=dict)
    
    meta = {
        'collection': 'organizations',
        'indexes': [
            'code',
            'org_type',
            'is_active',
            'verified'
        ]
    }
    
    def __str__(self):
        return f"{self.name} ({self.code})"

class UserSession(Document):
    """User session tracking"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = StringField(required=True)
    session_key = StringField(required=True, unique=True)
    
    # Session data
    ip_address = StringField(default='')
    user_agent = StringField(default='')
    device_info = DictField(default=dict)
    
    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow)
    last_activity = DateTimeField(default=datetime.utcnow)
    expires_at = DateTimeField()
    
    # Status
    is_active = BooleanField(default=True)
    
    meta = {
        'collection': 'user_sessions',
        'indexes': [
            'user_id',
            'session_key',
            'is_active',
            'expires_at',
            'last_activity'
        ]
    }
    
    def is_expired(self):
        """Check if session is expired"""
        from datetime import datetime
        return datetime.utcnow() > self.expires_at