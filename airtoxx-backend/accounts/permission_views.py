from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from datetime import datetime
from .permission_models import RolePermission, PermissionAuditLog
from .permissions import IsSuperAdmin

# Default permissions for each role
DEFAULT_ROLE_PERMISSIONS = {
    'super_admin': {
        'role_display_name': 'Super Admin',
        'description': 'Full system access with all permissions',
        'permissions': [
            # User Management
            'manage_users',
            'manage_roles',
            'manage_organizations',
            'manage_zones',
            
            # Facility Management
            'manage_facilities',
            'view_all_facilities',
            'create_facilities',
            'update_facilities',
            'delete_facilities',
            
            # Enforcement
            'create_violations',
            'view_all_violations',
            'issue_fines',
            'manage_appeals',
            'view_audit_logs',
            
            # Data Access
            'view_all_telemetry',
            'view_all_sensors',
            'view_all_alerts',
            'export_data',
            
            # System Management
            'system_settings',
            'backup_restore',
            'manage_integrations',
        ],
        'is_system_role': True
    },
    'epa_authority': {
        'role_display_name': 'EPA Authority',
        'description': 'Environmental Protection Agency authority with oversight capabilities',
        'permissions': [
            # Facility Management
            'manage_facilities',
            'view_all_facilities',
            'create_facilities',
            'update_facilities',
            'delete_facilities',
            'manage_zones',
            
            # Enforcement
            'create_violations',
            'view_all_violations',
            'issue_fines',
            'manage_appeals',
            'view_audit_logs',
            
            # Data Access
            'view_all_telemetry',
            'view_all_sensors',
            'view_all_alerts',
            'export_data',
        ],
        'is_system_role': True
    },
    'enforcement_officer': {
        'role_display_name': 'Enforcement Officer',
        'description': 'Field officer responsible for monitoring and issuing violations',
        'permissions': [
            # Enforcement
            'create_violations',
            'view_all_violations',
            
            # Data Access
            'view_all_facilities',
            'view_all_telemetry',
            'view_all_sensors',
            'view_all_alerts',
        ],
        'is_system_role': True
    },
    'facility_owner': {
        'role_display_name': 'Facility Owner',
        'description': 'Owner of industrial facilities with management access',
        'permissions': [
            # Facility Management (own only)
            'view_own_facilities',
            'update_own_facilities',
            'manage_own_sensors',
            
            # User Management (own organization)
            'manage_own_users',
            
            # Data Access (own only)
            'view_own_telemetry',
            'view_own_sensors',
            'view_own_alerts',
            'view_own_violations',
            'submit_appeals',
        ],
        'is_system_role': True
    },
    'facility_manager': {
        'role_display_name': 'Facility Manager',
        'description': 'Manager of facility operations with limited access',
        'permissions': [
            # Facility Management (own only)
            'view_own_facilities',
            'update_own_facilities',
            'manage_own_sensors',
            
            # Data Access (own only)
            'view_own_telemetry',
            'view_own_sensors',
            'view_own_alerts',
            'view_own_violations',
            'submit_appeals',
        ],
        'is_system_role': True
    }
}

ALL_PERMISSIONS = [
    # User & Organization Management
    {'id': 'manage_users', 'name': 'Manage Users', 'category': 'User Management', 'description': 'Create, update, and delete users'},
    {'id': 'manage_roles', 'name': 'Manage Roles', 'category': 'User Management', 'description': 'Modify role permissions'},
    {'id': 'manage_organizations', 'name': 'Manage Organizations', 'category': 'User Management', 'description': 'Create and manage organizations'},
    {'id': 'manage_own_users', 'name': 'Manage Own Users', 'category': 'User Management', 'description': 'Manage users within own organization'},
    
    # Facility Management
    {'id': 'manage_facilities', 'name': 'Manage Facilities', 'category': 'Facility Management', 'description': 'Create, update, and delete facilities'},
    {'id': 'view_all_facilities', 'name': 'View All Facilities', 'category': 'Facility Management', 'description': 'View facilities across all organizations'},
    {'id': 'create_facilities', 'name': 'Create Facilities', 'category': 'Facility Management', 'description': 'Create new facilities'},
    {'id': 'update_facilities', 'name': 'Update Facilities', 'category': 'Facility Management', 'description': 'Update facility information'},
    {'id': 'delete_facilities', 'name': 'Delete Facilities', 'category': 'Facility Management', 'description': 'Delete facilities'},
    {'id': 'view_own_facilities', 'name': 'View Own Facilities', 'category': 'Facility Management', 'description': 'View own organization facilities'},
    {'id': 'update_own_facilities', 'name': 'Update Own Facilities', 'category': 'Facility Management', 'description': 'Update own facilities'},
    
    # Zone Management
    {'id': 'manage_zones', 'name': 'Manage Zones', 'category': 'Zone Management', 'description': 'Create and manage industrial zones'},
    
    # Enforcement
    {'id': 'create_violations', 'name': 'Create Violations', 'category': 'Enforcement', 'description': 'Issue violation tickets'},
    {'id': 'view_all_violations', 'name': 'View All Violations', 'category': 'Enforcement', 'description': 'View violations across all organizations'},
    {'id': 'issue_fines', 'name': 'Issue Fines', 'category': 'Enforcement', 'description': 'Issue financial penalties'},
    {'id': 'manage_appeals', 'name': 'Manage Appeals', 'category': 'Enforcement', 'description': 'Review and decide on appeals'},
    {'id': 'view_own_violations', 'name': 'View Own Violations', 'category': 'Enforcement', 'description': 'View violations for own facilities'},
    {'id': 'submit_appeals', 'name': 'Submit Appeals', 'category': 'Enforcement', 'description': 'Submit appeals for violations'},
    
    # Telemetry & Sensors
    {'id': 'view_all_telemetry', 'name': 'View All Telemetry', 'category': 'Telemetry', 'description': 'View all sensor data'},
    {'id': 'view_all_sensors', 'name': 'View All Sensors', 'category': 'Telemetry', 'description': 'View all sensor devices'},
    {'id': 'view_own_telemetry', 'name': 'View Own Telemetry', 'category': 'Telemetry', 'description': 'View own sensor data'},
    {'id': 'view_own_sensors', 'name': 'View Own Sensors', 'category': 'Telemetry', 'description': 'View own sensor devices'},
    {'id': 'manage_own_sensors', 'name': 'Manage Own Sensors', 'category': 'Telemetry', 'description': 'Manage own sensor devices'},
    
    # Alerts
    {'id': 'view_all_alerts', 'name': 'View All Alerts', 'category': 'Alerts', 'description': 'View all system alerts'},
    {'id': 'view_own_alerts', 'name': 'View Own Alerts', 'category': 'Alerts', 'description': 'View alerts for own facilities'},
    
    # Data & Reports
    {'id': 'export_data', 'name': 'Export Data', 'category': 'Data & Reports', 'description': 'Export system data'},
    {'id': 'view_audit_logs', 'name': 'View Audit Logs', 'category': 'Data & Reports', 'description': 'View system audit logs'},
    
    # System Management
    {'id': 'system_settings', 'name': 'System Settings', 'category': 'System', 'description': 'Configure system settings'},
    {'id': 'backup_restore', 'name': 'Backup & Restore', 'category': 'System', 'description': 'Backup and restore system data'},
    {'id': 'manage_integrations', 'name': 'Manage Integrations', 'category': 'System', 'description': 'Manage third-party integrations'},
]


def seed_default_permissions():
    """Initialize default role permissions in database"""
    for role, config in DEFAULT_ROLE_PERMISSIONS.items():
        try:
            role_perm = RolePermission.objects.get(role=role)
            # Update if permissions changed
            if role_perm.permissions != config['permissions']:
                old_perms = list(role_perm.permissions)
                role_perm.permissions = config['permissions']
                role_perm.updated_at = datetime.utcnow()
                role_perm.save()
                print(f"✅ Updated permissions for {role}")
            else:
                print(f"✓ Permissions already up-to-date for {role}")
        except RolePermission.DoesNotExist:
            RolePermission(
                role=role,
                role_display_name=config['role_display_name'],
                description=config['description'],
                permissions=config['permissions'],
                is_system_role=config.get('is_system_role', False)
            ).save()
            print(f"✅ Created default permissions for {role}")


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsSuperAdmin])
def get_all_permissions(request):
    """Get list of all available permissions (for UI display)"""
    return Response({
        'status': 'success',
        'permissions': ALL_PERMISSIONS
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsSuperAdmin])
def get_role_permissions(request):
    """Get permissions for all roles"""
    try:
        role_perms = RolePermission.objects(is_active=True).order_by('role')
        return Response({
            'status': 'success',
            'data': [rp.to_dict() for rp in role_perms]
        })
    except Exception as e:
        return Response({
            'status': 'error',
            'message': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsSuperAdmin])
def get_role_permission_detail(request, role):
    """Get permissions for a specific role"""
    try:
        role_perm = RolePermission.objects.get(role=role)
        return Response({
            'status': 'success',
            'data': role_perm.to_dict()
        })
    except RolePermission.DoesNotExist:
        return Response({
            'status': 'error',
            'message': f'Role "{role}" not found'
        }, status=status.HTTP_404_NOT_FOUND)


@api_view(['PUT'])
@permission_classes([IsAuthenticated, IsSuperAdmin])
def update_role_permissions(request, role):
    """Update permissions for a role"""
    try:
        user = request.user
        role_perm = RolePermission.objects.get(role=role)
        
        # Get current permissions for audit log
        old_permissions = list(role_perm.permissions)
        
        # Update permissions
        new_permissions = request.data.get('permissions', [])
        role_perm.permissions = new_permissions
        role_perm.updated_by = str(user.id)
        role_perm.updated_at = datetime.utcnow()
        role_perm.save()
        
        # Create audit log
        PermissionAuditLog(
            action='update',
            role=role,
            old_permissions=old_permissions,
            new_permissions=new_permissions,
            changed_by=str(user.id),
            changed_by_name=f"{user.first_name} {user.last_name}",
            changed_by_role=user.role,
            reason=request.data.get('reason', ''),
            ip_address=request.META.get('REMOTE_ADDR', '')
        ).save()
        
        return Response({
            'status': 'success',
            'message': f'Permissions updated for {role}',
            'data': role_perm.to_dict()
        })
    except RolePermission.DoesNotExist:
        return Response({
            'status': 'error',
            'message': f'Role "{role}" not found'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({
            'status': 'error',
            'message': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsSuperAdmin])
def get_permission_audit_logs(request):
    """Get audit logs for permission changes"""
    try:
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        
        audit_logs = PermissionAuditLog.objects.order_by('-timestamp')
        total = audit_logs.count()
        
        # Pagination
        start = (page - 1) * page_size
        end = start + page_size
        logs = audit_logs[start:end]
        
        return Response({
            'status': 'success',
            'count': total,
            'page': page,
            'page_size': page_size,
            'data': [log.to_dict() for log in logs]
        })
    except Exception as e:
        return Response({
            'status': 'error',
            'message': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsSuperAdmin])
def seed_permissions(request):
    """Seed default permissions (useful for initialization)"""
    try:
        seed_default_permissions()
        return Response({
            'status': 'success',
            'message': 'Default permissions seeded successfully'
        })
    except Exception as e:
        return Response({
            'status': 'error',
            'message': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
