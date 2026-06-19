from mongoengine import Document, StringField, DateTimeField, BooleanField, ListField, DictField, ReferenceField
from datetime import datetime
import uuid

class RolePermission(Document):
    """Role-based permission configuration"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Role information
    role = StringField(required=True, unique=True)
    role_display_name = StringField(required=True)
    description = StringField(default='')
    
    # Permissions list
    permissions = ListField(StringField(), default=list)
    
    # Status
    is_active = BooleanField(default=True)
    
    # Audit trail
    created_by = StringField()
    created_at = DateTimeField(default=datetime.utcnow)
    updated_by = StringField()
    updated_at = DateTimeField(default=datetime.utcnow)
    
    # System role flag (prevents deletion of system roles)
    is_system_role = BooleanField(default=False)
    
    meta = {
        'collection': 'role_permissions',
        'indexes': [
            {'fields': ['role'], 'unique': True},
            {'fields': ['is_active']},
        ]
    }
    
    def to_dict(self):
        return {
            'id': self.id,
            'role': self.role,
            'role_display_name': self.role_display_name,
            'description': self.description,
            'permissions': self.permissions,
            'is_active': self.is_active,
            'is_system_role': self.is_system_role,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class PermissionAuditLog(Document):
    """Audit log for permission changes"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Action details
    action = StringField(required=True)  # 'create', 'update', 'delete'
    role = StringField(required=True)
    
    # Changes made
    old_permissions = ListField(StringField(), default=list)
    new_permissions = ListField(StringField(), default=list)
    
    # Who made the change
    changed_by = StringField(required=True)
    changed_by_name = StringField()
    changed_by_role = StringField()
    
    # Timestamp
    timestamp = DateTimeField(default=datetime.utcnow)
    
    # Additional info
    reason = StringField(default='')
    ip_address = StringField()
    
    meta = {
        'collection': 'permission_audit_logs',
        'indexes': [
            {'fields': ['role']},
            {'fields': ['changed_by']},
            {'fields': ['timestamp']},
            {'fields': ['action']},
        ]
    }
    
    def to_dict(self):
        return {
            'id': self.id,
            'action': self.action,
            'role': self.role,
            'old_permissions': self.old_permissions,
            'new_permissions': self.new_permissions,
            'changed_by': self.changed_by,
            'changed_by_name': self.changed_by_name,
            'changed_by_role': self.changed_by_role,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'reason': self.reason,
            'ip_address': self.ip_address,
        }
