from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from datetime import datetime, timedelta
from django.shortcuts import get_object_or_404
from .models import ViolationTicket, AppealProcess, EnforcementAction
from .serializers import (
    ViolationTicketSerializer,
    AppealProcessSerializer,
    EnforcementActionSerializer,
    ViolationStatisticsSerializer,
    EnforcementSummarySerializer
)
from accounts.models import User
from facilities.models import IndustrialFacility
from accounts.authentication import CustomJWTAuthentication
from bson import ObjectId
import uuid
import csv
import io
from django.http import HttpResponse
from .fine_config import calculate_fine, update_base_penalty, get_all_penalties


def check_permission(user, required_roles):
    """Check if user has required role"""
    return user.role in required_roles


# ===========================
# VIOLATION TICKET VIEWS
# ===========================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_violation_ticket(request):
    """Create a new violation ticket with automatic fine calculation"""
    if not check_permission(request.user, ['super_admin', 'epa_authority', 'enforcement_officer']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    data = request.data.copy()
    
    # Auto-calculate fine if not provided
    if not data.get('penalty_amount'):
        violation_type = data.get('violation_type')
        severity_level = data.get('severity_level', 'minor')
        threshold_percentage = float(data.get('threshold_percentage', 0))
        
        if violation_type:
            # Use centralized fine calculation
            fine_calculation = calculate_fine(
                violation_type=violation_type,
                severity_level=severity_level,
                threshold_percentage=threshold_percentage
            )
            data['penalty_amount'] = fine_calculation['penalty_amount']
            data['base_penalty'] = fine_calculation['base_penalty']
            data['severity_multiplier'] = fine_calculation['severity_multiplier']
            data['duration_multiplier'] = fine_calculation['duration_multiplier']
    
    # Set default status and track creation
    data['status'] = 'open'
    data['created_by'] = str(request.user.id)
    
    # Repeat offense multiplier using centralized config
    facility_id = data.get('facility_id')
    if facility_id:
        prior_violations = ViolationTicket.objects.filter(
            facility_id=facility_id,
            status__in=['resolved', 'closed', 'appealed']
        ).count()
        from .fine_config import get_repeat_offense_multiplier
        data['repeat_offense_multiplier'] = get_repeat_offense_multiplier(prior_violations)
    
    serializer = ViolationTicketSerializer(data=data, context={'request': request})
    if serializer.is_valid():
        ticket = serializer.save()
        
        # Initialize status history
        ticket.status_history = [{
            'timestamp': datetime.utcnow().isoformat(),
            'status': 'open',
            'changed_by': str(request.user.id),
            'notes': 'Violation ticket created'
        }]
        ticket.save()
        
        # Send email notification to organization
        try:
            from .email_notifications import send_violation_notification
            if ticket.organization_id:
                send_violation_notification(ticket.organization_id, ticket)
        except Exception as email_err:
            logger.warning(f"Email notification failed: {email_err}")
        
        return Response(ViolationTicketSerializer(ticket).data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_violation_tickets(request):
    """Get violation tickets with filtering - EPA Authority sees ALL organizations"""
    user = request.user
    
    # Build filter based on user role
    if user.role in ['super_admin', 'epa_authority', 'enforcement_officer']:
        # Cross-organization access for EPA Authority and Super Admin
        tickets = ViolationTicket.objects.all()
    elif user.role in ['facility_owner', 'facility_manager']:
        # Get facilities in the user's organization
        facilities = IndustrialFacility.objects.filter(organization_id=user.organization_id)
        facility_ids = [f.id for f in facilities]
        tickets = ViolationTicket.objects.filter(facility_id__in=facility_ids)
    else:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    # Apply filters
    status_filter = request.query_params.get('status')
    if status_filter:
        tickets = tickets.filter(status=status_filter)
    
    violation_type = request.query_params.get('violation_type')
    if violation_type:
        tickets = tickets.filter(violation_type=violation_type)
    
    facility_id = request.query_params.get('facility_id')
    if facility_id:
        tickets = tickets.filter(facility_id=facility_id)
    
    organization_id = request.query_params.get('organization_id')
    if organization_id:
        tickets = tickets.filter(organization_id=organization_id)
    
    zone_id = request.query_params.get('zone_id')
    if zone_id:
        # Get facilities in this zone
        facilities = IndustrialFacility.objects.filter(zone_id=zone_id)
        facility_ids = [f.id for f in facilities]
        tickets = tickets.filter(facility_id__in=facility_ids)
    
    severity_level = request.query_params.get('severity_level')
    if severity_level:
        tickets = tickets.filter(severity_level=severity_level)
    
    # Date range filter
    start_date = request.query_params.get('start_date')
    end_date = request.query_params.get('end_date')
    if start_date and end_date:
        tickets = tickets.filter(issued_at__gte=datetime.fromisoformat(start_date),
                                   issued_at__lte=datetime.fromisoformat(end_date))
    
    # Sorting
    sort_by = request.query_params.get('sort_by', '-issued_at')
    if sort_by.startswith('-'):
        tickets = tickets.order_by(sort_by)
    else:
        tickets = tickets.order_by(sort_by)
    
    # Pagination
    page = int(request.query_params.get('page', 1))
    page_size = int(request.query_params.get('page_size', 20))
    start = (page - 1) * page_size
    end = start + page_size
    
    total_count = tickets.count()
    tickets = tickets[start:end]
    
    serializer = ViolationTicketSerializer(tickets, many=True)
    return Response({
        'results': serializer.data,
        'total': total_count,
        'page': page,
        'page_size': page_size
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_violation_ticket_detail(request, violation_id):
    """Get violation ticket details"""
    try:
        ticket = ViolationTicket.objects.get(id=violation_id)
    except:
        return Response({'error': 'Violation ticket not found'}, status=status.HTTP_404_NOT_FOUND)
    
    # Check permission
    user = request.user
    if user.role in ['super_admin', 'epa_authority', 'enforcement_officer']:
        pass  # Full access
    elif user.role in ['facility_owner', 'facility_manager']:
        # Check if user belongs to the same organization
        facilities = IndustrialFacility.objects.filter(organization_id=user.organization_id)
        facility_ids = [f.id for f in facilities]
        if ticket.facility_id not in facility_ids:
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    else:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    serializer = ViolationTicketSerializer(ticket)
    return Response(serializer.data)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_violation_ticket(request, violation_id):
    """Update violation ticket"""
    if not check_permission(request.user, ['super_admin', 'epa_authority', 'enforcement_officer']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    try:
        ticket = ViolationTicket.objects.get(id=violation_id)
    except:
        return Response({'error': 'Violation ticket not found'}, status=status.HTTP_404_NOT_FOUND)
    
    serializer = ViolationTicketSerializer(ticket, data=request.data, context={'request': request})
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_violation_ticket(request, violation_id):
    """Delete violation ticket"""
    if not check_permission(request.user, ['super_admin', 'epa_authority']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    try:
        ticket = ViolationTicket.objects.get(id=violation_id)
        ticket.delete()
        return Response({'message': 'Violation ticket deleted successfully'}, status=status.HTTP_200_OK)
    except:
        return Response({'error': 'Violation ticket not found'}, status=status.HTTP_404_NOT_FOUND)


# ===========================
# VIOLATION APPROVE / REJECT
# ===========================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def approve_violation(request, violation_id):
    """Approve a violation ticket and issue fine (EPA Authority / Super Admin)"""
    if not check_permission(request.user, ['super_admin', 'epa_authority']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    try:
        ticket = ViolationTicket.objects.get(id=violation_id)
    except:
        return Response({'error': 'Violation ticket not found'}, status=status.HTTP_404_NOT_FOUND)
    
    if ticket.status not in ['open', 'under_review']:
        return Response({'error': 'Cannot approve violation that is not open or under review'}, status=status.HTTP_400_BAD_REQUEST)
    
    notes = request.data.get('notes', '')
    old_status = ticket.status
    ticket.status = 'under_review'  # Keep as under_review until payment is made
    ticket.issued_at = ticket.issued_at or datetime.utcnow()  # Set issued date if not already set
    
    # Track status change in history
    if not hasattr(ticket, 'status_history') or ticket.status_history is None:
        ticket.status_history = []
    ticket.status_history.append({
        'timestamp': datetime.utcnow().isoformat(),
        'from_status': old_status,
        'to_status': 'under_review',
        'changed_by': str(request.user.id),
        'notes': notes or 'Violation approved and fine issued'
    })
    
    if notes:
        if 'resolution_notes' not in ticket.metadata:
            ticket.metadata['resolution_notes'] = []
        ticket.metadata['resolution_notes'].append({
            'timestamp': datetime.utcnow().isoformat(),
            'user_id': str(request.user.id),
            'notes': notes,
            'action': 'approved'
        })
    
    ticket.save()
    
    return Response({
        'message': 'Violation approved and fine issued successfully',
        'ticket': ViolationTicketSerializer(ticket).data
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reject_violation(request, violation_id):
    """Reject a violation ticket (EPA Authority / Super Admin)"""
    if not check_permission(request.user, ['super_admin', 'epa_authority']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    try:
        ticket = ViolationTicket.objects.get(id=violation_id)
    except:
        return Response({'error': 'Violation ticket not found'}, status=status.HTTP_404_NOT_FOUND)
    
    if ticket.status not in ['open', 'under_review']:
        return Response({'error': 'Cannot reject violation that is not open or under review'}, status=status.HTTP_400_BAD_REQUEST)
    
    reason = request.data.get('reason', '')
    old_status = ticket.status
    ticket.status = 'closed'
    ticket.resolved_by = str(request.user.id)
    ticket.resolved_at = datetime.utcnow()
    
    # Track status change in history
    if not hasattr(ticket, 'status_history') or ticket.status_history is None:
        ticket.status_history = []
    ticket.status_history.append({
        'timestamp': datetime.utcnow().isoformat(),
        'from_status': old_status,
        'to_status': 'closed',
        'changed_by': str(request.user.id),
        'notes': reason or 'Violation rejected'
    })
    
    if reason:
        if 'resolution_notes' not in ticket.metadata:
            ticket.metadata['resolution_notes'] = []
        ticket.metadata['resolution_notes'].append({
            'timestamp': datetime.utcnow().isoformat(),
            'user_id': str(request.user.id),
            'notes': reason,
            'action': 'rejected'
        })
    
    ticket.save()
    
    return Response({
        'message': 'Violation rejected successfully',
        'ticket': ViolationTicketSerializer(ticket).data
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_appeal_timeline(request, appeal_id):
    """Get appeal timeline showing all status changes and events"""
    try:
        appeal = AppealProcess.objects.get(id=appeal_id)
    except AppealProcess.DoesNotExist:
        return Response({'error': 'Appeal not found'}, status=status.HTTP_404_NOT_FOUND)
    
    # Check permission
    user = request.user
    if user.role not in ['super_admin', 'epa_authority', 'enforcement_officer']:
        # For facility owners/managers, check if they own the appeal
        if appeal.appellant_id != user.id:
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    # Build timeline from appeal's tracking fields
    timeline_events = []
    
    # 1. Appeal submission event
    if appeal.submitted_at:
        timeline_events.append({
            'event_type': 'appeal_submitted',
            'timestamp': appeal.submitted_at,
            'description': f'Appeal submitted by {appeal.appellant_name}',
            'performed_by': appeal.appellant_name,
            'status': 'submitted'
        })
    
    # 2. Reviewer assigned event
    if appeal.assigned_reviewer_id and appeal.review_start_date:
        timeline_events.append({
            'event_type': 'reviewer_assigned',
            'timestamp': appeal.review_start_date,
            'description': f'Review started - assigned to {appeal.assigned_reviewer_name or "reviewer"}',
            'performed_by': appeal.assigned_reviewer_name or 'System',
            'status': 'under_review'
        })
    
    # 3. Additional info requested event
    if appeal.status == 'additional_info_requested':
        # Find in communication log
        info_requests = [log for log in appeal.communication_log if log.get('type') == 'info_request']
        if info_requests:
            for req in info_requests:
                timeline_events.append({
                    'event_type': 'additional_info_requested',
                    'timestamp': req.get('timestamp', appeal.reviewed_at),
                    'description': f'Additional information requested: {req.get("details", "")}',
                    'performed_by': 'Reviewer',
                    'status': 'additional_info_requested'
                })
    
    # 4. Hearing scheduled event
    if appeal.hearing_date:
        timeline_events.append({
            'event_type': 'hearing_scheduled',
            'timestamp': appeal.hearing_date,
            'description': f'Hearing scheduled for {appeal.hearing_date.strftime("%Y-%m-%d %H:%M")}',
            'performed_by': appeal.assigned_reviewer_name or 'System',
            'status': 'hearing_scheduled'
        })
    
    # 5. Decision made event
    if appeal.decision_date and appeal.decision:
        decision_text = appeal.decision.replace('_', ' ').title()
        timeline_events.append({
            'event_type': 'decision_made',
            'timestamp': appeal.decision_date,
            'description': f'Decision: {decision_text}',
            'performed_by': appeal.assigned_reviewer_name or 'System',
            'status': 'decision_made'
        })
        
        if appeal.decision_reason:
            timeline_events.append({
                'event_type': 'decision_reason',
                'timestamp': appeal.decision_date,
                'description': appeal.decision_reason,
                'performed_by': appeal.assigned_reviewer_name or 'Reviewer',
                'status': 'decision_made'
            })
    
    # 6. Appeal closed event
    if appeal.closed_at:
        timeline_events.append({
            'event_type': 'appeal_closed',
            'timestamp': appeal.closed_at,
            'description': 'Appeal process closed',
            'performed_by': 'System',
            'status': 'closed'
        })
    
    # 7. Add communication log events
    for log in appeal.communication_log:
        log_type = log.get('type', 'communication')
        if log_type not in ['info_request', 'hearing_scheduled']:  # Already handled above
            timeline_events.append({
                'event_type': log_type,
                'timestamp': log.get('timestamp', appeal.updated_at if hasattr(appeal, 'updated_at') else appeal.submitted_at),
                'description': log.get('details', log.get('message', 'Communication logged')),
                'performed_by': log.get('from', 'System'),
                'status': appeal.status
            })
    
    # Sort by timestamp (normalize string timestamps to datetime)
    from django.utils.dateparse import parse_datetime
    for event in timeline_events:
        if isinstance(event['timestamp'], str):
            try:
                parsed = parse_datetime(event['timestamp'])
                if parsed:
                    event['timestamp'] = parsed
                else:
                    event['timestamp'] = datetime.utcnow()
            except Exception:
                event['timestamp'] = datetime.utcnow()
    timeline_events.sort(key=lambda x: x['timestamp'])
    
    return Response({
        'appeal_id': str(appeal.id),
        'appeal_number': appeal.appeal_number,
        'ticket_number': appeal.ticket_number,
        'current_status': appeal.status,
        'timeline': timeline_events,
        'summary': {
            'submitted_at': appeal.submitted_at,
            'reviewed_at': appeal.reviewed_at,
            'decided_at': appeal.decided_at,
            'closed_at': appeal.closed_at,
            'decision': appeal.decision,
            'processing_days': appeal.get_appeal_timeline().get('processing_days', 0)
        }
    })


def get_violation_timeline(request, violation_id):
    """Get violation status timeline/history"""
    try:
        ticket = ViolationTicket.objects.get(id=violation_id)
    except:
        return Response({'error': 'Violation ticket not found'}, status=status.HTTP_404_NOT_FOUND)
    
    # Check permission
    user = request.user
    if user.role in ['super_admin', 'epa_authority', 'enforcement_officer']:
        pass
    elif user.role in ['facility_owner', 'facility_manager']:
        facilities = IndustrialFacility.objects.filter(organization_id=user.organization_id)
        facility_ids = [f.id for f in facilities]
        if ticket.facility_id not in facility_ids:
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    else:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    # Get status history
    status_history = getattr(ticket, 'status_history', []) or []
    
    # Get related appeals
    appeals = AppealProcess.objects.filter(violation_ticket_id=ticket.id)
    appeal_data = AppealProcessSerializer(appeals, many=True).data
    
    # Get related enforcement actions
    actions = EnforcementAction.objects.filter(violation_ticket_id=ticket.id)
    action_data = EnforcementActionSerializer(actions, many=True).data
    
    return Response({
        'violation_id': str(ticket.id),
        'ticket_number': ticket.ticket_number,
        'current_status': ticket.status,
        'status_history': status_history,
        'appeals': appeal_data,
        'enforcement_actions': action_data,
        'resolution_notes': ticket.metadata.get('resolution_notes', []) if hasattr(ticket, 'metadata') else []
    })


# ===========================
# FINE CALCULATION
# ===========================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def calculate_fine_preview(request):
    """Preview fine calculation before creating violation (EPA Authority)"""
    if not check_permission(request.user, ['super_admin', 'epa_authority', 'enforcement_officer']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    violation_type = request.data.get('violation_type')
    severity_level = request.data.get('severity_level', 'minor')
    threshold_percentage = float(request.data.get('threshold_percentage', 0))
    prior_violations = int(request.data.get('prior_violations', 0))
    
    if not violation_type:
        return Response({'error': 'violation_type is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    # Use centralized fine calculation
    fine_calculation = calculate_fine(
        violation_type=violation_type,
        severity_level=severity_level,
        threshold_percentage=threshold_percentage,
        prior_violations=prior_violations
    )
    
    from .fine_config import PAYMENT_DUE_DAYS
    from datetime import timedelta
    
    return Response({
        **fine_calculation,
        'payment_due_date': (datetime.utcnow() + timedelta(days=PAYMENT_DUE_DAYS)).isoformat()
    })


# ===========================
# APPEAL VIEWS
# ===========================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_appeal(request):
    """Create a new appeal"""
    if not check_permission(request.user, ['facility_owner', 'facility_manager']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    violation_ticket_id = request.data.get('violation_ticket_id')
    if not violation_ticket_id:
        return Response({'error': 'violation_ticket_id is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        # MongoDB uses string IDs, not UUID objects
        violation = ViolationTicket.objects.get(id=violation_ticket_id)
    except ViolationTicket.DoesNotExist:
        return Response({'error': 'Violation ticket not found'}, status=status.HTTP_404_NOT_FOUND)
    
    # Check if user belongs to the facility's organization
    facilities = IndustrialFacility.objects.filter(organization_id=request.user.organization_id)
    facility_ids = [f.id for f in facilities]
    if violation.facility_id not in facility_ids:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    # Check if appeal already exists
    existing_appeal = AppealProcess.objects.filter(violation_ticket_id=violation.id, appellant_id=request.user.id).first()
    if existing_appeal:
        return Response({'error': 'Appeal already exists for this violation'}, status=status.HTTP_400_BAD_REQUEST)
    
    request.data['violation_ticket_id'] = violation.id
    request.data['appellant_id'] = request.user.id
    
    serializer = AppealProcessSerializer(data=request.data)
    if serializer.is_valid():
        appeal = serializer.save()
        
        # Update violation status to 'appealed' and track in history
        old_status = violation.status
        violation.status = 'appealed'
        
        # Track status change in violation history
        if not hasattr(violation, 'status_history') or violation.status_history is None:
            violation.status_history = []
        violation.status_history.append({
            'timestamp': datetime.utcnow().isoformat(),
            'from_status': old_status,
            'to_status': 'appealed',
            'changed_by': str(request.user.id),
            'notes': f'Appeal {appeal.appeal_number} submitted by facility owner'
        })
        violation.save()
        
        return Response(AppealProcessSerializer(appeal).data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_appeals(request):
    """Get appeals with filtering - EPA Authority sees ALL appeals"""
    user = request.user
    
    # Build filter based on user role
    if user.role in ['super_admin', 'epa_authority', 'enforcement_officer']:
        appeals = AppealProcess.objects.all()
    elif user.role in ['facility_owner', 'facility_manager']:
        appeals = AppealProcess.objects.filter(appellant_id=user.id)
    else:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    # Apply filters
    status_filter = request.query_params.get('status')
    if status_filter:
        appeals = appeals.filter(appeal_status=status_filter)
    
    violation_id = request.query_params.get('violation_id')
    if violation_id:
        appeals = appeals.filter(violation_ticket_id=violation_id)
    
    # Pagination
    page = int(request.query_params.get('page', 1))
    page_size = int(request.query_params.get('page_size', 20))
    start = (page - 1) * page_size
    end = start + page_size
    
    total_count = appeals.count()
    appeals = appeals[start:end]
    
    serializer = AppealProcessSerializer(appeals, many=True)
    return Response({
        'results': serializer.data,
        'total': total_count,
        'page': page,
        'page_size': page_size
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_appeal_detail(request, appeal_id):
    """Get appeal details"""
    try:
        appeal = AppealProcess.objects.get(id=appeal_id)
    except AppealProcess.DoesNotExist:
        return Response({'error': 'Appeal not found'}, status=status.HTTP_404_NOT_FOUND)
    
    # Check permission
    user = request.user
    if user.role in ['super_admin', 'epa_authority', 'enforcement_officer']:
        pass  # Full access
    elif user.role in ['facility_owner', 'facility_manager']:
        if appeal.appellant_id != user.id:
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    else:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    serializer = AppealProcessSerializer(appeal)
    return Response(serializer.data)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_appeal(request, appeal_id):
    """Update appeal (only appellant can update)"""
    try:
        appeal = AppealProcess.objects.get(id=appeal_id)
    except AppealProcess.DoesNotExist:
        return Response({'error': 'Appeal not found'}, status=status.HTTP_404_NOT_FOUND)
    
    if appeal.appellant_id != request.user.id:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    if appeal.appeal_status != 'pending':
        return Response({'error': 'Cannot update appeal that is not pending'}, status=status.HTTP_400_BAD_REQUEST)
    
    serializer = AppealProcessSerializer(appeal, data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def approve_appeal(request, appeal_id):
    """Approve appeal (only EPA authority or super admin)"""
    if not check_permission(request.user, ['super_admin', 'epa_authority']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    try:
        appeal = AppealProcess.objects.get(id=appeal_id)
    except AppealProcess.DoesNotExist:
        return Response({'error': 'Appeal not found'}, status=status.HTTP_404_NOT_FOUND)
    
    if appeal.status not in ['submitted', 'under_review', 'additional_info_requested', 'hearing_scheduled', 'in_deliberation']:
        return Response({'error': 'Cannot approve appeal that is not in reviewable status'}, status=status.HTTP_400_BAD_REQUEST)
    
    appeal.status = 'decision_made'
    appeal.decision = 'appeal_granted'
    appeal.reviewer_id = request.user.id
    appeal.reviewed_at = datetime.utcnow()
    appeal.decision_reason = request.data.get('decision_reason', '')
    appeal.review_notes = request.data.get('review_notes', '')
    
    # Add to communication log
    appeal.communication_log.append({
        'type': 'appeal_approved',
        'timestamp': datetime.utcnow().isoformat(),
        'details': request.data.get('decision_reason', ''),
        'review_notes': request.data.get('review_notes', ''),
        'from': str(request.user.id),
        'to': str(appeal.appellant_id)
    })
    
    appeal.save()
    
    # Update violation ticket status and track in history
    try:
        violation = ViolationTicket.objects.get(id=appeal.violation_ticket_id)
        old_status = violation.status
        violation.status = 'resolved'
        
        # Track status change in violation history
        if not hasattr(violation, 'status_history') or violation.status_history is None:
            violation.status_history = []
        violation.status_history.append({
            'timestamp': datetime.utcnow().isoformat(),
            'from_status': old_status,
            'to_status': 'resolved',
            'changed_by': str(request.user.id),
            'notes': f'Appeal {appeal.appeal_number} approved: {request.data.get("decision_reason", "")}'
        })
        violation.save()
    except Exception as e:
        print(f"Error updating violation after appeal approval: {str(e)}")
    
    # Send email notification to organization
    try:
        from .email_notifications import send_appeal_notification
        if hasattr(violation, 'organization_id') and violation.organization_id:
            send_appeal_notification(violation.organization_id, appeal, violation, 'approved')
    except Exception as email_err:
        logger.warning(f"Appeal email notification failed: {email_err}")
    
    return Response(AppealProcessSerializer(appeal).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reject_appeal(request, appeal_id):
    """Reject appeal (only EPA authority or super admin)"""
    if not check_permission(request.user, ['super_admin', 'epa_authority']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    try:
        appeal = AppealProcess.objects.get(id=appeal_id)
    except AppealProcess.DoesNotExist:
        return Response({'error': 'Appeal not found'}, status=status.HTTP_404_NOT_FOUND)
    
    if appeal.status not in ['submitted', 'under_review', 'additional_info_requested', 'hearing_scheduled', 'in_deliberation']:
        return Response({'error': 'Cannot reject appeal that is not in reviewable status'}, status=status.HTTP_400_BAD_REQUEST)
    
    appeal.status = 'decision_made'
    appeal.decision = 'appeal_denied'
    appeal.reviewer_id = request.user.id
    appeal.reviewed_at = datetime.utcnow()
    appeal.decision_reason = request.data.get('decision_reason', '')
    appeal.review_notes = request.data.get('review_notes', '')
    
    # Add to communication log
    appeal.communication_log.append({
        'type': 'appeal_rejected',
        'timestamp': datetime.utcnow().isoformat(),
        'details': request.data.get('decision_reason', ''),
        'review_notes': request.data.get('review_notes', ''),
        'from': str(request.user.id),
        'to': str(appeal.appellant_id)
    })
    
    appeal.save()
    
    # Update violation ticket status and track in history
    try:
        violation = ViolationTicket.objects.get(id=appeal.violation_ticket_id)
        old_status = violation.status
        violation.status = 'open'
        
        # Track status change in violation history
        if not hasattr(violation, 'status_history') or violation.status_history is None:
            violation.status_history = []
        violation.status_history.append({
            'timestamp': datetime.utcnow().isoformat(),
            'from_status': old_status,
            'to_status': 'open',
            'changed_by': str(request.user.id),
            'notes': f'Appeal {appeal.appeal_number} rejected: {request.data.get("decision_reason", "")}'
        })
        violation.save()
    except Exception as e:
        print(f"Error updating violation after appeal rejection: {str(e)}")
    
    # Send email notification to organization
    try:
        from .email_notifications import send_appeal_notification
        if hasattr(violation, 'organization_id') and violation.organization_id:
            send_appeal_notification(violation.organization_id, appeal, violation, 'denied')
    except Exception as email_err:
        logger.warning(f"Appeal email notification failed: {email_err}")
    
    return Response(AppealProcessSerializer(appeal).data)


# ===========================
# ENFORCEMENT ACTION VIEWS
# ===========================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_enforcement_action(request):
    """Create a new enforcement action"""
    if not check_permission(request.user, ['super_admin', 'epa_authority', 'enforcement_officer']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    violation_ticket_id = request.data.get('violation_ticket_id')
    if not violation_ticket_id:
        return Response({'error': 'violation_ticket_id is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        violation = ViolationTicket.objects.get(id=violation_ticket_id)
    except:
        return Response({'error': 'Violation ticket not found'}, status=status.HTTP_404_NOT_FOUND)
    
    request.data['violation_ticket_id'] = violation.id
    
    serializer = EnforcementActionSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        action = serializer.save()
        return Response(EnforcementActionSerializer(action).data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_enforcement_actions(request):
    """Get enforcement actions with filtering - EPA Authority sees ALL"""
    user = request.user
    
    # Build filter based on user role
    if user.role in ['super_admin', 'epa_authority', 'enforcement_officer']:
        actions = EnforcementAction.objects.all()
    elif user.role in ['facility_owner', 'facility_manager']:
        # Get facilities in user's organization
        facilities = IndustrialFacility.objects.filter(organization_id=user.organization_id)
        facility_ids = [f.id for f in facilities]
        
        # Get violations for these facilities
        violations = ViolationTicket.objects.filter(facility_id__in=facility_ids)
        violation_ids = [v.id for v in violations]
        
        actions = EnforcementAction.objects.filter(violation_ticket_id__in=violation_ids)
    else:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    # Apply filters
    status_filter = request.query_params.get('status')
    if status_filter:
        actions = actions.filter(status=status_filter)
    
    action_type = request.query_params.get('action_type')
    if action_type:
        actions = actions.filter(action_type=action_type)
    
    violation_id = request.query_params.get('violation_id')
    if violation_id:
        actions = actions.filter(violation_ticket_id=violation_id)
    
    # Pagination
    page = int(request.query_params.get('page', 1))
    page_size = int(request.query_params.get('page_size', 20))
    start = (page - 1) * page_size
    end = start + page_size
    
    total_count = actions.count()
    actions = actions[start:end]
    
    serializer = EnforcementActionSerializer(actions, many=True)
    return Response({
        'results': serializer.data,
        'total': total_count,
        'page': page,
        'page_size': page_size
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_enforcement_action_detail(request, action_id):
    """Get enforcement action details"""
    try:
        action = EnforcementAction.objects.get(id=action_id)
    except:
        return Response({'error': 'Enforcement action not found'}, status=status.HTTP_404_NOT_FOUND)
    
    # Check permission
    user = request.user
    if user.role in ['super_admin', 'epa_authority', 'enforcement_officer']:
        pass  # Full access
    elif user.role in ['facility_owner', 'facility_manager']:
        # Check if user belongs to the facility's organization
        facilities = IndustrialFacility.objects.filter(organization_id=user.organization_id)
        facility_ids = [f.id for f in facilities]
        
        try:
            violation = ViolationTicket.objects.get(id=action.violation_ticket_id)
            if violation.facility_id not in facility_ids:
                return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
        except:
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    else:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    serializer = EnforcementActionSerializer(action)
    return Response(serializer.data)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_enforcement_action(request, action_id):
    """Update enforcement action"""
    if not check_permission(request.user, ['super_admin', 'epa_authority', 'enforcement_officer']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    try:
        action = EnforcementAction.objects.get(id=action_id)
    except:
        return Response({'error': 'Enforcement action not found'}, status=status.HTTP_404_NOT_FOUND)
    
    serializer = EnforcementActionSerializer(action, data=request.data, context={'request': request})
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def verify_compliance(request, action_id):
    """Verify compliance for enforcement action"""
    if not check_permission(request.user, ['super_admin', 'epa_authority', 'enforcement_officer']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    try:
        action = EnforcementAction.objects.get(id=action_id)
    except:
        return Response({'error': 'Enforcement action not found'}, status=status.HTTP_404_NOT_FOUND)
    
    action.compliance_verified = True
    action.compliance_verified_by_id = request.user.id
    action.compliance_verified_at = datetime.utcnow()
    action.compliance_notes = request.data.get('compliance_notes', '')
    action.status = 'compliance_verified'
    action.save()
    
    return Response(EnforcementActionSerializer(action).data)


# ===========================
# STATISTICS & REPORTING VIEWS
# ===========================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_violation_statistics(request):
    """Get violation statistics (EPA Authority and Super Admin only)"""
    if not check_permission(request.user, ['super_admin', 'epa_authority']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    # Get date range
    start_date = request.query_params.get('start_date')
    end_date = request.query_params.get('end_date')
    
    violations = ViolationTicket.objects.all()
    if start_date and end_date:
        violations = violations.filter(issued_at__gte=datetime.fromisoformat(start_date),
                                       issued_at__lte=datetime.fromisoformat(end_date))
    
    # Calculate statistics
    total_violations = violations.count()
    open_violations = violations.filter(status='open').count()
    resolved_violations = violations.filter(status='resolved').count()
    appealed_violations = violations.filter(status='appealed').count()
    
    # Violations by type
    violations_by_type = {}
    for v in violations:
        violations_by_type[v.violation_type] = violations_by_type.get(v.violation_type, 0) + 1
    
    # Violations by severity
    violations_by_severity = {}
    for v in violations:
        violations_by_severity[v.severity_level] = violations_by_severity.get(v.severity_level, 0) + 1
    
    # Penalty statistics
    total_penalties = sum(v.penalty_amount for v in violations if v.penalty_amount)
    paid_penalties = sum(v.penalty_amount for v in violations if v.penalty_amount and v.status == 'resolved')
    pending_penalties = total_penalties - paid_penalties
    
    # Top violating facilities
    facility_violations = {}
    for v in violations:
        facility_violations[v.facility_id] = facility_violations.get(v.facility_id, 0) + 1
    
    top_violating_facilities = sorted(facility_violations.items(), key=lambda x: x[1], reverse=True)[:10]
    
    # Monthly trends
    monthly_trends = []
    for month in range(12):
        month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0) - timedelta(days=month*30)
        month_end = month_start + timedelta(days=30)
        month_violations = violations.filter(issued_at__gte=month_start, issued_at__lt=month_end).count()
        monthly_trends.append({
            'month': month_start.strftime('%Y-%m'),
            'violations': month_violations
        })
    
    statistics = {
        'total_violations': total_violations,
        'open_violations': open_violations,
        'resolved_violations': resolved_violations,
        'appealed_violations': appealed_violations,
        'violations_by_type': violations_by_type,
        'violations_by_severity': violations_by_severity,
        'total_penalties': total_penalties,
        'paid_penalties': paid_penalties,
        'pending_penalties': pending_penalties,
        'top_violating_facilities': [{'facility_id': str(f[0]), 'violations': f[1]} for f in top_violating_facilities],
        'monthly_trends': monthly_trends
    }
    
    serializer = ViolationStatisticsSerializer(statistics)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_enforcement_summary(request):
    """Get enforcement summary (EPA Authority and Super Admin only)"""
    if not check_permission(request.user, ['super_admin', 'epa_authority']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    # Get date range
    start_date = request.query_params.get('start_date')
    end_date = request.query_params.get('end_date')
    
    actions = EnforcementAction.objects.all()
    if start_date and end_date:
        actions = actions.filter(action_date__gte=datetime.fromisoformat(start_date),
                                action_date__lte=datetime.fromisoformat(end_date))
    
    # Calculate statistics
    total_actions = actions.count()
    
    # Actions by type
    actions_by_type = {}
    for action in actions:
        actions_by_type[action.action_type] = actions_by_type.get(action.action_type, 0) + 1
    
    # Financial statistics
    total_fines = sum(action.fine_amount for action in actions if action.fine_amount)
    
    # Count specific action types
    total_suspensions = actions.filter(action_type='suspension').count()
    total_shutdowns = actions.filter(action_type='shutdown').count()
    
    # Compliance rate
    compliance_verified = actions.filter(compliance_verified=True).count()
    compliance_rate = (compliance_verified / total_actions * 100) if total_actions > 0 else 0
    
    # Average resolution time
    resolution_times = []
    for action in actions:
        try:
            violation = ViolationTicket.objects.get(id=action.violation_ticket_id)
            if violation.issued_at and action.action_date:
                resolution_time = (action.action_date - violation.issued_at).days
                resolution_times.append(resolution_time)
        except:
            continue
    
    average_resolution_time = sum(resolution_times) / len(resolution_times) if resolution_times else 0
    
    # Monthly trends
    monthly_enforcement_trends = []
    for month in range(12):
        month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0) - timedelta(days=month*30)
        month_end = month_start + timedelta(days=30)
        month_actions = actions.filter(action_date__gte=month_start, action_date__lt=month_end).count()
        monthly_enforcement_trends.append({
            'month': month_start.strftime('%Y-%m'),
            'actions': month_actions
        })
    
    summary = {
        'total_actions': total_actions,
        'actions_by_type': actions_by_type,
        'total_fines': total_fines,
        'total_suspensions': total_suspensions,
        'total_shutdowns': total_shutdowns,
        'compliance_rate': compliance_rate,
        'average_resolution_time': average_resolution_time,
        'monthly_enforcement_trends': monthly_enforcement_trends
    }
    
    serializer = EnforcementSummarySerializer(summary)
    return Response(serializer.data)


# ===========================
# REGULATORY REPORTING VIEWS
# ===========================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_regulatory_report(request):
    """Generate regulatory compliance report (EPA Authority and Super Admin only)"""
    if not check_permission(request.user, ['super_admin', 'epa_authority']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    report_type = request.query_params.get('report_type', 'summary')
    start_date = request.query_params.get('start_date')
    end_date = request.query_params.get('end_date')
    zone_id = request.query_params.get('zone_id')
    organization_id = request.query_params.get('organization_id')
    
    # Base query
    violations = ViolationTicket.objects.all()
    if start_date and end_date:
        violations = violations.filter(issued_at__gte=datetime.fromisoformat(start_date),
                                       issued_at__lte=datetime.fromisoformat(end_date))
    
    if organization_id:
        violations = violations.filter(organization_id=organization_id)
    
    if zone_id:
        facilities = IndustrialFacility.objects.filter(zone_id=zone_id)
        facility_ids = [f.id for f in facilities]
        violations = violations.filter(facility_id__in=facility_ids)
    
    # Generate report based on type
    if report_type == 'summary':
        report = _generate_summary_report(violations)
    elif report_type == 'zone_breakdown':
        report = _generate_zone_breakdown_report(violations)
    elif report_type == 'organization_breakdown':
        report = _generate_organization_breakdown_report(violations)
    elif report_type == 'compliance_trends':
        report = _generate_compliance_trends_report(violations)
    else:
        return Response({'error': 'Invalid report type'}, status=status.HTTP_400_BAD_REQUEST)
    
    report['generated_at'] = datetime.utcnow().isoformat()
    report['report_period'] = {
        'start_date': start_date,
        'end_date': end_date
    }
    
    return Response(report)


def _generate_summary_report(violations):
    """Generate summary report"""
    total = violations.count()
    by_status = {}
    by_severity = {}
    by_type = {}
    total_fines = 0
    
    for v in violations:
        by_status[v.status] = by_status.get(v.status, 0) + 1
        by_severity[v.severity_level] = by_severity.get(v.severity_level, 0) + 1
        by_type[v.violation_type] = by_type.get(v.violation_type, 0) + 1
        total_fines += v.penalty_amount or 0
    
    return {
        'report_type': 'summary',
        'total_violations': total,
        'by_status': by_status,
        'by_severity': by_severity,
        'by_type': by_type,
        'total_fines': total_fines,
        'average_fine': total_fines / total if total > 0 else 0
    }


def _generate_zone_breakdown_report(violations):
    """Generate zone breakdown report"""
    zone_data = {}
    
    for v in violations:
        try:
            facility = IndustrialFacility.objects.get(id=v.facility_id)
            zone_name = facility.zone_name or 'Unknown Zone'
            zone_id = facility.zone_id or 'unknown'
        except:
            zone_name = 'Unknown Zone'
            zone_id = 'unknown'
        
        if zone_id not in zone_data:
            zone_data[zone_id] = {
                'zone_name': zone_name,
                'violations': 0,
                'total_fines': 0,
                'facilities': set()
            }
        
        zone_data[zone_id]['violations'] += 1
        zone_data[zone_id]['total_fines'] += v.penalty_amount or 0
        zone_data[zone_id]['facilities'].add(str(v.facility_id))
    
    # Convert sets to counts
    for zone_id in zone_data:
        zone_data[zone_id]['facility_count'] = len(zone_data[zone_id]['facilities'])
        del zone_data[zone_id]['facilities']
    
    return {
        'report_type': 'zone_breakdown',
        'zones': zone_data
    }


def _generate_organization_breakdown_report(violations):
    """Generate organization breakdown report"""
    org_data = {}
    
    for v in violations:
        org_id = v.organization_id or 'unknown'
        
        if org_id not in org_data:
            org_data[org_id] = {
                'organization_id': org_id,
                'violations': 0,
                'total_fines': 0,
                'by_type': {}
            }
        
        org_data[org_id]['violations'] += 1
        org_data[org_id]['total_fines'] += v.penalty_amount or 0
        org_data[org_id]['by_type'][v.violation_type] = org_data[org_id]['by_type'].get(v.violation_type, 0) + 1
    
    return {
        'report_type': 'organization_breakdown',
        'organizations': list(org_data.values())
    }


def _generate_compliance_trends_report(violations):
    """Generate compliance trends report"""
    # Group by month
    monthly_data = {}
    
    for v in violations:
        if v.issued_at:
            month_key = v.issued_at.strftime('%Y-%m')
        else:
            month_key = v.detected_at.strftime('%Y-%m') if v.detected_at else 'unknown'
        
        if month_key not in monthly_data:
            monthly_data[month_key] = {
                'month': month_key,
                'violations': 0,
                'resolved': 0,
                'appealed': 0,
                'open': 0,
                'total_fines': 0
            }
        
        monthly_data[month_key]['violations'] += 1
        monthly_data[month_key]['total_fines'] += v.penalty_amount or 0
        
        if v.status == 'resolved':
            monthly_data[month_key]['resolved'] += 1
        elif v.status == 'appealed':
            monthly_data[month_key]['appealed'] += 1
        elif v.status == 'open':
            monthly_data[month_key]['open'] += 1
    
    return {
        'report_type': 'compliance_trends',
        'monthly_trends': list(monthly_data.values())
    }


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_violations_csv(request):
    """Export violations to CSV (EPA Authority and Super Admin only)"""
    if not check_permission(request.user, ['super_admin', 'epa_authority']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    # Get filters
    start_date = request.query_params.get('start_date')
    end_date = request.query_params.get('end_date')
    status_filter = request.query_params.get('status')
    
    violations = ViolationTicket.objects.all()
    if start_date and end_date:
        violations = violations.filter(issued_at__gte=datetime.fromisoformat(start_date),
                                       issued_at__lte=datetime.fromisoformat(end_date))
    if status_filter:
        violations = violations.filter(status=status_filter)
    
    # Create CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'Ticket Number', 'Violation Type', 'Facility ID', 'Facility Name', 'Organization ID',
        'Severity Level', 'Status', 'Penalty Amount (PKR)', 'Payment Status',
        'Detected At', 'Issued At', 'Resolved At', 'Issued By'
    ])
    
    # Write data
    for v in violations:
        writer.writerow([
            v.ticket_number,
            v.violation_type,
            v.facility_id,
            v.facility_name,
            v.organization_id,
            v.severity_level,
            v.status,
            v.penalty_amount,
            v.payment_status,
            v.detected_at.isoformat() if v.detected_at else '',
            v.issued_at.isoformat() if v.issued_at else '',
            v.resolved_at.isoformat() if v.resolved_at else '',
            v.issued_by
        ])
    
    # Create response
    response = HttpResponse(output.getvalue(), content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="violations_export.csv"'
    return response


# ===========================
# ALERTS VIEWS
# ===========================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_alerts(request):
    """Get real-time alerts for critical/warning readings
    - EPA Authority/Enforcement: All zones/facilities
    - Facility Owner/Manager: Only their own organization's facilities
    """
    user = request.user
    
    # Get time window (default last 60 minutes)
    minutes = int(request.query_params.get('minutes', 60))
    cutoff_time = datetime.utcnow() - timedelta(minutes=minutes)
    
    # Build query based on user role
    if user.role in ['super_admin', 'epa_authority', 'enforcement_officer']:
        # EPA roles: see all alerts
        alerts = ViolationTicket.objects.filter(
            detected_at__gte=cutoff_time,
            severity_level__in=['major', 'critical']
        ).order_by('-detected_at')
    elif user.role in ['facility_owner', 'facility_manager']:
        # Facility roles: see only their organization's alerts
        facilities = IndustrialFacility.objects.filter(organization_id=user.organization_id)
        facility_ids = [str(f.id) for f in facilities]
        
        alerts = ViolationTicket.objects.filter(
            detected_at__gte=cutoff_time,
            severity_level__in=['major', 'critical'],
            facility_id__in=facility_ids
        ).order_by('-detected_at')
    else:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    # Format alerts
    alert_data = []
    for violation in alerts[:50]:  # Limit to 50 most recent
        try:
            facility = IndustrialFacility.objects.get(id=violation.facility_id)
            zone_name = facility.zone_name or 'Unknown Zone'
        except:
            zone_name = 'Unknown Zone'
        
        alert_data.append({
            'id': str(violation.id),
            'ticket_number': violation.ticket_number,
            'type': 'critical_violation' if violation.severity_level == 'critical' else 'warning_violation',
            'zone': zone_name,
            'facility': violation.facility_name,
            'facility_id': str(violation.facility_id),
            'pollutant': violation.violation_type,
            'severity': violation.severity_level,
            'message': f"{violation.violation_type.replace('_', ' ').title()} exceeded at {violation.facility_name}",
            'timestamp': violation.detected_at.isoformat() if violation.detected_at else None,
            'status': violation.status,
            'penalty_amount': violation.penalty_amount
        })
    
    return Response({
        'alerts': alert_data,
        'count': len(alert_data),
        'time_window_minutes': minutes,
        'generated_at': datetime.utcnow().isoformat()
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_zone_compliance_summary(request):
    """Get compliance summary by zone (EPA Authority cross-org view)"""
    if not check_permission(request.user, ['super_admin', 'epa_authority']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    # Get all zones
    zones = IndustrialFacility.objects.distinct('zone_id')
    
    zone_summaries = []
    for zone_id in zones:
        if not zone_id:
            continue
        
        # Get facilities in zone
        facilities = IndustrialFacility.objects.filter(zone_id=zone_id)
        facility_ids = [f.id for f in facilities]
        
        # Get violations for facilities in this zone
        zone_violations = ViolationTicket.objects.filter(facility_id__in=facility_ids)
        
        total_violations = zone_violations.count()
        open_violations = zone_violations.filter(status='open').count()
        critical_violations = zone_violations.filter(severity_level='critical').count()
        total_fines = sum(v.penalty_amount for v in zone_violations if v.penalty_amount)
        
        zone_summaries.append({
            'zone_id': str(zone_id),
            'zone_name': facilities.first().zone_name if facilities.first() else 'Unknown',
            'facility_count': len(facility_ids),
            'total_violations': total_violations,
            'open_violations': open_violations,
            'critical_violations': critical_violations,
            'total_fines': total_fines,
            'compliance_rate': ((total_violations - open_violations) / total_violations * 100) if total_violations > 0 else 100
        })
    
    return Response({
        'zones': zone_summaries,
        'total_zones': len(zone_summaries)
    })


# ===========================
# FINE CONFIGURATION MANAGEMENT
# ===========================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_fine_configuration(request):
    """Get current fine configuration (Super Admin & EPA Authority only)"""
    if not check_permission(request.user, ['super_admin', 'epa_authority']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    config = get_all_penalties()
    return Response(config)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_fine_configuration(request):
    """Update fine configuration - base penalties (Super Admin only)"""
    if not check_permission(request.user, ['super_admin']):
        return Response({'error': 'Permission denied. Super Admin access required.'}, status=status.HTTP_403_FORBIDDEN)
    
    violation_type = request.data.get('violation_type')
    new_amount = request.data.get('penalty_amount')
    
    if not violation_type or new_amount is None:
        return Response({
            'error': 'violation_type and penalty_amount are required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # Validate amount
    try:
        new_amount = float(new_amount)
        if new_amount < 0:
            return Response({'error': 'Penalty amount cannot be negative'}, status=status.HTTP_400_BAD_REQUEST)
    except ValueError:
        return Response({'error': 'Invalid penalty amount'}, status=status.HTTP_400_BAD_REQUEST)
    
    # Update the penalty
    success = update_base_penalty(violation_type, new_amount, user_id=str(request.user.id))
    
    if success:
        return Response({
            'message': f'Penalty for {violation_type} updated successfully',
            'violation_type': violation_type,
            'new_penalty_amount': new_amount,
            'currency': 'PKR',
            'updated_at': datetime.utcnow().isoformat()
        })
    else:
        return Response({
            'error': f'Invalid violation type: {violation_type}'
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def bulk_update_fines(request):
    """Bulk update multiple fine amounts (Super Admin only)"""
    if not check_permission(request.user, ['super_admin']):
        return Response({'error': 'Permission denied. Super Admin access required.'}, status=status.HTTP_403_FORBIDDEN)
    
    updates = request.data.get('updates', [])
    
    if not updates:
        return Response({'error': 'No updates provided'}, status=status.HTTP_400_BAD_REQUEST)
    
    results = []
    errors = []
    
    for update in updates:
        violation_type = update.get('violation_type')
        new_amount = update.get('penalty_amount')
        
        if violation_type and new_amount is not None:
            try:
                new_amount = float(new_amount)
                success = update_base_penalty(violation_type, new_amount, user_id=str(request.user.id))
                if success:
                    results.append({
                        'violation_type': violation_type,
                        'new_amount': new_amount,
                        'status': 'updated'
                    })
                else:
                    errors.append({
                        'violation_type': violation_type,
                        'error': 'Invalid violation type'
                    })
            except ValueError:
                errors.append({
                    'violation_type': violation_type,
                    'error': 'Invalid amount'
                })
    
    return Response({
        'message': f'Updated {len(results)} penalties',
        'successful_updates': results,
        'errors': errors,
        'total_processed': len(updates)
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_email_config(request):
    """Get email notification configuration (Super Admin & EPA Authority)"""
    if not check_permission(request.user, ['super_admin', 'epa_authority']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    from .models import EmailConfiguration
    config = EmailConfiguration.objects.filter(id='default').first()
    if not config:
        return Response({
            'email_enabled': False,
            'smtp_host': '',
            'smtp_port': 587,
            'smtp_username': '',
            'smtp_password': '',
            'from_email': '',
            'from_name': '',
            'is_active': False,
            'readings_page_size': 20,
            'iqair_api_key': ''
        })
    return Response(config.to_dict())


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_email_config(request):
    """Update email notification configuration (Super Admin & EPA Authority)"""
    if not check_permission(request.user, ['super_admin', 'epa_authority']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    from .models import EmailConfiguration
    config = EmailConfiguration.objects.filter(id='default').first()
    if not config:
        config = EmailConfiguration(id='default')
    
    # Only update fields that were sent
    if 'email_enabled' in request.data:
        config.email_enabled = bool(request.data['email_enabled'])
    if 'smtp_host' in request.data:
        config.smtp_host = request.data['smtp_host']
    if 'smtp_port' in request.data:
        config.smtp_port = int(request.data['smtp_port'])
    if 'smtp_username' in request.data and request.data['smtp_username']:
        config.smtp_username = request.data['smtp_username']
    if 'smtp_password' in request.data and request.data['smtp_password'] and request.data['smtp_password'] != '********':
        config.smtp_password = request.data['smtp_password']
    if 'from_email' in request.data and request.data['from_email']:
        config.from_email = request.data['from_email']
    if 'from_name' in request.data:
        config.from_name = request.data['from_name']
    if 'iqair_api_key' in request.data:
        config.iqair_api_key = request.data['iqair_api_key']
    
    config.updated_by = str(request.user.id)
    config.save()
    
    return Response({
        'message': 'Email configuration updated successfully',
        'config': config.to_dict()
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def test_email_config(request):
    """Send a test email to verify SMTP configuration (Super Admin & EPA Authority)"""
    if not check_permission(request.user, ['super_admin', 'epa_authority']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    from .email_notifications import send_email
    
    test_html = """
    <html>
    <body style="font-family: Arial, sans-serif; padding: 20px;">
        <div style="max-width: 500px; margin: auto; background: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 12px rgba(0,0,0,0.08);">
            <div style="background: #059669; padding: 24px; text-align: center;">
                <h1 style="color: #ffffff; margin: 0; font-size: 20px;">✅ Test Email</h1>
            </div>
            <div style="padding: 24px;">
                <p style="color: #374151; font-size: 15px; line-height: 1.6;">
                    This is a test email from <strong>AirToxX</strong>. Your SMTP configuration is working correctly.
                </p>
                <p style="color: #374151; font-size: 15px; line-height: 1.6;">
                    You can now enable email notifications in Settings to send violation and appeal alerts.
                </p>
                <p style="color: #9ca3af; font-size: 12px; text-align: center; margin-top: 32px;">
                    AirToxX — Environmental Monitoring & Compliance System
                </p>
            </div>
        </div>
    </body>
    </html>
    """
    
    success, err_msg = send_email(request.user.email, '🧪 AirToxX SMTP Test Email', test_html)
    
    if success:
        return Response({'message': 'Test email sent successfully'})
    else:
        return Response({'error': f'Failed to send test email — {err_msg or "check SMTP configuration"}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)