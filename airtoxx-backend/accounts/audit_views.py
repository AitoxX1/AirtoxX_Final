"""
Security Audit Logging Views (BACKEND E018)
API endpoints for audit log management and compliance reporting
"""

import json
from datetime import datetime, timedelta
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from mongoengine.queryset.visitor import Q

from .models import User
from .utils import jwt_required, get_user_from_token, check_permission
from .audit import AuditLog, AuditService, AuditActions, AuditResources


@csrf_exempt
@require_http_methods(["GET"])
@jwt_required
def get_audit_logs(request):
    """
    Get audit logs with filtering options
    
    Query parameters:
    - user_id: Filter by user ID
    - action: Filter by action type
    - resource: Filter by resource type
    - severity: Filter by severity level (LOW, MEDIUM, HIGH, CRITICAL)
    - status: Filter by status (SUCCESS, FAILED, DENIED)
    - start_date: Filter by start date (ISO format)
    - end_date: Filter by end date (ISO format)
    - limit: Maximum number of results (default: 100, max: 1000)
    - offset: Pagination offset (default: 0)
    """
    try:
        user = get_user_from_token(request)
        
        # Check permissions - only EPA Authority and Super Admin can access audit logs
        if not check_permission(user, ['epa_authority', 'super_admin']):
            return JsonResponse({'error': 'Insufficient permissions to access audit logs'}, status=403)
        
        # Parse query parameters
        user_id = request.GET.get('user_id')
        action = request.GET.get('action')
        resource = request.GET.get('resource')
        severity = request.GET.get('severity')
        status = request.GET.get('status')
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')
        limit = min(int(request.GET.get('limit', 100)), 1000)  # Max 1000 results
        offset = int(request.GET.get('offset', 0))
        
        # Parse dates
        start_date = None
        end_date = None
        if start_date_str:
            start_date = datetime.fromisoformat(start_date_str.replace('Z', '+00:00'))
        if end_date_str:
            end_date = datetime.fromisoformat(end_date_str.replace('Z', '+00:00'))
        
        # Build query
        query = Q()
        
        # Organization filter - users can only see logs from their organization
        query &= Q(organization_id=user.organization_id)
        
        if user_id:
            query &= Q(user_id=user_id)
        if action:
            query &= Q(action=action)
        if resource:
            query &= Q(resource=resource)
        if severity:
            query &= Q(severity=severity)
        if status:
            query &= Q(status=status)
        if start_date:
            query &= Q(timestamp__gte=start_date)
        if end_date:
            query &= Q(timestamp__lte=end_date)
        
        # Execute query
        logs = AuditLog.objects(query).order_by('-timestamp')[offset:offset + limit]
        
        # Serialize logs
        log_data = []
        for log in logs:
            log_data.append({
                'id': str(log.id),
                'user_id': log.user_id,
                'user_email': log.user_email,
                'user_role': log.user_role,
                'organization_id': log.organization_id,
                'action': log.action,
                'resource': log.resource,
                'resource_id': log.resource_id,
                'ip_address': log.ip_address,
                'user_agent': log.user_agent,
                'request_method': log.request_method,
                'request_path': log.request_path,
                'before_state': log.before_state,
                'after_state': log.after_state,
                'changes': log.changes,
                'severity': log.severity,
                'status': log.status,
                'error_message': log.error_message,
                'compliance_flags': log.compliance_flags,
                'violation_related': log.violation_related,
                'timestamp': log.timestamp.isoformat()
            })
        
        return JsonResponse({
            'logs': log_data,
            'total': AuditLog.objects(query).count(),
            'limit': limit,
            'offset': offset
        })
        
    except Exception as e:
        return JsonResponse({'error': f'Failed to retrieve audit logs: {str(e)}'}, status=500)


@csrf_exempt
@require_http_methods(["GET"])
@jwt_required
def get_compliance_report(request):
    """
    Generate compliance report for the organization
    
    Query parameters:
    - start_date: Report start date (ISO format, required)
    - end_date: Report end date (ISO format, required)
    """
    try:
        user = get_user_from_token(request)
        
        # Check permissions - only EPA Authority and Super Admin can access compliance reports
        if not check_permission(user, ['epa_authority', 'super_admin']):
            return JsonResponse({'error': 'Insufficient permissions to access compliance reports'}, status=403)
        
        # Parse query parameters
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')
        
        if not start_date_str or not end_date_str:
            return JsonResponse({'error': 'start_date and end_date are required'}, status=400)
        
        start_date = datetime.fromisoformat(start_date_str.replace('Z', '+00:00'))
        end_date = datetime.fromisoformat(end_date_str.replace('Z', '+00:00'))
        
        # Generate compliance report
        report = AuditService.get_compliance_report(
            organization_id=user.organization_id,
            start_date=start_date,
            end_date=end_date
        )
        
        # Add additional statistics
        logs_in_period = AuditLog.objects(
            organization_id=user.organization_id,
            timestamp__gte=start_date,
            timestamp__lte=end_date
        )
        
        # Top users by activity
        user_activity = {}
        for log in logs_in_period:
            user_key = f"{log.user_email} ({log.user_role})"
            if user_key not in user_activity:
                user_activity[user_key] = 0
            user_activity[user_key] += 1
        
        top_users = sorted(user_activity.items(), key=lambda x: x[1], reverse=True)[:10]
        
        # Security incidents
        security_incidents = logs_in_period.filter(
            Q(severity__in=['HIGH', 'CRITICAL']) | Q(status='FAILED')
        ).count()
        
        # PEQS compliance violations
        compliance_violations = logs_in_period.filter(
            action=AuditActions.COMPLIANCE_VIOLATION
        ).count()
        
        report.update({
            'period_start': start_date.isoformat(),
            'period_end': end_date.isoformat(),
            'top_users': [{'user': user, 'activity_count': count} for user, count in top_users],
            'security_incidents': security_incidents,
            'compliance_violations': compliance_violations
        })
        
        return JsonResponse(report)
        
    except Exception as e:
        return JsonResponse({'error': f'Failed to generate compliance report: {str(e)}'}, status=500)


@csrf_exempt
@require_http_methods(["GET"])
@jwt_required
def get_audit_statistics(request):
    """
    Get audit statistics for the organization
    
    Query parameters:
    - days: Number of days to analyze (default: 30, max: 365)
    """
    try:
        user = get_user_from_token(request)
        
        # Check permissions - only EPA Authority and Super Admin can access statistics
        if not check_permission(user, ['epa_authority', 'super_admin']):
            return JsonResponse({'error': 'Insufficient permissions to access audit statistics'}, status=403)
        
        # Parse query parameters
        days = min(int(request.GET.get('days', 30)), 365)  # Max 1 year
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Get logs for the period
        logs = AuditLog.objects(
            organization_id=user.organization_id,
            timestamp__gte=start_date
        )
        
        # Calculate statistics
        total_logs = logs.count()
        
        # Daily activity
        daily_activity = {}
        for log in logs:
            day = log.timestamp.date().isoformat()
            if day not in daily_activity:
                daily_activity[day] = 0
            daily_activity[day] += 1
        
        # Action breakdown
        action_breakdown = {}
        severity_breakdown = {}
        status_breakdown = {}
        
        for log in logs:
            # Action breakdown
            action = log.action
            action_breakdown[action] = action_breakdown.get(action, 0) + 1
            
            # Severity breakdown
            severity = log.severity
            severity_breakdown[severity] = severity_breakdown.get(severity, 0) + 1
            
            # Status breakdown
            status = log.status
            status_breakdown[status] = status_breakdown.get(status, 0) + 1
        
        # Recent critical events
        recent_critical = logs.filter(severity='CRITICAL').order_by('-timestamp')[:10]
        critical_events = []
        for log in recent_critical:
            critical_events.append({
                'id': str(log.id),
                'action': log.action,
                'resource': log.resource,
                'user_email': log.user_email,
                'timestamp': log.timestamp.isoformat(),
                'status': log.status,
                'error_message': log.error_message
            })
        
        return JsonResponse({
            'total_logs': total_logs,
            'period_days': days,
            'daily_activity': daily_activity,
            'action_breakdown': action_breakdown,
            'severity_breakdown': severity_breakdown,
            'status_breakdown': status_breakdown,
            'recent_critical_events': critical_events
        })
        
    except Exception as e:
        return JsonResponse({'error': f'Failed to retrieve audit statistics: {str(e)}'}, status=500)


@csrf_exempt
@require_http_methods(["DELETE"])
@jwt_required
def cleanup_old_logs(request):
    """
    Clean up old audit logs
    
    Body parameters:
    - days_to_keep: Number of days to keep logs (default: 90, min: 30, max: 365)
    """
    try:
        user = get_user_from_token(request)
        
        # Only Super Admin can cleanup logs
        if not check_permission(user, ['super_admin']):
            return JsonResponse({'error': 'Insufficient permissions to cleanup audit logs'}, status=403)
        
        # Parse request body
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON in request body'}, status=400)
        
        days_to_keep = data.get('days_to_keep', 90)
        
        # Validate days_to_keep
        if not isinstance(days_to_keep, int) or days_to_keep < 30 or days_to_keep > 365:
            return JsonResponse({'error': 'days_to_keep must be between 30 and 365'}, status=400)
        
        # Cleanup old logs
        deleted_count = AuditService.cleanup_old_logs(days_to_keep)
        
        # Log the cleanup action
        AuditService.log_action(
            user=user,
            action=AuditActions.SYSTEM_MAINTENANCE,
            resource=AuditResources.SYSTEM,
            ip_address=request.META.get('REMOTE_ADDR', ''),
            before_state={'old_logs_count': deleted_count},
            after_state={'cleanup_completed': True},
            severity='MEDIUM',
            compliance_flags={'cleanup_days': days_to_keep}
        )
        
        return JsonResponse({
            'message': f'Successfully cleaned up {deleted_count} old audit logs',
            'deleted_count': deleted_count,
            'days_to_keep': days_to_keep
        })
        
    except Exception as e:
        return JsonResponse({'error': f'Failed to cleanup audit logs: {str(e)}'}, status=500)


@csrf_exempt
@require_http_methods(["GET"])
@jwt_required
def get_audit_actions(request):
    """
    Get available audit action types
    """
    try:
        user = get_user_from_token(request)
        
        # Check permissions
        if not check_permission(user, ['epa_authority', 'super_admin']):
            return JsonResponse({'error': 'Insufficient permissions'}, status=403)
        
        # Return available action types
        actions = {
            'authentication': [
                AuditActions.LOGIN,
                AuditActions.LOGIN_FAILED,
                AuditActions.LOGOUT,
                AuditActions.PASSWORD_CHANGED,
                AuditActions.PASSWORD_RESET
            ],
            'user_management': [
                AuditActions.USER_CREATED,
                AuditActions.USER_UPDATED,
                AuditActions.USER_DELETED,
                AuditActions.USER_ROLE_CHANGED
            ],
            'facility': [
                AuditActions.FACILITY_CREATED,
                AuditActions.FACILITY_UPDATED,
                AuditActions.FACILITY_DELETED,
                AuditActions.FACILITY_STATUS_CHANGED
            ],
            'violation': [
                AuditActions.VIOLATION_CREATED,
                AuditActions.VIOLATION_UPDATED,
                AuditActions.VIOLATION_APPROVED,
                AuditActions.VIOLATION_REJECTED,
                AuditActions.VIOLATION_APPEALED
            ],
            'sensor': [
                AuditActions.SENSOR_DATA_RECEIVED,
                AuditActions.SENSOR_CALIBRATED,
                AuditActions.SENSOR_STATUS_CHANGED
            ],
            'system': [
                AuditActions.SYSTEM_ERROR,
                AuditActions.SYSTEM_MAINTENANCE,
                AuditActions.BACKUP_CREATED
            ],
            'compliance': [
                AuditActions.COMPLIANCE_REPORT_GENERATED,
                AuditActions.COMPLIANCE_VIOLATION,
                AuditActions.COMPLIANCE_WARNING
            ]
        }
        
        return JsonResponse({'actions': actions})
        
    except Exception as e:
        return JsonResponse({'error': f'Failed to retrieve audit actions: {str(e)}'}, status=500)