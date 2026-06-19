from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from datetime import datetime, timedelta
from django.shortcuts import get_object_or_404
from .models import GasReading, SensorCalibration, SensorHealth, SensorDevice
from .serializers import GasReadingSerializer, SensorCalibrationSerializer, SensorHealthSerializer
from accounts.authentication import CustomJWTAuthentication
from accounts.permissions import enforce_historical_limit, read_only_for_facility_roles
from mongoengine import DoesNotExist
import logging
from django.conf import settings
import secrets
import string

logger = logging.getLogger(__name__)


def _generate_device_secret():
    """Generate a secure device secret"""
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(32))


def _get_authenticated_user(request):
    """Helper to get authenticated user from JWT."""
    auth = CustomJWTAuthentication()
    user, token = auth.authenticate(request)
    return user


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def register_sensor_device(request):
    """
    Register a new sensor device with the system.
    Only authorized personnel can register devices to a facility.
    """
    try:
        # Get the current user from the JWT token
        user = _get_authenticated_user(request)
        
        # Only EPA authority, super admin, or facility managers can register devices
        if user.role not in ['super_admin', 'epa_authority', 'enforcement_officer']:
            # Check if user is a facility manager for the specific facility
            facility_id = request.data.get('facility_id')
            if not facility_id:
                return Response({
                    'status': 'error',
                    'message': 'facility_id is required'
                }, status=status.HTTP_400_BAD_REQUEST)
                
            # Additional check for facility manager role would go here
            # For now, we'll restrict to higher roles
            return Response({
                'status': 'error',
                'message': 'Permission denied. You do not have permission to register devices.'
            }, status=status.HTTP_403_FORBIDDEN)
        
        device_id = request.data.get('device_id')
        device_name = request.data.get('device_name')
        facility_id = request.data.get('facility_id')
        device_type = request.data.get('device_type', 'esp32')
        
        if not all([device_id, device_name, facility_id]):
            return Response({
                'status': 'error',
                'message': 'device_id, device_name, and facility_id are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Verify that the facility exists
        from facilities.models import IndustrialFacility
        try:
            facility = IndustrialFacility.objects.get(id=facility_id)
            organization_id = facility.organization_id
        except IndustrialFacility.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Facility not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Check if device already exists
        existing_device = SensorDevice.objects(device_id=device_id).first()
        if existing_device:
            return Response({
                'status': 'error',
                'message': 'A device with this ID already exists'
            }, status=status.HTTP_409_CONFLICT)
        
        # Use hardcoded test secret for all device registrations
        device_secret = 'test_secret_123'
        
        # Create the sensor device
        device = SensorDevice(
            device_id=device_id,
            device_name=device_name,
            device_type=device_type,
            facility_id=facility_id,
            organization_id=organization_id,
            device_secret=device_secret,
            is_registered=True,
            registration_date=datetime.utcnow(),
            metadata=request.data.get('metadata', {})
        )
        device.save()
        
        logger.info(f"Sensor device registered: {device.device_id} by user {user.email}")
        
        return Response({
            'status': 'success',
            'message': 'Device registered successfully',
            'data': {
                'device_id': device.device_id,
                'device_name': device.device_name,
                'device_secret': device_secret,  # Return secret for device to store
                'registration_date': device.registration_date.isoformat()
            }
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        logger.error(f"Error in register_sensor_device: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])  # No authentication required for device auto-registration
def auto_register_device(request):
    """
    Auto-registration endpoint for ESP32 devices.
    Device sends its ID and secret to register itself.
    Facility assignment happens later through admin panel.
    """
    try:
        device_id = request.data.get('device_id')
        device_secret = request.data.get('device_secret')
        device_type = request.data.get('device_type', 'esp32')
        firmware_version = request.data.get('firmware_version', '1.0.0')
        
        if not all([device_id, device_secret]):
            return Response({
                'status': 'error',
                'message': 'device_id and device_secret are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if device already exists
        existing_device = SensorDevice.objects(device_id=device_id).first()
        
        if existing_device:
            # Device exists - verify secret (bypass with test secret)
            if device_secret != 'test_secret_123' and existing_device.device_secret != device_secret:
                return Response({
                    'status': 'error',
                    'message': 'Invalid device secret'
                }, status=status.HTTP_401_UNAUTHORIZED)
            
            # Update device status to online
            existing_device.last_seen = datetime.utcnow()
            existing_device.is_active = True
            existing_device.firmware_version = firmware_version
            existing_device.save()
            
            logger.info(f"Device re-connected: {device_id}")
            
            return Response({
                'status': 'success',
                'message': 'Device authenticated and online',
                'data': {
                    'device_id': device_id,
                    'is_registered': True,
                    'facility_assigned': existing_device.facility_id is not None,
                    'facility_id': existing_device.facility_id,
                    'organization_id': existing_device.organization_id,
                    'last_seen': existing_device.last_seen.isoformat()
                }
            }, status=status.HTTP_200_OK)
        
        # New device - auto-register without facility assignment
        new_secret = 'test_secret_123'  # Hardcoded for testing
        
        # Create the sensor device without facility/organization
        device = SensorDevice(
            device_id=device_id,
            device_name=f"Device {device_id}",  # Temporary name
            device_type=device_type,
            facility_id=None,  # Not assigned yet
            organization_id=None,  # Not assigned yet
            device_secret=new_secret,
            is_registered=True,
            is_active=True,
            registration_date=datetime.utcnow(),
            last_seen=datetime.utcnow(),
            firmware_version=firmware_version,
            metadata={
                'auto_registered': True,
                'registration_method': 'esp32_auto'
            }
        )
        device.save()
        
        logger.info(f"New device auto-registered: {device_id}")
        
        return Response({
            'status': 'success',
            'message': 'Device registered successfully. Please assign to a facility in admin panel.',
            'data': {
                'device_id': device_id,
                'is_registered': True,
                'facility_assigned': False,
                'facility_id': None,
                'organization_id': None,
                'registration_date': device.registration_date.isoformat()
            }
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        logger.error(f"Error in auto_register_device: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def assign_device_to_facility(request, device_id):
    """
    Assign an existing device to a facility.
    Only authorized personnel can assign devices.
    """
    try:
        user = _get_authenticated_user(request)
        
        # Check permissions
        if user.role not in ['super_admin', 'epa_authority', 'enforcement_officer']:
            return Response({
                'status': 'error',
                'message': 'Permission denied. You do not have permission to assign devices.'
            }, status=status.HTTP_403_FORBIDDEN)
        
        facility_id = request.data.get('facility_id')
        
        if not facility_id:
            return Response({
                'status': 'error',
                'message': 'facility_id is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Verify facility exists
        from facilities.models import IndustrialFacility
        try:
            facility = IndustrialFacility.objects.get(id=facility_id)
            organization_id = facility.organization_id
        except IndustrialFacility.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Facility not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Find or create the device
        try:
            device = SensorDevice.objects.get(device_id=device_id)
            # Update existing device
            device.facility_id = facility_id
            device.organization_id = organization_id
            device.is_active = True
            device.is_registered = True
            device.device_name = request.data.get('device_name', device.device_name)
        except SensorDevice.DoesNotExist:
            # Device deleted from DB — re-create it now
            device = SensorDevice(
                device_id=device_id,
                device_name=request.data.get('device_name', f'Device {device_id}'),
                device_type=request.data.get('device_type', 'esp32'),
                facility_id=facility_id,
                organization_id=organization_id,
                device_secret='test_secret_123',
                is_registered=True,
                is_active=True,
                registration_date=datetime.utcnow(),
                firmware_version='1.0.0'
            )
        device.updated_at = datetime.utcnow()
        device.save()
        
        logger.info(f"Device {device_id} assigned to facility {facility_id} by user {user.email}")
        
        return Response({
            'status': 'success',
            'message': 'Device assigned to facility successfully',
            'data': {
                'device_id': device.device_id,
                'device_name': device.device_name,
                'facility_id': facility_id,
                'facility_name': facility.name,
                'organization_id': organization_id
            }
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error in assign_device_to_facility: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_online_unassigned_devices(request):
    """
    Get list of online devices that are not assigned to any facility.
    Used for automatic device detection feature.
    Only authorized personnel can view this list.
    """
    try:
        user = _get_authenticated_user(request)
        
        # Check permissions - only EPA roles and enforcement officers
        if user.role not in ['super_admin', 'epa_authority', 'enforcement_officer']:
            return Response({
                'status': 'error',
                'message': 'Permission denied. You do not have permission to view unassigned devices.'
            }, status=status.HTTP_403_FORBIDDEN)
        
        # Query for devices that:
        # 1. Are registered (is_registered=True)
        # 2. Are active (is_active=True)
        # 3. Have no facility assignment (facility_id=None or missing)
        # 4. Have been seen recently (within last 2 telemetry cycles = online)
        from datetime import timedelta
        two_cycles_ago = datetime.utcnow() - timedelta(seconds=65)

        unassigned_devices = SensorDevice.objects(
            is_registered=True,
            is_active=True,
            facility_id__in=[None, ''],
            last_seen__gte=two_cycles_ago
        ).order_by('-last_seen')
        
        # Prepare response data
        device_list = []
        for device in unassigned_devices:
            device_list.append({
                'id': str(device.id),
                'device_id': device.device_id,
                'device_name': device.device_name,
                'device_type': device.device_type,
                'firmware_version': device.firmware_version,
                'is_online': True,
                'last_seen': device.last_seen.isoformat() if device.last_seen else None,
                'registration_date': device.registration_date.isoformat() if device.registration_date else None,
                'metadata': device.metadata
            })
        
        # Also find device IDs from recent GasReadings that have NO SensorDevice
        from datetime import timedelta
        five_min_ago = datetime.utcnow() - timedelta(minutes=5)
        recent_unreg = GasReading.objects(
            timestamp__gte=five_min_ago,
            facility_name="Unregistered Device"
        ).distinct('device_id')
        
        for reading_device_id in recent_unreg:
            if SensorDevice.objects(device_id=reading_device_id).count() > 0:
                continue
            if any(d['device_id'] == reading_device_id for d in device_list):
                continue
            device_list.append({
                'device_id': reading_device_id,
                'device_name': f'Device {reading_device_id}',
                'device_type': 'esp32',
                'is_online': True,
                'last_seen': None,
                'registration_date': None,
                'metadata': {'unregistered': True}
            })
        
        logger.info(f"Retrieved {len(device_list)} online unassigned devices for user {user.email}")
        
        return Response({
            'status': 'success',
            'count': len(device_list),
            'data': device_list
        })
        
    except Exception as e:
        logger.error(f"Error in get_online_unassigned_devices: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['DELETE', 'PUT'])
@permission_classes([IsAuthenticated])
def delete_sensor_device(request, device_id):
    """
    Delete or update a sensor device.
    DELETE: Remove device (super_admin and epa_authority only).
    PUT: Update device name, type, and/or facility assignment.
    Only authorized personnel can perform these actions.
    """
    try:
        user = _get_authenticated_user(request)
        
        # Find the device
        try:
            device = SensorDevice.objects.get(device_id=device_id)
        except SensorDevice.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Device not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        if request.method == 'DELETE':
            # Check permissions - only super_admin and epa_authority can delete
            if user.role not in ['super_admin', 'epa_authority']:
                return Response({
                    'status': 'error',
                    'message': 'Permission denied. You do not have permission to delete devices.'
                }, status=status.HTTP_403_FORBIDDEN)
            
            device.delete()
            logger.info(f"Device {device_id} deleted by user {user.email}")
            return Response({
                'status': 'success',
                'message': 'Device deleted successfully'
            }, status=status.HTTP_200_OK)
            
        elif request.method == 'PUT':
            # Check permissions
            if user.role not in ['super_admin', 'epa_authority', 'enforcement_officer']:
                return Response({
                    'status': 'error',
                    'message': 'Permission denied.'
                }, status=status.HTTP_403_FORBIDDEN)
            
            # Update device fields
            device_name = request.data.get('device_name')
            if device_name:
                device.device_name = device_name
            
            device_type = request.data.get('device_type')
            if device_type:
                valid_types = ['esp32', 'esp8266', 'raspberry_pi', 'custom', 'multi_sensor_array']
                if device_type in valid_types:
                    device.device_type = device_type
            
            facility_id = request.data.get('facility_id')
            if facility_id:
                from facilities.models import IndustrialFacility
                try:
                    facility = IndustrialFacility.objects.get(id=facility_id)
                    device.facility_id = facility_id
                    device.organization_id = facility.organization_id
                except IndustrialFacility.DoesNotExist:
                    return Response({
                        'status': 'error',
                        'message': 'Facility not found'
                    }, status=status.HTTP_404_NOT_FOUND)
            
            device.updated_at = datetime.utcnow()
            device.save()
            
            logger.info(f"Device {device_id} updated by user {user.email}")
            
            return Response({
                'status': 'success',
                'message': 'Device updated successfully',
                'data': {
                    'device_id': device.device_id,
                    'device_name': device.device_name,
                    'device_type': device.device_type,
                    'facility_id': device.facility_id,
                    'is_online': device.is_online()
                }
            }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error in delete_sensor_device: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_sensor_devices(request):
    """
    Get list of sensor devices with optional filtering by facility or organization.
    - EPA roles: See all devices across all organizations
    - Facility roles: See only their organization's devices
    """
    try:
        user = _get_authenticated_user(request)
        
        # Build query based on user role
        if user.role in ['super_admin', 'epa_authority', 'enforcement_officer']:
            query = {}  # EPA roles see all devices
        else:
            query = {'organization_id': user.organization_id}  # Facility roles see only their org
        
        # Add optional filters
        facility_id = request.query_params.get('facility_id')
        if facility_id:
            query['facility_id'] = facility_id
            
        device_type = request.query_params.get('device_type')
        if device_type:
            query['device_type'] = device_type
            
        is_active = request.query_params.get('is_active')
        if is_active is not None:
            query['is_active'] = is_active.lower() == 'true'
        
        devices = SensorDevice.objects(**query)
        
        # Prepare response data
        device_list = []
        for device in devices:
            # Look up facility name if device has a facility assigned
            facility_name = None
            if device.facility_id:
                try:
                    from facilities.models import IndustrialFacility
                    facility = IndustrialFacility.objects.get(id=device.facility_id)
                    facility_name = facility.name
                except Exception:
                    facility_name = 'Unknown'
            
            device_list.append({
                'id': device.id,
                'device_id': device.device_id,
                'device_name': device.device_name,
                'device_type': device.device_type,
                'facility_id': device.facility_id,
                'facility_name': facility_name,
                'is_active': device.is_active,
                'is_online': device.is_online(),
                'last_seen': device.last_seen.isoformat() if device.last_seen else None,
                'firmware_version': device.firmware_version,
                'registration_date': device.registration_date.isoformat() if device.registration_date else None,
                'created_at': device.created_at.isoformat()
            })
        
        return Response({
            'status': 'success',
            'count': len(device_list),
            'data': device_list
        })
        
    except Exception as e:
        logger.error(f"Error in get_sensor_devices: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])  # Allow hardware devices to post without authentication
def hardware_sensor_data(request):
    """
    Dedicated endpoint for ESP32 sensors to post telemetry data.
    TEMPORARY: Device authentication bypassed for initial testing.
    """
    try:
        # Extract device credentials from headers
        device_id = request.META.get('HTTP_X_DEVICE_ID') or request.data.get('device_id')
        device_secret = request.META.get('HTTP_X_DEVICE_SECRET') or request.data.get('device_secret')
        
        # TEMPORARY BYPASS: Accept any device_id for testing
        if not device_id:
            return Response({
                'status': 'error',
                'message': 'Device ID is required'
            }, status=status.HTTP_401_UNAUTHORIZED)
        
        # Try to find device — no auto-registration
        device = None
        is_unregistered = False
        try:
            device = SensorDevice.objects.get(device_id=device_id)
            
            # If device exists, verify secret (but allow bypass with 'test' secret)
            if device_secret and device_secret != 'test':
                if not device.authenticate_device(device_secret):
                    return Response({
                        'status': 'error',
                        'message': 'Invalid device credentials'
                    }, status=status.HTTP_401_UNAUTHORIZED)
            
            # Update last_seen for registered devices
            device.last_seen = datetime.utcnow()
            device.save()
        except SensorDevice.DoesNotExist:
            # Device not in DB (deleted or never registered)
            # Store data as unregistered — user will assign via auto-detection
            is_unregistered = True
            logger.info(f"Device {device_id} not registered — storing data as unregistered")
        
        # Remove device credentials from the data to be stored
        request_data = request.data.copy()
        if 'device_secret' in request_data:
            del request_data['device_secret']
        
        serializer = GasReadingSerializer(data=request_data)
        if serializer.is_valid():
            sensor_node_id = request_data.get('sensor_node_id') or device_id
            
            if not sensor_node_id:
                return Response({
                    'status': 'error',
                    'message': 'sensor_node_id is required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Determine facility info based on device registration status
            if is_unregistered:
                # Device was deleted or never registered — store as unregistered
                facility_id = ""
                organization_id = ""
                facility_name = "Unregistered Device"
            elif device and device.facility_id:
                # Registered device with facility — use its assignment
                facility_id = device.facility_id
                organization_id = device.organization_id
                from facilities.models import IndustrialFacility
                try:
                    facility = IndustrialFacility.objects.get(id=facility_id)
                    facility_name = facility.name
                except IndustrialFacility.DoesNotExist:
                    facility_name = "Unknown Facility"
            else:
                # Registered but no facility — reject
                logger.warning(f"Device {device_id} has no facility assignment — data rejected")
                return Response({
                    'status': 'error',
                    'message': 'Device has no facility assignment. Assign it via the admin panel first.'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Create the reading with organization and facility details
            reading_data = serializer.validated_data
            reading_data['device_id'] = device_id
            reading_data['sensor_node_id'] = sensor_node_id
            reading_data['facility_id'] = facility_id
            reading_data['facility_name'] = facility_name
            reading_data['organization_id'] = organization_id
            
            # Convert raw ADC values to gas concentrations if raw data is present
            mq135_voltage = reading_data.get('mq135_voltage')
            mq135_resistance = reading_data.get('mq135_resistance')
            
            if mq135_voltage and mq135_resistance and mq135_resistance > 0:
                # MQ-135 conversion formulas
                # RO = sensor resistance in clean air (needs calibration per sensor)
                # IMPORTANT: ESP32 sends resistance in Ohms, so use 10000.0 (10 kΩ)
                RO_clean_air = 10000.0  # 10 kΩ in Ohms
                ratio = mq135_resistance / RO_clean_air
                
                # Gas concentration = a * ratio^b (from sensor datasheet curves)
                # Lower ratio = higher gas concentration
                if ratio > 0:
                    # NO2 conversion (ppb)
                    reading_data['mq135_no2'] = round(100 * (ratio ** -1.5), 2)
                    
                    # CO conversion (ppm)
                    reading_data['mq135_co'] = round(50 * (ratio ** -1.7), 2)
                    
                    # NH3 conversion (ppm)
                    reading_data['mq135_nh3'] = round(75 * (ratio ** -1.6), 2)
                    
                    # Cap values to realistic ranges
                    reading_data['mq135_no2'] = max(0.1, min(reading_data['mq135_no2'], 1000))
                    reading_data['mq135_co'] = max(0.1, min(reading_data['mq135_co'], 100))
                    reading_data['mq135_nh3'] = max(0.1, min(reading_data['mq135_nh3'], 100))
            
            # MQ-7 conversion (CO sensor)
            mq7_voltage = reading_data.get('mq7_voltage')
            mq7_resistance = reading_data.get('mq7_resistance')
            
            if mq7_voltage and mq7_voltage > 0 and mq7_resistance and mq7_resistance > 0:
                # MQ-7 CO conversion
                # Use calibrated R0 from ESP32 if available, fall back to 10000.0
                mq7_r0 = reading_data.get('mq7_r0', 0)
                RO_clean_air = mq7_r0 if (mq7_r0 and mq7_r0 > 0) else 10000.0
                ratio = mq7_resistance / RO_clean_air
                
                if ratio > 0:
                    reading_data['mq7_co'] = round(19.32 * (ratio ** -0.64), 2)
                    # Cap to realistic range (max 1000 ppm for CO)
                    reading_data['mq7_co'] = max(0.1, min(reading_data['mq7_co'], 1000))
            
            # Only estimate PM if no real PMS5003 data was sent by the ESP32
            has_real_pm = reading_data.get('pm25') is not None or reading_data.get('pm10') is not None
            
            if not has_real_pm:
                # Estimate PM2.5 from overall pollution index (simplified)
                # NOTE: This is an estimation since we don't have a PM sensor
                # IMPORTANT: Convert NO2 from ppb to ppm before mixing units
                no2_ppm = reading_data.get('mq135_no2', 0) / 1000.0  # ppb → ppm
                
                total_pollution = (
                    no2_ppm * 0.3 +
                    reading_data.get('mq135_co', 0) * 0.3 +
                    reading_data.get('mq135_nh3', 0) * 0.2 +
                    reading_data.get('mq7_co', 0) * 0.2
                )
                reading_data['pm25'] = round(total_pollution * 1.2, 2)
                
                # Sanity check: Don't store garbage PM2.5 values
                if reading_data.get('pm25', 0) <= 0:
                    logger.warning(f"PM2.5 calculated as zero or negative for device {device_id} - setting to None")
                    reading_data['pm25'] = None
            else:
                logger.info(f"Using real PMS5003 PM data from device {device_id}: PM1.0={reading_data.get('pm1_0')}, PM2.5={reading_data.get('pm25')}, PM10={reading_data.get('pm10')}")
            
            # Create the reading
            reading = GasReading(**reading_data)
            
            # Calculate AQI and compliance
            reading.calculate_aqi()
            reading.check_peqs_compliance()
            reading.validate_data_quality()
            
            # Debug logging for AQI troubleshooting
            ratio_value = mq135_resistance / 10000.0 if mq135_resistance else None
            ratio_str = f"{ratio_value:.4f}" if ratio_value else "N/A"
            logger.debug(
                f"[AQI DEBUG] device={device_id} | "
                f"mq135_resistance={mq135_resistance} | ratio={ratio_str} | "
                f"NO2={reading_data.get('mq135_no2')} ppb | "
                f"CO={reading_data.get('mq135_co')} ppm | "
                f"NH3={reading_data.get('mq135_nh3')} ppm | "
                f"MQ7_CO={reading_data.get('mq7_co')} ppm | "
                f"PM2.5={reading_data.get('pm25')} μg/m³ | "
                f"AQI={reading.aqi} | Category={reading.aqi_category}"
            )
            
            reading.save()
            
            # --- Fetch IQAir AQI if facility has an assigned IQAir location ---
            if facility_id and not is_unregistered:
                logger.info(f"IQAir check: facility_id={facility_id}, device={device_id}")
                try:
                    from facilities.models import IndustrialFacility
                    facility_obj = IndustrialFacility.objects.get(id=facility_id)
                    logger.info(f"IQAir facility lookup OK: {facility_obj.name}, iqair_city='{facility_obj.iqair_city}', iqair_state='{facility_obj.iqair_state}'")
                    
                    # Read API key from EmailConfiguration settings
                    from enforcement.models import EmailConfiguration
                    email_config = EmailConfiguration.objects.filter(id='default').first()
                    iqair_key = email_config.iqair_api_key.strip() if email_config and email_config.iqair_api_key else ''
                    
                    if not iqair_key:
                        logger.warning(f"IQAir: No API key configured in EmailConfiguration settings")
                    else:
                        import urllib.request, json
                        
                        city = facility_obj.iqair_city
                        state = facility_obj.iqair_state or ''
                        country = facility_obj.iqair_country or 'Pakistan'
                        
                        # If state is empty but city is set, try to discover the state
                        if city and not state:
                            logger.info(f"IQAir: State missing for city '{city}' — attempting to discover state from IQAir")
                            try:
                                states_url = f"https://api.airvisual.com/v2/states?country={urllib.request.quote(country)}&key={iqair_key}"
                                states_req = urllib.request.Request(states_url, headers={'User-Agent': 'AirToxX/1.0'})
                                with urllib.request.urlopen(states_req, timeout=15) as states_resp:
                                    states_data = json.loads(states_resp.read().decode('utf-8'))
                                
                                if states_data.get('status') == 'success':
                                    state_list = states_data.get('data', [])
                                    logger.info(f"IQAir: Found {len(state_list)} states for {country} — scanning for city '{city}'")
                                    
                                    for st in state_list:
                                        state_name = st.get('state', st) if isinstance(st, dict) else st
                                        try:
                                            cities_url = f"https://api.airvisual.com/v2/cities?state={urllib.request.quote(str(state_name))}&country={urllib.request.quote(country)}&key={iqair_key}"
                                            cities_req = urllib.request.Request(cities_url, headers={'User-Agent': 'AirToxX/1.0'})
                                            with urllib.request.urlopen(cities_req, timeout=10) as cities_resp:
                                                cities_data = json.loads(cities_resp.read().decode('utf-8'))
                                            
                                            if cities_data.get('status') == 'success':
                                                city_list = cities_data.get('data', [])
                                                for c in city_list:
                                                    c_name = c.get('city', c) if isinstance(c, dict) else c
                                                    if c_name and str(c_name).strip().lower() == city.strip().lower():
                                                        state = str(state_name)
                                                        logger.info(f"IQAir: Discovered state='{state}' for city '{city}'!")
                                                        # Save state back to facility for future readings
                                                        try:
                                                            facility_obj.iqair_state = state
                                                            facility_obj.save()
                                                            logger.info(f"IQAir: Saved discovered state '{state}' to facility {facility_obj.name}")
                                                        except Exception as save_err:
                                                            logger.warning(f"IQAir: Could not save state to facility: {save_err}")
                                                        break
                                                if state:
                                                    break
                                        except Exception as cities_err:
                                            logger.warning(f"IQAir: Error checking state '{state_name}': {cities_err}")
                                            continue
                                
                                if not state:
                                    logger.warning(f"IQAir: Could not discover state for city '{city}' after scanning all states")
                            except Exception as state_discovery_err:
                                logger.warning(f"IQAir: State discovery failed: {state_discovery_err}")
                        
                        if city and state:
                            iqair_url = (
                                f"https://api.airvisual.com/v2/city?"
                                f"city={urllib.request.quote(city)}&"
                                f"state={urllib.request.quote(state)}&"
                                f"country={urllib.request.quote(country)}&"
                                f"key={iqair_key}"
                            )
                            logger.info(f"IQAir: Fetching /v2/city for city={city}, state={state}")
                            try:
                                req = urllib.request.Request(iqair_url, headers={'User-Agent': 'AirToxX/1.0'})
                                with urllib.request.urlopen(req, timeout=10) as resp:
                                    iqair_result = json.loads(resp.read().decode('utf-8'))
                                logger.info(f"IQAir API response status: {iqair_result.get('status')}")
                                if iqair_result.get('status') == 'success':
                                    pollution = iqair_result.get('data', {}).get('current', {}).get('pollution', {})
                                    iqair_aqi_val = pollution.get('aqius')
                                    logger.info(f"IQAir pollution data: {pollution}")
                                    if iqair_aqi_val is not None:
                                        reading.iqair_aqi = int(iqair_aqi_val)
                                        # Map to category
                                        if iqair_aqi_val <= 50:
                                            reading.iqair_aqi_category = 'good'
                                        elif iqair_aqi_val <= 100:
                                            reading.iqair_aqi_category = 'moderate'
                                        elif iqair_aqi_val <= 150:
                                            reading.iqair_aqi_category = 'unhealthy_sensitive'
                                        elif iqair_aqi_val <= 200:
                                            reading.iqair_aqi_category = 'unhealthy'
                                        elif iqair_aqi_val <= 300:
                                            reading.iqair_aqi_category = 'very_unhealthy'
                                        else:
                                            reading.iqair_aqi_category = 'hazardous'
                                        reading.save()
                                        logger.info(f"IQAir AQI fetched for {city}: {iqair_aqi_val} \u2192 {reading.iqair_aqi_category}")
                                                                                
                                        # --- AQI Deviation Check ---
                                        # Calculate deviation % between sensor AQI and IQAir reference AQI
                                        # Formula: |sensor AQI - iqair AQI| / max(iqair AQI, 20) \u00d7 100
                                        if reading.aqi is not None and reading.iqair_aqi is not None:
                                            sensor_aqi = reading.aqi
                                            official_aqi = reading.iqair_aqi
                                            official_floor = max(official_aqi, 20)  # Floor at 20 to prevent inflated deviations
                                            deviation_pct = round(abs(sensor_aqi - official_aqi) / official_floor * 100, 1)
                                            reading.aqi_deviation_pct = deviation_pct
                                            reading.save()
                                            logger.info(f"AQI Deviation: sensor={sensor_aqi}, official={official_aqi}, deviation={deviation_pct}%")
                                                                                    
                                            # If deviation exceeds thresholds, create violation ticket
                                            if deviation_pct > 30:
                                                # Determine severity based on deviation
                                                if deviation_pct > 50:
                                                    severity = 'critical'
                                                elif deviation_pct > 30:
                                                    severity = 'major'
                                                else:
                                                    severity = 'moderate'
                                                                                        
                                                from enforcement.models import ViolationTicket
                                                from enforcement.fine_config import calculate_fine
                                                                                        
                                                # Check for existing open ticket for this facility
                                                existing_ticket = ViolationTicket.objects(
                                                    facility_id=facility_id,
                                                    violation_type='aqi_deviation',
                                                    status__in=['open', 'under_review']
                                                ).first()
                                                                                        
                                                if not existing_ticket:
                                                    ticket_number = f"AUTO-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{reading.id[:6]}-aqid"
                                                                                            
                                                    prior_count = ViolationTicket.objects(
                                                        facility_id=facility_id,
                                                        status__in=['resolved', 'closed', 'appealed']
                                                    ).count()
                                                                                            
                                                    fine = calculate_fine(
                                                        violation_type='aqi_deviation',
                                                        severity_level=severity,
                                                        threshold_percentage=deviation_pct,
                                                        prior_violations=prior_count
                                                    )
                                                                                            
                                                    ticket = ViolationTicket(
                                                        ticket_number=ticket_number,
                                                        violation_type='aqi_deviation',
                                                        facility_id=facility_id,
                                                        facility_name=reading.facility_name or 'Unknown',
                                                        organization_id=reading.organization_id or '',
                                                        sensor_node_id=reading.sensor_node_id or reading.device_id,
                                                        violation_date=reading.timestamp or datetime.utcnow(),
                                                        violation_reading=sensor_aqi,
                                                        threshold_value=official_aqi,
                                                        threshold_percentage=deviation_pct,
                                                        peqs_standard="IQAir Reference AQI Deviation",
                                                        peqs_limit_value=official_aqi,
                                                        severity_level=severity,
                                                        status='open',
                                                        detected_at=reading.timestamp or datetime.utcnow(),
                                                        penalty_amount=0,
                                                        metadata={
                                                            'source': 'auto_detected',
                                                            'source_reading_id': reading.id,
                                                            'sensor_aqi': sensor_aqi,
                                                            'iqair_aqi': official_aqi,
                                                            'deviation_pct': deviation_pct,
                                                            'iqair_city': city,
                                                            'iqair_state': state,
                                                            'reading_timestamp': reading.timestamp.isoformat() if reading.timestamp else None
                                                        }
                                                    )
                                                    ticket.save()
                                                                                            
                                                    # Set fine details
                                                    ticket.base_penalty = fine['base_penalty']
                                                    ticket.severity_multiplier = fine['severity_multiplier']
                                                    ticket.duration_multiplier = fine['duration_multiplier']
                                                    ticket.repeat_offense_multiplier = fine['repeat_offense_multiplier']
                                                    ticket.calculated_penalty = fine['calculated_penalty']
                                                    ticket.penalty_amount = fine['penalty_amount']
                                                    ticket.penalty_currency = fine['currency']
                                                    ticket.penalty_reason = f"AQI Deviation: sensor AQI {sensor_aqi} vs IQAir AQI {official_aqi} ({deviation_pct}% deviation)"
                                                    ticket.payment_status = 'pending'
                                                    ticket.payment_due_date = datetime.utcnow() + timedelta(days=30)
                                                    ticket.status_history = [{
                                                        'timestamp': datetime.utcnow().isoformat(),
                                                        'status': 'open',
                                                        'changed_by': 'system',
                                                        'notes': f'Auto-detected AQI deviation anomaly \u2014 {deviation_pct}% deviation from IQAir reference'
                                                    }]
                                                    ticket.save()
                                                                                            
                                                    logger.info(f"AQI Deviation TICKET CREATED: {ticket.ticket_number} \u2014 {deviation_pct}% deviation (severity={severity}, fine=PKR {fine['penalty_amount']:,})")
                                                                                            
                                                    # Send email notification
                                                    try:
                                                        from enforcement.email_notifications import send_violation_notification
                                                        if ticket.organization_id:
                                                            send_violation_notification(ticket.organization_id, ticket)
                                                    except Exception as email_err:
                                                        logger.warning(f"AQI Deviation email notification failed: {email_err}")
                                                else:
                                                    logger.info(f"AQI Deviation: Existing ticket {existing_ticket.ticket_number} already open for facility \u2014 skipping")
                                            elif deviation_pct > 15:
                                                # Moderate variation \u2014 log warning but no ticket
                                                logger.info(f"AQI Deviation: Moderate variation ({deviation_pct}%) \u2014 no ticket created")
                                            else:
                                                logger.info(f"AQI Deviation: Normal ({deviation_pct}%) \u2014 within acceptable range")
                                    else:
                                        logger.warning(f"IQAir: No aqius in pollution data: {pollution}")
                                else:
                                    err_msg = iqair_result.get('data', {}).get('message', 'unknown')
                                    logger.warning(f"IQAir API returned non-success: {err_msg}")
                            except Exception as iqair_err:
                                logger.warning(f"IQAir fetch failed for {city}: {iqair_err}")
                        elif city:
                            logger.warning(f"IQAir: Cannot fetch AQI for city '{city}' — state unknown and could not be discovered")
                except Exception as lookup_err:
                    logger.warning(f"Could not look up facility IQAir location for facility_id={facility_id}: {lookup_err}")
            elif not facility_id:
                logger.info(f"IQAir: No facility_id for reading from device {device_id}")
            elif is_unregistered:
                logger.info(f"IQAir: Device {device_id} is unregistered, skipping IQAir fetch")
            
            # Update device last_seen only AFTER valid sensor data is stored
            # Also skip if ALL sensors appear disconnected (MQ in implausible range + no PMS5003)
            mq135_ok = reading_data.get('mq135_resistance') and 500 < reading_data['mq135_resistance'] < 500000
            mq7_ok = reading_data.get('mq7_resistance') and 100 < reading_data['mq7_resistance'] < 500000
            has_pms = reading_data.get('pm25') is not None or reading_data.get('pm10') is not None
            
            if device and (mq135_ok or mq7_ok or has_pms):
                device.update_last_seen()
            elif device:
                logger.warning(f"Device {device_id}: no plausible sensor data — NOT updating last_seen (sensors likely disconnected)")
            
            logger.info(f"Hardware sensor reading created: {reading.device_id}")
            
            # Trigger violation detection asynchronously
            from enforcement.violation_detector import check_and_create_violation_tickets
            check_and_create_violation_tickets()
            
            return Response({
                'status': 'success',
                'message': 'Sensor data received successfully',
                'data': GasReadingSerializer(reading).data
            }, status=status.HTTP_201_CREATED)
        
        return Response({
            'status': 'error',
            'message': 'Validation failed',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        logger.error(f"Error in hardware_sensor_data: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
@read_only_for_facility_roles
def telemetry_data_list(request):
    """
    List telemetry data or create new telemetry reading.
    """
    try:
        # Get the current user from the JWT token
        auth = CustomJWTAuthentication()
        user, token = auth.authenticate(request)
        
        if request.method == 'GET':
            # Get query parameters
            facility_id = request.query_params.get('facility_id')
            device_id = request.query_params.get('device_id')
            sensor_node_id = request.query_params.get('sensor_node_id')
            start_date = request.query_params.get('start_date')
            end_date = request.query_params.get('end_date')
            page = int(request.query_params.get('page', 1))
            page_size = int(request.query_params.get('page_size', 20))
            limit = int(request.query_params.get('limit', 100))
            
            # Build query - EPA roles can see all data
            if user.role in ['super_admin', 'epa_authority', 'enforcement_officer']:
                query = {}
            else:
                query = {'organization_id': user.organization_id}
            
            if facility_id:
                query['facility_id'] = facility_id
            if device_id:
                query['device_id'] = device_id
            if sensor_node_id:
                query['sensor_node_id'] = sensor_node_id
            
            # Date range filtering with role-based historical limits
            if start_date:
                try:
                    requested_start_dt = datetime.fromisoformat(start_date)
                except ValueError:
                    requested_start_dt = None
            else:
                requested_start_dt = None
            
            # Enforce historical data limit based on user role
            enforced_start_dt = enforce_historical_limit(user, requested_start_dt)
            query['timestamp__gte'] = enforced_start_dt
            
            if end_date:
                try:
                    end_dt = datetime.fromisoformat(end_date)
                    query['timestamp__lte'] = end_dt
                except ValueError:
                    pass
            
            # Execute query with pagination
            total = GasReading.objects(**query).count()
            skip = (page - 1) * page_size
            readings = GasReading.objects(**query).order_by('-timestamp').skip(skip).limit(page_size)
            
            serializer = GasReadingSerializer(readings, many=True)
            return Response({
                'status': 'success',
                'results': serializer.data,
                'total': total,
                'page': page,
                'page_size': page_size,
                'total_pages': (total + page_size - 1) // page_size if page_size > 0 else 0
            })
            
        elif request.method == 'POST':
            # Only EPA authority and super admin can create telemetry data
            if user.role not in ['super_admin', 'epa_authority']:
                return Response({
                    'status': 'error',
                    'message': 'Permission denied. You do not have permission to create telemetry data.'
                }, status=status.HTTP_403_FORBIDDEN)
            
            # Create new telemetry reading
            serializer = GasReadingSerializer(data=request.data)
            if serializer.is_valid():
                # Create reading with user's organization
                reading_data = serializer.validated_data
                reading_data['organization_id'] = user.organization_id
                
                # If facility_id is not provided, try to get it from device_id
                if 'facility_id' not in reading_data:
                    # For now, we'll require facility_id to be provided
                    return Response({
                        'status': 'error',
                        'message': 'facility_id is required'
                    }, status=status.HTTP_400_BAD_REQUEST)
                
                # Create the reading
                reading = GasReading(**reading_data)
                
                # Calculate AQI and compliance
                reading.calculate_aqi()
                reading.check_peqs_compliance()
                reading.validate_data_quality()
                
                reading.save()
                
                logger.info(f"Telemetry reading created: {reading.device_id} by user {user.email}")
                
                return Response({
                    'status': 'success',
                    'message': 'Telemetry reading created successfully',
                    'data': GasReadingSerializer(reading).data
                }, status=status.HTTP_201_CREATED)
            
            return Response({
                'status': 'error',
                'message': 'Validation failed',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        logger.error(f"Error in telemetry_data_list: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def telemetry_data_detail(request, data_id):
    """
    Retrieve, update or delete a specific telemetry reading.
    """
    try:
        # Get the current user from the JWT token
        auth = CustomJWTAuthentication()
        user, token = auth.authenticate(request)
        
        # Get reading and ensure it belongs to user's organization
        try:
            reading = GasReading.objects.get(
                id=data_id,
                organization_id=user.organization_id
            )
        except DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Telemetry reading not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        if request.method == 'GET':
            serializer = GasReadingSerializer(reading)
            return Response({
                'status': 'success',
                'data': serializer.data
            })
            
        elif request.method == 'PUT':
            # Only EPA authority and super admin can update telemetry data
            if user.role not in ['super_admin', 'epa_authority']:
                return Response({
                    'status': 'error',
                    'message': 'Permission denied. You do not have permission to update telemetry data.'
                }, status=status.HTTP_403_FORBIDDEN)
            
            serializer = GasReadingSerializer(reading, data=request.data, partial=True)
            if serializer.is_valid():
                # Update reading
                for key, value in serializer.validated_data.items():
                    setattr(reading, key, value)
                
                # Recalculate AQI and compliance if relevant fields changed
                reading.calculate_aqi()
                reading.check_peqs_compliance()
                reading.validate_data_quality()
                
                reading.save()
                
                logger.info(f"Telemetry reading updated: {reading.device_id} by user {user.email}")
                
                return Response({
                    'status': 'success',
                    'message': 'Telemetry reading updated successfully',
                    'data': GasReadingSerializer(reading).data
                })
            
            return Response({
                'status': 'error',
                'message': 'Validation failed',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
            
        elif request.method == 'DELETE':
            # Only EPA authority and super admin can delete telemetry data
            if user.role not in ['super_admin', 'epa_authority']:
                return Response({
                    'status': 'error',
                    'message': 'Permission denied. You do not have permission to delete telemetry data.'
                }, status=status.HTTP_403_FORBIDDEN)
            
            # Soft delete - set is_valid to False
            reading.is_valid = False
            reading.save()
            
            logger.info(f"Telemetry reading invalidated: {reading.device_id} by user {user.email}")
            
            return Response({
                'status': 'success',
                'message': 'Telemetry reading invalidated successfully'
            })
            
    except Exception as e:
        logger.error(f"Error in telemetry_data_detail: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def telemetry_dashboard(request):
    """
    Get telemetry dashboard data - summary statistics and recent readings.
    """
    try:
        # Get the current user from the JWT token
        auth = CustomJWTAuthentication()
        user, token = auth.authenticate(request)
        
        # Get facility_id from query params
        facility_id = request.query_params.get('facility_id')
        
        # Base query - EPA roles can see all data
        if user.role in ['super_admin', 'epa_authority', 'enforcement_officer']:
            query = {}
        else:
            query = {'organization_id': user.organization_id}
        if facility_id:
            query['facility_id'] = facility_id
        
        # Get recent readings (last 24 hours)
        last_24h = datetime.utcnow() - timedelta(hours=24)
        recent_readings = GasReading.objects(
            **query,
            timestamp__gte=last_24h,
            is_valid=True
        ).order_by('-timestamp')[:50]
        
        # Calculate statistics
        total_readings = recent_readings.count()
        
        # AQI distribution
        aqi_categories = {}
        for reading in recent_readings:
            if reading.aqi_category:
                aqi_categories[reading.aqi_category] = aqi_categories.get(reading.aqi_category, 0) + 1
        
        # Violation statistics
        violations = {}
        for reading in recent_readings:
            if reading.violation_severity and reading.violation_severity != 'none':
                violations[reading.violation_severity] = violations.get(reading.violation_severity, 0) + 1
        
        # Average readings
        avg_pm1_0 = recent_readings.average('pm1_0') if total_readings > 0 else 0
        avg_pm25 = recent_readings.average('pm25') if total_readings > 0 else 0
        avg_pm10 = recent_readings.average('pm10') if total_readings > 0 else 0
        avg_temperature = recent_readings.average('temperature') if total_readings > 0 else 0
        avg_humidity = recent_readings.average('humidity') if total_readings > 0 else 0
        avg_co = recent_readings.average('mq135_co') if total_readings > 0 else 0
        avg_no2 = recent_readings.average('mq135_no2') if total_readings > 0 else 0
        avg_nh3 = recent_readings.average('mq135_nh3') if total_readings > 0 else 0
        
        # Latest temperature and humidity (most recent reading, not 24h average)
        latest_temperature = recent_readings[0].temperature if total_readings > 0 and recent_readings[0].temperature else 0
        latest_humidity = recent_readings[0].humidity if total_readings > 0 and recent_readings[0].humidity else 0
        
        # Derive current AQI from average PM2.5 (using configurable DB breakpoints)
        from enforcement.aqi_utils import get_aqi_from_pm25

        current_aqi, current_aqi_category = get_aqi_from_pm25(avg_pm25)
        
        # Active devices count
        active_devices = recent_readings.distinct('device_id')
        
        return Response({
            'status': 'success',
            'data': {
                'summary': {
                    'total_readings_24h': total_readings,
                    'active_devices': len(active_devices),
                    'avg_pm1_0': round(avg_pm1_0, 2) if avg_pm1_0 else 0,
                    'avg_pm25': round(avg_pm25, 2) if avg_pm25 else 0,
                    'avg_pm10': round(avg_pm10, 2) if avg_pm10 else 0,
                    'current_aqi': current_aqi,
                    'current_aqi_category': current_aqi_category,
                    'avg_temperature': round(avg_temperature, 2) if avg_temperature else 0,
                    'avg_humidity': round(avg_humidity, 2) if avg_humidity else 0,
                    'latest_temperature': round(latest_temperature, 2) if latest_temperature else 0,
                    'latest_humidity': round(latest_humidity, 2) if latest_humidity else 0,
                    'avg_co': round(avg_co, 2) if avg_co else 0,
                    'avg_no2': round(avg_no2, 2) if avg_no2 else 0,
                    'avg_nh3': round(avg_nh3, 2) if avg_nh3 else 0
                },
                'aqi_distribution': aqi_categories,
                'violations': violations,
                'recent_readings': GasReadingSerializer(recent_readings[:10], many=True).data
            }
        })
        
    except Exception as e:
        logger.error(f"Error in telemetry_dashboard: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)