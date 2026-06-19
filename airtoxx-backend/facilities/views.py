from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from .models import IndustrialFacility, Zone
from .serializers import IndustrialFacilitySerializer, ZoneSerializer
from accounts.authentication import CustomJWTAuthentication
from accounts.permissions import read_only_for_facility_roles
from mongoengine import DoesNotExist
import logging

logger = logging.getLogger(__name__)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
@read_only_for_facility_roles
def zone_list(request):
    """
    List all zones for the user's organization or create a new zone.
    Only super_admin can create zones.
    """
    try:
        auth = CustomJWTAuthentication()
        user, token = auth.authenticate(request)
        
        if request.method == 'GET':
            # Filter zones by user's organization
            zones = Zone.objects(
                organization_id=user.organization_id,
                is_active=True
            ).order_by('-created_at')
            
            serializer = ZoneSerializer(zones, many=True)
            return Response({
                'status': 'success',
                'results': serializer.data
            })
            
        elif request.method == 'POST':
            # Only super_admin can create zones
            if user.role != 'super_admin':
                return Response({
                    'status': 'error',
                    'message': 'Permission denied. Only Super Admin can create zones.'
                }, status=status.HTTP_403_FORBIDDEN)
            
            # Validate that organization_id is provided in request data
            org_id = request.data.get('organization_id')
            if not org_id:
                return Response({
                    'status': 'error',
                    'message': 'organization_id is required when creating a zone'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Verify organization exists
            from accounts.models import Organization
            try:
                organization = Organization.objects.get(id=org_id)
            except DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'Organization not found'
                }, status=status.HTTP_404_NOT_FOUND)
            
            serializer = ZoneSerializer(data=request.data)
            if serializer.is_valid():
                zone_data = serializer.validated_data
                zone_data['organization_id'] = org_id
                zone_data['organization_name'] = organization.name
                
                zone = Zone(**zone_data)
                zone.save()
                
                logger.info(f"Zone created: {zone.name} by user {user.email}")
                
                return Response({
                    'status': 'success',
                    'message': 'Zone created successfully',
                    'data': ZoneSerializer(zone).data
                }, status=status.HTTP_201_CREATED)
            
            return Response({
                'status': 'error',
                'message': 'Validation failed',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        logger.error(f"Error in zone_list: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def zone_detail(request, zone_id):
    """
    Retrieve, update or delete a specific zone.
    Only super_admin can modify zones.
    """
    try:
        auth = CustomJWTAuthentication()
        user, token = auth.authenticate(request)
        
        # Get zone - regulatory roles can access any zone, others only their org
        if user.role in ['super_admin', 'epa_authority', 'enforcement_officer']:
            try:
                zone = Zone.objects.get(id=zone_id)
            except DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'Zone not found'
                }, status=status.HTTP_404_NOT_FOUND)
        else:
            try:
                zone = Zone.objects.get(
                    id=zone_id,
                    organization_id=user.organization_id
                )
            except DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'Zone not found or access denied'
                }, status=status.HTTP_404_NOT_FOUND)
        
        if request.method == 'GET':
            serializer = ZoneSerializer(zone)
            return Response({
                'status': 'success',
                'data': serializer.data
            })
            
        elif request.method == 'PUT':
            if user.role != 'super_admin':
                return Response({
                    'status': 'error',
                    'message': 'Permission denied. Only Super Admin can update zones.'
                }, status=status.HTTP_403_FORBIDDEN)
            
            serializer = ZoneSerializer(zone, data=request.data, partial=True)
            if serializer.is_valid():
                for key, value in serializer.validated_data.items():
                    setattr(zone, key, value)
                zone.save()
                
                logger.info(f"Zone updated: {zone.name} by user {user.email}")
                
                return Response({
                    'status': 'success',
                    'message': 'Zone updated successfully',
                    'data': ZoneSerializer(zone).data
                })
            
            return Response({
                'status': 'error',
                'message': 'Validation failed',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
            
        elif request.method == 'DELETE':
            if user.role != 'super_admin':
                return Response({
                    'status': 'error',
                    'message': 'Permission denied. Only Super Admin can delete zones.'
                }, status=status.HTTP_403_FORBIDDEN)
            
            zone.is_active = False
            zone.save()
            
            logger.info(f"Zone deactivated: {zone.name} by user {user.email}")
            
            return Response({
                'status': 'success',
                'message': 'Zone deactivated successfully'
            })
            
    except Exception as e:
        logger.error(f"Error in zone_detail: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
@read_only_for_facility_roles
def facility_list(request):
    """
    List all facilities for the user's organization or create a new facility.
    """
    try:
        # Get the current user from the JWT token
        auth = CustomJWTAuthentication()
        user, token = auth.authenticate(request)
        
        if request.method == 'GET':
            # Super admin and enforcement officers can see all facilities
            if user.role in ['super_admin', 'epa_authority', 'enforcement_officer']:
                facilities = IndustrialFacility.objects(
                    is_active=True
                ).order_by('-created_at')
            else:
                # Filter facilities by user's organization
                facilities = IndustrialFacility.objects(
                    organization_id=user.organization_id,
                    is_active=True
                ).order_by('-created_at')
            
            serializer = IndustrialFacilitySerializer(facilities, many=True)
            return Response({
                'status': 'success',
                'results': serializer.data
            })
            
        elif request.method == 'POST':
            # EPA authority, super admin, and facility owners can create facilities
            if user.role not in ['super_admin', 'epa_authority', 'facility_owner']:
                return Response({
                    'status': 'error',
                    'message': 'Permission denied. You do not have permission to create facilities.'
                }, status=status.HTTP_403_FORBIDDEN)
            
            # For facility owners, use their organization; for others, require organization_id in request
            if user.role == 'facility_owner':
                org_id = user.organization_id
                try:
                    organization = Organization.objects.get(id=org_id)
                except DoesNotExist:
                    return Response({
                        'status': 'error',
                        'message': 'Your organization not found'
                    }, status=status.HTTP_404_NOT_FOUND)
            else:
                # Validate that organization_id is provided in request data
                org_id = request.data.get('organization_id')
                if not org_id:
                    return Response({
                        'status': 'error',
                        'message': 'organization_id is required when creating a facility'
                    }, status=status.HTTP_400_BAD_REQUEST)
                
                # Verify organization exists
                from accounts.models import Organization
                try:
                    organization = Organization.objects.get(id=org_id)
                except DoesNotExist:
                    return Response({
                        'status': 'error',
                        'message': 'Organization not found'
                    }, status=status.HTTP_404_NOT_FOUND)
            
            # Create new facility
            serializer = IndustrialFacilitySerializer(data=request.data)
            if serializer.is_valid():
                # Create facility with specified organization
                facility_data = serializer.validated_data
                facility_data['organization_id'] = org_id
                facility_data['organization_name'] = organization.name
                
                # Auto-generate code if not provided
                if not facility_data.get('code'):
                    import uuid
                    facility_data['code'] = f"FAC-{uuid.uuid4().hex[:8].upper()}"
                
                # If zone_id is provided, look up zone_name
                zone_id = facility_data.get('zone_id', '')
                if zone_id:
                    try:
                        zone = Zone.objects.get(id=zone_id)
                        facility_data['zone_name'] = zone.name
                    except DoesNotExist:
                        pass
                
                facility = IndustrialFacility(**facility_data)
                facility.save()
                
                # Log the creation for audit purposes
                logger.info(f"Facility created: {facility.name} by user {user.email}")
                
                return Response({
                    'status': 'success',
                    'message': 'Facility created successfully',
                    'data': IndustrialFacilitySerializer(facility).data
                }, status=status.HTTP_201_CREATED)
            
            return Response({
                'status': 'error',
                'message': 'Validation failed',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        logger.error(f"Error in facility_list: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def facility_detail(request, facility_id):
    """
    Retrieve, update or delete a specific facility.
    """
    try:
        # Get the current user from the JWT token
        auth = CustomJWTAuthentication()
        user, token = auth.authenticate(request)
        
        # Get facility - regulatory roles can access any facility, others only their org
        if user.role in ['super_admin', 'epa_authority', 'enforcement_officer']:
            try:
                facility = IndustrialFacility.objects.get(id=facility_id)
            except DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'Facility not found'
                }, status=status.HTTP_404_NOT_FOUND)
        else:
            try:
                facility = IndustrialFacility.objects.get(
                    id=facility_id,
                    organization_id=user.organization_id
                )
            except DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'Facility not found or access denied'
                }, status=status.HTTP_404_NOT_FOUND)
        
        if request.method == 'GET':
            serializer = IndustrialFacilitySerializer(facility)
            return Response({
                'status': 'success',
                'data': serializer.data
            })
            
        elif request.method == 'PUT':
            # EPA authority, super admin, and facility owners can update facilities
            if user.role not in ['super_admin', 'epa_authority', 'facility_owner']:
                return Response({
                    'status': 'error',
                    'message': 'Permission denied. You do not have permission to update facilities.'
                }, status=status.HTTP_403_FORBIDDEN)
            
            serializer = IndustrialFacilitySerializer(facility, data=request.data, partial=True)
            if serializer.is_valid():
                # Update facility
                for key, value in serializer.validated_data.items():
                    setattr(facility, key, value)
                facility.save()
                
                logger.info(f"Facility updated: {facility.name} by user {user.email}")
                
                return Response({
                    'status': 'success',
                    'message': 'Facility updated successfully',
                    'data': IndustrialFacilitySerializer(facility).data
                })
            
            return Response({
                'status': 'error',
                'message': 'Validation failed',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
            
        elif request.method == 'DELETE':
            # EPA authority, super admin, and facility owners can delete facilities
            if user.role not in ['super_admin', 'epa_authority', 'facility_owner']:
                return Response({
                    'status': 'error',
                    'message': 'Permission denied. You do not have permission to delete facilities.'
                }, status=status.HTTP_403_FORBIDDEN)
            
            # Soft delete - set is_active to False
            facility.is_active = False
            facility.save()
            
            logger.info(f"Facility deactivated: {facility.name} by user {user.email}")
            
            return Response({
                'status': 'success',
                'message': 'Facility deactivated successfully'
            })
            
    except Exception as e:
        logger.error(f"Error in facility_detail: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)