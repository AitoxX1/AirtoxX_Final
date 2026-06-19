from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from datetime import datetime, timedelta
from .models import ViolationTicket, AppealProcess, EnforcementAction
from .serializers import ViolationTicketSerializer, AppealProcessSerializer, EnforcementActionSerializer
from accounts.authentication import CustomJWTAuthentication
import uuid
import logging

logger = logging.getLogger(__name__)


def check_permission(user, required_roles):
    """Check if user has required role"""
    return user.role in required_roles


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_violation_paid(request, violation_id):
    """Mark a violation as paid (EPA Authority / Super Admin)"""
    if not check_permission(request.user, ['super_admin', 'epa_authority']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

    try:
        ticket = ViolationTicket.objects.get(id=violation_id)
    except:
        return Response({'error': 'Violation ticket not found'}, status=status.HTTP_404_NOT_FOUND)

    if ticket.payment_status == 'paid':
        return Response({'error': 'Violation is already marked as paid'}, status=status.HTTP_400_BAD_REQUEST)

    ticket.payment_status = 'paid'
    ticket.payment_date = datetime.utcnow()
    ticket.payment_amount = request.data.get('payment_amount', ticket.penalty_amount)
    ticket.payment_reference = request.data.get('payment_reference', '')

    old_status = ticket.status
    ticket.status = 'resolved'
    ticket.resolved_by = str(request.user.id)
    ticket.resolved_at = datetime.utcnow()

    if not hasattr(ticket, 'status_history') or ticket.status_history is None:
        ticket.status_history = []
    ticket.status_history.append({
        'timestamp': datetime.utcnow().isoformat(),
        'from_status': old_status,
        'to_status': 'resolved',
        'changed_by': str(request.user.id),
        'notes': f'Payment received. Reference: {ticket.payment_reference}'
    })

    ticket.save()

    return Response({
        'message': 'Violation marked as paid successfully',
        'ticket': ViolationTicketSerializer(ticket).data
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_overdue_violations(request):
    """Get all overdue violations (EPA Authority / Super Admin)"""
    if not check_permission(request.user, ['super_admin', 'epa_authority']):
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

    now = datetime.utcnow()
    overdue = ViolationTicket.objects.filter(
        payment_status__in=['pending', 'partially_paid', 'disputed'],
        payment_due_date__lt=now
    ).order_by('-payment_due_date')

    page = int(request.query_params.get('page', 1))
    page_size = int(request.query_params.get('page_size', 20))
    start = (page - 1) * page_size
    end = start + page_size

    total_count = overdue.count()
    overdue_paginated = overdue[start:end]

    serializer = ViolationTicketSerializer(overdue_paginated, many=True)

    total_overdue_amount = sum(v.penalty_amount or 0 for v in overdue)

    return Response({
        'results': serializer.data,
        'total': total_count,
        'total_overdue_amount': total_overdue_amount,
        'page': page,
        'page_size': page_size
    })
