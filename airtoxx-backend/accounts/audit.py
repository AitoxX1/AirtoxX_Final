"""
Security Audit Logging Service (BACKEND E018)
Comprehensive audit trail system for compliance and security monitoring
"""

from mongoengine import Document, StringField, DateTimeField, DictField, IntField
from datetime import datetime
import uuid
import json


class AuditLog(Document):
    """Security audit log entry for tracking all system activities"""
    
    # Unique identifier
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # User information
    user_id = StringField(required=True)
    user_email = StringField(required=True)
    user_role = StringField(required=True)
    organization_id = StringField(required=True)
    
    # Action details
    action = StringField(required=True)  # e.g., 'LOGIN', 'VIOLATION_CREATED', 'FACILITY_UPDATED'
    resource = StringField(required=True)  # e.g., 'facility', 'violation', 'user'
    resource_id = StringField()  # ID of the affected resource
    
    # Request details
    ip_address = StringField(required=True)
    user_agent = StringField(default='')
    request_method = StringField()  # GET, POST, PUT, DELETE
    request_path = StringField()
    
    # Action metadata
    before_state = DictField(default=dict)  # State before the action
    after_state = DictField(default=dict)   # State after the action
    changes = DictField(default=dict)       # Specific changes made
    
    # Security and compliance
    severity = StringField(choices=['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'], default='MEDIUM')
    status = StringField(choices=['SUCCESS', 'FAILED', 'DENIED'], default='SUCCESS')
    error_message = StringField(default='')
    
    # Compliance fields
    compliance_flags = DictField(default=dict)  # PEQS compliance related flags
    violation_related = StringField(default='')  # Link to violation if applicable
    
    # Timestamps
    timestamp = DateTimeField(default=datetime.utcnow)
    
    # Meta class
    meta = {
        'collection': 'audit_logs',
        'indexes': [
            'user_id',
            'organization_id',
            'action',
            'resource',
            'severity',
            'status',
            'timestamp',
            'ip_address'
        ]
    }


class AuditService:
    """Service class for handling audit logging operations"""
    
    @staticmethod
    def log_action(
        user,
        action,
        resource,
        resource_id=None,
        ip_address='',
        user_agent='',
        request_method=None,
        request_path=None,
        before_state=None,
        after_state=None,
        severity='MEDIUM',
        status='SUCCESS',
        error_message='',
        compliance_flags=None,
        violation_related=None
    ):
        """
        Create an audit log entry
        
        Args:
            user: User object who performed the action
            action: Action performed (e.g., 'LOGIN', 'VIOLATION_CREATED')
            resource: Resource affected (e.g., 'facility', 'violation')
            resource_id: ID of the affected resource
            ip_address: IP address of the request
            user_agent: User agent string
            request_method: HTTP method (GET, POST, PUT, DELETE)
            request_path: Request path
            before_state: State before the action
            after_state: State after the action
            severity: Severity level (LOW, MEDIUM, HIGH, CRITICAL)
            status: Action status (SUCCESS, FAILED, DENIED)
            error_message: Error message if status is FAILED
            compliance_flags: PEQS compliance related flags
            violation_related: Link to violation if applicable
        """
        try:
            # Calculate changes if before and after states are provided
            changes = {}
            if before_state and after_state:
                changes = AuditService._calculate_changes(before_state, after_state)
            
            audit_log = AuditLog(
                user_id=str(user.id),
                user_email=user.email,
                user_role=user.role,
                organization_id=user.organization_id,
                action=action,
                resource=resource,
                resource_id=resource_id,
                ip_address=ip_address,
                user_agent=user_agent,
                request_method=request_method,
                request_path=request_path,
                before_state=before_state or {},
                after_state=after_state or {},
                changes=changes,
                severity=severity,
                status=status,
                error_message=error_message,
                compliance_flags=compliance_flags or {},
                violation_related=violation_related or ''
            )
            
            audit_log.save()
            return audit_log
            
        except Exception as e:
            # Log the error but don't raise it to avoid breaking the main operation
            print(f"Audit logging failed: {str(e)}")
            return None
    
    @staticmethod
    def _calculate_changes(before, after):
        """Calculate the differences between before and after states"""
        changes = {}
        
        # Get all unique keys from both states
        all_keys = set(before.keys()) | set(after.keys())
        
        for key in all_keys:
            before_val = before.get(key)
            after_val = after.get(key)
            
            if before_val != after_val:
                changes[key] = {
                    'before': before_val,
                    'after': after_val
                }
        
        return changes
    
    @staticmethod
    def get_audit_logs(
        organization_id=None,
        user_id=None,
        action=None,
        resource=None,
        severity=None,
        status=None,
        start_date=None,
        end_date=None,
        limit=100,
        offset=0
    ):
        """
        Retrieve audit logs with filtering options
        
        Args:
            organization_id: Filter by organization
            user_id: Filter by user
            action: Filter by action type
            resource: Filter by resource type
            severity: Filter by severity level
            status: Filter by status
            start_date: Filter by start date
            end_date: Filter by end date
            limit: Maximum number of results
            offset: Pagination offset
        
        Returns:
            List of audit log entries
        """
        query = {}
        
        if organization_id:
            query['organization_id'] = organization_id
        if user_id:
            query['user_id'] = user_id
        if action:
            query['action'] = action
        if resource:
            query['resource'] = resource
        if severity:
            query['severity'] = severity
        if status:
            query['status'] = status
        if start_date:
            query['timestamp__gte'] = start_date
        if end_date:
            query['timestamp__lte'] = end_date
        
        logs = AuditLog.objects(**query).order_by('-timestamp')[offset:offset + limit]
        return list(logs)
    
    @staticmethod
    def get_compliance_report(organization_id, start_date, end_date):
        """
        Generate compliance report for an organization
        
        Args:
            organization_id: Organization ID
            start_date: Report start date
            end_date: Report end date
        
        Returns:
            Compliance report data
        """
        query = {
            'organization_id': organization_id,
            'timestamp__gte': start_date,
            'timestamp__lte': end_date
        }
        
        logs = AuditLog.objects(**query)
        
        # Calculate statistics
        total_actions = logs.count()
        critical_actions = logs.filter(severity='CRITICAL').count()
        failed_actions = logs.filter(status='FAILED').count()
        violation_related = logs.filter(violation_related__ne='').count()
        
        # Action breakdown
        action_breakdown = {}
        for log in logs:
            action = log.action
            if action not in action_breakdown:
                action_breakdown[action] = 0
            action_breakdown[action] += 1
        
        return {
            'total_actions': total_actions,
            'critical_actions': critical_actions,
            'failed_actions': failed_actions,
            'violation_related': violation_related,
            'action_breakdown': action_breakdown,
            'compliance_rate': ((total_actions - failed_actions) / total_actions * 100) if total_actions > 0 else 100
        }
    
    @staticmethod
    def cleanup_old_logs(days_to_keep=90):
        """
        Clean up audit logs older than specified days
        
        Args:
            days_to_keep: Number of days to keep logs
        """
        from datetime import datetime, timedelta
        
        cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
        deleted_count = AuditLog.objects(timestamp__lt=cutoff_date).delete()
        
        return deleted_count


# Predefined action types for consistency
class AuditActions:
    """Predefined audit action types"""
    
    # Authentication actions
    LOGIN = 'LOGIN'
    LOGIN_FAILED = 'LOGIN_FAILED'
    LOGOUT = 'LOGOUT'
    PASSWORD_CHANGED = 'PASSWORD_CHANGED'
    PASSWORD_RESET = 'PASSWORD_RESET'
    
    # User management actions
    USER_CREATED = 'USER_CREATED'
    USER_UPDATED = 'USER_UPDATED'
    USER_DELETED = 'USER_DELETED'
    USER_ROLE_CHANGED = 'USER_ROLE_CHANGED'
    
    # Facility actions
    FACILITY_CREATED = 'FACILITY_CREATED'
    FACILITY_UPDATED = 'FACILITY_UPDATED'
    FACILITY_DELETED = 'FACILITY_DELETED'
    FACILITY_STATUS_CHANGED = 'FACILITY_STATUS_CHANGED'
    
    # Violation actions
    VIOLATION_CREATED = 'VIOLATION_CREATED'
    VIOLATION_UPDATED = 'VIOLATION_UPDATED'
    VIOLATION_APPROVED = 'VIOLATION_APPROVED'
    VIOLATION_REJECTED = 'VIOLATION_REJECTED'
    VIOLATION_APPEALED = 'VIOLATION_APPEALED'
    
    # Sensor actions
    SENSOR_DATA_RECEIVED = 'SENSOR_DATA_RECEIVED'
    SENSOR_CALIBRATED = 'SENSOR_CALIBRATED'
    SENSOR_STATUS_CHANGED = 'SENSOR_STATUS_CHANGED'
    
    # System actions
    SYSTEM_ERROR = 'SYSTEM_ERROR'
    SYSTEM_MAINTENANCE = 'SYSTEM_MAINTENANCE'
    BACKUP_CREATED = 'BACKUP_CREATED'
    
    # Compliance actions
    COMPLIANCE_REPORT_GENERATED = 'COMPLIANCE_REPORT_GENERATED'
    COMPLIANCE_VIOLATION = 'COMPLIANCE_VIOLATION'
    COMPLIANCE_WARNING = 'COMPLIANCE_WARNING'


class AuditResources:
    """Predefined audit resource types"""
    
    USER = 'user'
    FACILITY = 'facility'
    VIOLATION = 'violation'
    SENSOR = 'sensor'
    ORGANIZATION = 'organization'
    SYSTEM = 'system'
    COMPLIANCE = 'compliance'