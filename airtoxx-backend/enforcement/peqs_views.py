"""PEQS Threshold Configuration Views"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_peqs_thresholds(request):
    """
    Get current PEQS compliance threshold configuration.
    Accessible by: super_admin, epa_authority
    """
    user = request.user
    if user.role not in ['super_admin', 'epa_authority']:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

    from .peqs_utils import get_thresholds, seed_default_peqs_thresholds

    # Ensure defaults exist
    seed_default_peqs_thresholds()

    thresholds = get_thresholds()

    from .models import PEQSThresholdConfig
    config = PEQSThresholdConfig.objects(is_active=True).first()

    return Response({
        'status': 'success',
        'thresholds': thresholds,
        'total_pollutants': len(thresholds),
        'updated_at': config.updated_at.isoformat() if config and config.updated_at else None,
        'is_default': config is None,
    })


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_peqs_thresholds(request):
    """
    Update the PEQS compliance threshold configuration.
    Only super_admin and epa_authority can modify.
    """
    user = request.user
    if user.role not in ['super_admin', 'epa_authority']:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

    new_thresholds = request.data.get('thresholds')
    if not new_thresholds or not isinstance(new_thresholds, list):
        return Response({
            'status': 'error',
            'message': 'thresholds must be a non-empty list'
        }, status=status.HTTP_400_BAD_REQUEST)

    if len(new_thresholds) == 0:
        return Response({
            'status': 'error',
            'message': 'At least one pollutant threshold is required'
        }, status=status.HTTP_400_BAD_REQUEST)

    # Validate each threshold entry
    required_fields = ['key', 'name', 'unit', 'limit']
    valid_keys = {'pm25', 'pm10', 'co', 'no2', 'so2', 'o3', 'voc'}
    for i, t in enumerate(new_thresholds):
        for field in required_fields:
            if field not in t:
                return Response({
                    'status': 'error',
                    'message': f'Threshold {i} missing required field: {field}'
                }, status=status.HTTP_400_BAD_REQUEST)
        if t['key'] not in valid_keys:
            return Response({
                'status': 'error',
                'message': f'Threshold {i}: invalid pollutant key "{t["key"]}". Valid keys: {", ".join(sorted(valid_keys))}'
            }, status=status.HTTP_400_BAD_REQUEST)
        if not isinstance(t['limit'], (int, float)) or t['limit'] <= 0:
            return Response({
                'status': 'error',
                'message': f'Threshold {i} ({t["key"]}): limit must be a positive number'
            }, status=status.HTTP_400_BAD_REQUEST)

    from .models import PEQSThresholdConfig

    # Get or create config
    config = PEQSThresholdConfig.objects(is_active=True).first()
    if not config:
        config = PEQSThresholdConfig(id='default')

    config.thresholds = new_thresholds
    config.updated_by = str(user.id)
    config.save()

    return Response({
        'status': 'success',
        'message': f'PEQS thresholds updated with {len(new_thresholds)} pollutants',
        'thresholds': config.thresholds,
        'updated_at': config.updated_at.isoformat(),
    })
