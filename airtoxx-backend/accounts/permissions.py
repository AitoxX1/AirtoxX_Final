"""
Role-based permissions for AirToxX backend.

This module provides centralized permission enforcement including:
- Historical data limits based on user role
- Read-only enforcement for facility owner/manager roles
"""

from rest_framework import permissions, status
from rest_framework.response import Response
from datetime import datetime, timedelta
from functools import wraps

# Role-based configuration
ROLE_CONFIG = {
    'super_admin': {
        'can_edit_data': True,
        'can_create_violations': True,
        'can_manage_fines': True,
        'can_view_all_organizations': True,
        'max_historical_days': None,  # Unlimited
    },
    'epa_authority': {
        'can_edit_data': True,
        'can_create_violations': True,
        'can_manage_fines': True,
        'can_view_all_organizations': True,
        'max_historical_days': None,  # Unlimited
    },
    'enforcement_officer': {
        'can_edit_data': True,
        'can_create_violations': True,
        'can_manage_fines': False,
        'can_view_all_organizations': True,
        'max_historical_days': None,  # Unlimited
    },
    'facility_owner': {
        'can_edit_data': False,
        'can_create_violations': False,
        'can_manage_fines': False,
        'can_view_all_organizations': False,
        'max_historical_days': 365,   # 1 year
    },
    'facility_manager': {
        'can_edit_data': False,
        'can_create_violations': False,
        'can_manage_fines': False,
        'can_view_all_organizations': False,
        'max_historical_days': 30,    # 30 days
    }
}


def get_role_config(user):
    """Get role configuration for a user."""
    if not user or not hasattr(user, 'role'):
        return ROLE_CONFIG['facility_manager']  # Most restrictive default
    return ROLE_CONFIG.get(user.role, ROLE_CONFIG['facility_manager'])


def get_max_historical_days(user):
    """Get the maximum historical data days allowed for a user."""
    config = get_role_config(user)
    return config['max_historical_days']


def enforce_historical_limit(user, requested_start_date):
    """
    Enforce historical data limit based on user role.
    
    Args:
        user: The authenticated user
        requested_start_date: datetime object or None
        
    Returns:
        datetime: The enforced start date (clamped to allowed range)
    """
    max_days = get_max_historical_days(user)
    
    # If unlimited, return requested date
    if max_days is None:
        return requested_start_date
    
    # Calculate the earliest allowed date
    earliest_allowed = datetime.utcnow() - timedelta(days=max_days)
    
    # If no start date requested, use the earliest allowed
    if requested_start_date is None:
        return earliest_allowed
    
    # If requested date is earlier than allowed, clamp to earliest allowed
    if requested_start_date < earliest_allowed:
        return earliest_allowed
    
    return requested_start_date


class ReadOnlyForFacilityRoles(permissions.BasePermission):
    """
    Permission class that allows read access to all authenticated users,
    but restricts write access (POST, PUT, DELETE, PATCH) to super_admin and epa_authority.
    """
    
    def has_permission(self, request, view):
        # Allow safe methods for all authenticated users
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # For write methods, check user role
        user = request.user
        if not user or not hasattr(user, 'role'):
            return False
        
        config = get_role_config(user)
        return config['can_edit_data']


class CanManageFines(permissions.BasePermission):
    """
    Permission class that only allows fine management by super_admin and epa_authority.
    """
    
    def has_permission(self, request, view):
        user = request.user
        if not user or not hasattr(user, 'role'):
            return False
        
        config = get_role_config(user)
        return config['can_manage_fines']


class CanCreateViolations(permissions.BasePermission):
    """
    Permission class that only allows violation creation by super_admin and epa_authority.
    """
    
    def has_permission(self, request, view):
        user = request.user
        if not user or not hasattr(user, 'role'):
            return False
        
        config = get_role_config(user)
        return config['can_create_violations']


def read_only_for_facility_roles(view_func):
    """
    Decorator for function-based views that enforces read-only access
    for facility_owner and facility_manager roles.
    
    Usage:
        @api_view(['GET', 'POST'])
        @permission_classes([IsAuthenticated])
        @read_only_for_facility_roles
        def my_view(request):
            ...
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if request.method not in permissions.SAFE_METHODS:
            user = request.user
            if user and hasattr(user, 'role'):
                config = get_role_config(user)
                if not config['can_edit_data']:
                    return Response({
                        'status': 'error',
                        'message': 'Permission denied. Your role has read-only access. You cannot create, update, or delete data.'
                    }, status=status.HTTP_403_FORBIDDEN)
        return view_func(request, *args, **kwargs)
    return wrapper


def require_role(allowed_roles):
    """
    Decorator that requires the user to have one of the specified roles.
    
    Usage:
        @require_role(['super_admin', 'epa_authority'])
        def my_view(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            user = request.user
            if not user or not hasattr(user, 'role') or user.role not in allowed_roles:
                return Response({
                    'status': 'error',
                    'message': f'Permission denied. Required roles: {", ".join(allowed_roles)}'
                }, status=status.HTTP_403_FORBIDDEN)
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


class IsSuperAdmin(permissions.BasePermission):
    """
    Permission class that only allows access to super_admin users.
    """
    
    def has_permission(self, request, view):
        user = request.user
        return user and hasattr(user, 'role') and user.role == 'super_admin'
