"""AQI Breakpoint Configuration Views"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_aqi_breakpoints(request):
    """
    Get current AQI breakpoint configuration.
    Accessible by: super_admin, epa_authority
    """
    user = request.user
    if user.role not in ['super_admin', 'epa_authority']:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

    from .aqi_utils import get_breakpoints, seed_default_breakpoints

    # Ensure defaults exist
    seed_default_breakpoints()

    breakpoints = get_breakpoints()

    from .models import AQIBreakpointConfig
    config = AQIBreakpointConfig.objects(is_active=True).first()

    return Response({
        'status': 'success',
        'breakpoints': breakpoints,
        'total_categories': len(breakpoints),
        'updated_at': config.updated_at.isoformat() if config and config.updated_at else None,
        'is_default': config is None,
    })


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_aqi_breakpoints(request):
    """
    Update the AQI breakpoint configuration.
    Only super_admin and epa_authority can modify.
    """
    user = request.user
    if user.role not in ['super_admin', 'epa_authority']:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

    new_breakpoints = request.data.get('breakpoints')
    if not new_breakpoints or not isinstance(new_breakpoints, list):
        return Response({
            'status': 'error',
            'message': 'breakpoints must be a non-empty list'
        }, status=status.HTTP_400_BAD_REQUEST)

    if len(new_breakpoints) == 0:
        return Response({
            'status': 'error',
            'message': 'At least one breakpoint category is required'
        }, status=status.HTTP_400_BAD_REQUEST)

    # Validate each breakpoint entry
    required_fields = ['pm_low', 'pm_high', 'aqi_low', 'aqi_high', 'category_key']
    for i, bp in enumerate(new_breakpoints):
        for field in required_fields:
            if field not in bp:
                return Response({
                    'status': 'error',
                    'message': f'Breakpoint {i} missing required field: {field}'
                }, status=status.HTTP_400_BAD_REQUEST)

    from .models import AQIBreakpointConfig

    # Get or create config
    config = AQIBreakpointConfig.objects(is_active=True).first()
    if not config:
        config = AQIBreakpointConfig(id='default')

    # Update breakpoints
    config.breakpoints = new_breakpoints
    config.updated_by = str(user.id)
    config.save()

    return Response({
        'status': 'success',
        'message': f'AQI breakpoints updated with {len(new_breakpoints)} categories',
        'breakpoints': config.breakpoints,
        'updated_at': config.updated_at.isoformat(),
    })
