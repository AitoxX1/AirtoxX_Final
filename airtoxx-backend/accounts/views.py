from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from mongoengine import DoesNotExist
from datetime import datetime, timedelta
import logging

from .models import User, Organization, UserSession
from .password_utils import check_password, make_password
from .serializers import (
    UserSerializer,
    SuperAdminUserSerializer,
    SuperAdminUserCreateSerializer,
    UserRegistrationSerializer,
    OrganizationSerializer,
    PasswordChangeSerializer
)
from .authentication import get_user_by_email, get_user_by_id, CustomJWTUtils
from .audit import AuditService, AuditActions, AuditResources
from .utils import get_client_ip
from .rate_limiter import rate_limit_login

logger = logging.getLogger(__name__)

@api_view(['POST'])
@permission_classes([AllowAny])
@rate_limit_login
def login_user(request):
    """
    Custom login view that works with MongoDB and custom JWT.
    """
    email = request.data.get('email')
    password = request.data.get('password')
    
    if not email or not password:
        return Response({
            'error': 'Missing credentials',
            'message': 'Email and password are required.'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        # Find user by email
        user = User.objects.get(email=email)
        
        # Check password
        if not check_password(password, user.password):
            raise User.DoesNotExist("Invalid credentials")
        
        if not user.is_active:
            return Response({
                'error': 'Account disabled',
                'message': 'Your account has been disabled.'
            }, status=status.HTTP_403_FORBIDDEN)
        
        # Generate tokens using custom JWT
        tokens = CustomJWTUtils.generate_tokens(user)
        
        # Create session record
        session = UserSession(
            user_id=str(user.id),
            session_key=tokens['refresh'],
            ip_address=request.META.get('REMOTE_ADDR', ''),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            expires_at=datetime.utcnow() + timedelta(days=7)
        )
        session.save()
        
        # Log successful login
        AuditService.log_action(
            user=user,
            action=AuditActions.LOGIN,
            resource=AuditResources.USER,
            resource_id=str(user.id),
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            request_method=request.method,
            request_path=request.path,
            before_state={'last_login': user.last_login.isoformat() if user.last_login else None},
            after_state={'session_created': str(session.id)},
            severity='LOW'
        )
        
        # Update user's last login
        user.last_login = datetime.utcnow()
        user.save()
        
        # Serialize user data
        user_serializer = UserSerializer(user)
        
        return Response({
            'success': True,
            'message': 'Login successful',
            'token': tokens['access'],  # For backward compatibility
            'refresh': tokens['refresh'],
            'user': user_serializer.data,
            'data': tokens  # Keep original structure for compatibility
        }, status=status.HTTP_200_OK)
        
    except User.DoesNotExist:
        # Log failed login attempt
        try:
            user = User.objects.get(email=email)
            AuditService.log_action(
                user=user,
                action=AuditActions.LOGIN_FAILED,
                resource=AuditResources.USER,
                resource_id=str(user.id),
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                request_method=request.method,
                request_path=request.path,
                status='FAILED',
                error_message='Invalid credentials'
            )
        except User.DoesNotExist:
            pass
        
        return Response({
            'error': 'Invalid credentials',
            'message': 'Email or password is incorrect.'
        }, status=status.HTTP_401_UNAUTHORIZED)
        
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        return Response({
            'error': 'Login failed',
            'message': 'An error occurred during login.'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# ================= ORGANIZATION MANAGEMENT ENDPOINTS =================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_all_organizations(request):
    """
    Get all organizations (Super Admin or EPA Authority).
    """
    user = request.user
    
    # Check if user is super admin or epa authority
    if not user.has_role('super_admin') and not user.has_role('epa_authority'):
        return Response({
            'success': False,
            'message': 'Permission denied. Super Admin or EPA Authority access required.'
        }, status=status.HTTP_403_FORBIDDEN)
    
    try:
        # Get pagination parameters
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        search = request.GET.get('search', '')
        org_type = request.GET.get('org_type', '')
        
        # Build query
        query = {}
        if search:
            query['$or'] = [
                {'name__icontains': search},
                {'code__icontains': search},
                {'email__icontains': search}
            ]
        if org_type:
            query['org_type'] = org_type
        
        # Get total count
        total_orgs = Organization.objects(**query).count() if query else Organization.objects.count()
        
        # Get paginated organizations
        skip = (page - 1) * page_size
        organizations = Organization.objects(**query).skip(skip).limit(page_size)
        
        serializer = OrganizationSerializer(organizations, many=True)
        
        # Add user count for each organization
        org_data = serializer.data
        for org in org_data:
            org['user_count'] = User.objects(organization_id=org['id']).count()
        
        return Response({
            'success': True,
            'message': 'Organizations retrieved successfully',
            'data': {
                'organizations': org_data,
                'pagination': {
                    'total': total_orgs,
                    'page': page,
                    'page_size': page_size,
                    'total_pages': (total_orgs + page_size - 1) // page_size
                }
            }
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Get all organizations error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Failed to retrieve organizations',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_organization(request):
    """
    Create a new organization (Super Admin only).
    """
    user = request.user
    
    # Check if user is super admin
    if not user.has_role('super_admin'):
        return Response({
            'success': False,
            'message': 'Permission denied. Super Admin access required.'
        }, status=status.HTTP_403_FORBIDDEN)
    
    try:
        # Validate required fields
        name = request.data.get('name')
        code = request.data.get('code')
        email = request.data.get('email')
        
        if not name or not code or not email:
            return Response({
                'success': False,
                'message': 'Name, code, and email are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if code already exists
        if Organization.objects(code=code).first():
            return Response({
                'success': False,
                'message': 'Organization code already exists'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Create organization
        organization = Organization(
            name=name,
            code=code,
            email=email,
            org_type=request.data.get('org_type', 'industrial'),
            phone=request.data.get('phone', ''),
            address=request.data.get('address', ''),
            is_active=request.data.get('is_active', True),
            verified=request.data.get('verified', False),
            metadata=request.data.get('metadata', {})
        )
        organization.save()
        
        logger.info(f"Super Admin {user.email} created organization {organization.name}")
        
        return Response({
            'success': True,
            'message': 'Organization created successfully',
            'data': OrganizationSerializer(organization).data
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        logger.error(f"Create organization error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Failed to create organization',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def manage_organization(request, org_id):
    """
    Get, update, or delete a specific organization (Super Admin only).
    """
    user = request.user
    
    # Check if user is super admin or epa authority
    if not user.has_role('super_admin') and not user.has_role('epa_authority'):
        return Response({
            'success': False,
            'message': 'Permission denied. Super Admin or EPA Authority access required.'
        }, status=status.HTTP_403_FORBIDDEN)
    
    try:
        organization = Organization.objects.get(id=org_id)
        
        if request.method == 'GET':
            # Get organization details
            serializer = OrganizationSerializer(organization)
            org_data = serializer.data
            org_data['user_count'] = User.objects(organization_id=org_id).count()
            
            return Response({
                'success': True,
                'message': 'Organization retrieved successfully',
                'data': org_data
            }, status=status.HTTP_200_OK)
            
        elif request.method == 'PUT':
            # Update organization
            for field in ['name', 'email', 'phone', 'address', 'is_active', 'verified']:
                if field in request.data:
                    setattr(organization, field, request.data[field])
            
            # Validate org_type separately
            if 'org_type' in request.data:
                valid_org_types = ['epa', 'industrial', 'consulting', 'government']
                new_org_type = request.data['org_type']
                if new_org_type in valid_org_types:
                    organization.org_type = new_org_type
                else:
                    return Response({
                        'success': False,
                        'message': f'Invalid org_type. Must be one of: {valid_org_types}'
                    }, status=status.HTTP_400_BAD_REQUEST)
            
            organization.updated_at = datetime.utcnow()
            organization.save()
            
            logger.info(f"Super Admin {user.email} updated organization {organization.name}")
            
            return Response({
                'success': True,
                'message': 'Organization updated successfully',
                'data': OrganizationSerializer(organization).data
            }, status=status.HTTP_200_OK)
            
        elif request.method == 'DELETE':
            # Check if organization has users
            user_count = User.objects(organization_id=org_id).count()
            if user_count > 0:
                return Response({
                    'success': False,
                    'message': 'Cannot delete organization with existing users. Delete or reassign users first.'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # CASCADE DELETE: Remove all related data
            from facilities.models import IndustrialFacility, Zone
            from enforcement.models import ViolationTicket, AppealProcess
            from telemetry.models import SensorDevice
            
            # Delete all facilities
            facility_count = IndustrialFacility.objects(organization_id=org_id).count()
            IndustrialFacility.objects(organization_id=org_id).delete()
            
            # Delete all zones
            zone_count = Zone.objects(organization_id=org_id).count()
            Zone.objects(organization_id=org_id).delete()
            
            # Delete all sensor devices
            sensor_count = SensorDevice.objects(organization_id=org_id).count()
            SensorDevice.objects(organization_id=org_id).delete()
            
            # Delete all violations
            violation_count = ViolationTicket.objects(organization_id=org_id).count()
            ViolationTicket.objects(organization_id=org_id).delete()
            
            # Delete all appeals (linked via violation_ticket_id, not org_id)
            org_violation_ids = [v.id for v in ViolationTicket.objects(organization_id=org_id).only('id')]
            appeal_count = AppealProcess.objects(violation_ticket_id__in=org_violation_ids).count()
            AppealProcess.objects(violation_ticket_id__in=org_violation_ids).delete()
            
            logger.info(f"Super Admin {user.email} deleted organization {organization.name} "
                       f"(facilities:{facility_count}, zones:{zone_count}, sensors:{sensor_count}, "
                       f"violations:{violation_count}, appeals:{appeal_count})")
            
            # Now delete the organization
            org_name = organization.name
            organization.delete()
            
            logger.info(f"Super Admin {user.email} deleted organization {org_name}")
            
            return Response({
                'success': True,
                'message': 'Organization deleted successfully'
            }, status=status.HTTP_200_OK)
            
    except DoesNotExist:
        return Response({
            'success': False,
            'message': 'Organization not found'
        }, status=status.HTTP_404_NOT_FOUND)
        
    except Exception as e:
        logger.error(f"Manage organization error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Failed to manage organization',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def get_my_organization(request):
    """
    Get/update the authenticated user's organization (Facility Owner only).
    Allows owners to manage their own organization details.
    """
    user = request.user
    
    if not user.has_role('facility_owner'):
        return Response({
            'success': False,
            'message': 'Permission denied. Facility Owner access required.'
        }, status=status.HTTP_403_FORBIDDEN)
    
    try:
        organization = Organization.objects.get(id=user.organization_id)
        
        if request.method == 'GET':
            serializer = OrganizationSerializer(organization)
            org_data = serializer.data
            org_data['user_count'] = User.objects(organization_id=organization.id).count()
            
            return Response({
                'success': True,
                'message': 'Organization retrieved successfully',
                'data': org_data
            }, status=status.HTTP_200_OK)
        
        elif request.method == 'PUT':
            # Allow owner to update contact info only (not code or type)
            updatable_fields = ['name', 'email', 'phone', 'address']
            for field in updatable_fields:
                if field in request.data:
                    setattr(organization, field, request.data[field])
            
            organization.updated_at = datetime.utcnow()
            organization.save()
            
            logger.info(f"Facility Owner {user.email} updated their organization {organization.name}")
            
            return Response({
                'success': True,
                'message': 'Organization updated successfully',
                'data': OrganizationSerializer(organization).data
            }, status=status.HTTP_200_OK)
    
    except DoesNotExist:
        return Response({
            'success': False,
            'message': 'Organization not found'
        }, status=status.HTTP_404_NOT_FOUND)
    
    except Exception as e:
        logger.error(f"Get my organization error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Failed to retrieve organization',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    """
    Register a new user.
    """
    serializer = UserRegistrationSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response({
            'success': False,
            'message': 'Validation error',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        user = serializer.save()
        
        # Generate tokens for new user using custom JWT
        tokens = CustomJWTUtils.generate_tokens(user)
        
        # Log user registration
        AuditService.log_action(
            user=user,
            action=AuditActions.USER_CREATED,
            resource=AuditResources.USER,
            resource_id=str(user.id),
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            request_method=request.method,
            request_path=request.path,
            after_state=UserSerializer(user).data,
            severity='MEDIUM'
        )
        
        return Response({
            'success': True,
            'message': 'User registered successfully',
            'data': {
                'user': UserSerializer(user).data,
                'tokens': tokens
            }
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        logger.error(f"Registration error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Registration failed',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_profile(request):
    """
    Get current user profile.
    """
    user = request.user
    serializer = UserSerializer(user)
    
    return Response({
        'success': True,
        'message': 'User profile retrieved',
        'data': serializer.data
    }, status=status.HTTP_200_OK)

@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_user_profile(request):
    """
    Update user profile.
    """
    user = request.user
    serializer = UserSerializer(user, data=request.data, partial=True)
    
    if not serializer.is_valid():
        return Response({
            'success': False,
            'message': 'Validation error',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        # Store before state for audit logging
        before_state = UserSerializer(user).data
        
        # Update user data
        for key, value in serializer.validated_data.items():
            setattr(user, key, value)
        
        user.updated_at = datetime.utcnow()
        user.save()
        
        # Log profile update
        AuditService.log_action(
            user=user,
            action=AuditActions.USER_UPDATED,
            resource=AuditResources.USER,
            resource_id=str(user.id),
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            request_method=request.method,
            request_path=request.path,
            before_state=before_state,
            after_state=UserSerializer(user).data,
            severity='LOW'
        )
        
        return Response({
            'success': True,
            'message': 'Profile updated successfully',
            'data': UserSerializer(user).data
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Profile update error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Profile update failed',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def change_password(request):
    """
    Change user password.
    """
    serializer = PasswordChangeSerializer(data=request.data, context={'request': request})
    
    if not serializer.is_valid():
        return Response({
            'success': False,
            'message': 'Validation error',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        user = serializer.save()
        
        # Log password change
        AuditService.log_action(
            user=user,
            action=AuditActions.PASSWORD_CHANGED,
            resource=AuditResources.USER,
            resource_id=str(user.id),
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            request_method=request.method,
            request_path=request.path,
            severity='MEDIUM'
        )
        
        return Response({
            'success': True,
            'message': 'Password changed successfully'
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Password change error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Password change failed',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_user(request):
    """
    Logout user by blacklisting refresh token.
    """
    try:
        user = request.user
        refresh_token = request.data.get('refresh_token')
        if refresh_token:
            # Deactivate session (no token blacklisting needed with custom JWT)
            try:
                session = UserSession.objects.get(session_key=refresh_token, is_active=True)
                session.is_active = False
                session.save()
                
                # Log logout
                AuditService.log_action(
                    user=user,
                    action=AuditActions.LOGOUT,
                    resource=AuditResources.USER,
                    resource_id=str(user.id),
                    ip_address=get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', ''),
                    request_method=request.method,
                    request_path=request.path,
                    before_state={'session_active': True},
                    after_state={'session_active': False},
                    severity='LOW'
                )
            except DoesNotExist:
                pass
        
        return Response({
            'success': True,
            'message': 'Logged out successfully'
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Logout error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Logout failed',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_organization_users(request):
    """
    Get users in the same organization (for managers/admins).
    """
    user = request.user
    
    # Check if user can view organization users
    if not user.has_any_role(['epa_authority', 'facility_owner', 'facility_manager']):
        return Response({
            'success': False,
            'message': 'Permission denied'
        }, status=status.HTTP_403_FORBIDDEN)
    
    try:
        # Get users in same organization
        users = User.objects(
            organization_id=user.organization_id,
            is_active=True
        ).exclude('password')  # Exclude password field
        
        serializer = SuperAdminUserSerializer(users, many=True)
        
        return Response({
            'success': True,
            'message': 'Organization users retrieved',
            'data': serializer.data
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Organization users error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Failed to retrieve users',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_sessions(request):
    """
    Get active sessions for current user.
    """
    user = request.user
    
    try:
        sessions = UserSession.objects(
            user_id=str(user.id),
            is_active=True,
            expires_at__gt=datetime.utcnow()
        ).order_by('-last_activity')
        
        sessions_data = []
        for session in sessions:
            sessions_data.append({
                'id': str(session.id),
                'ip_address': session.ip_address,
                'user_agent': session.user_agent,
                'device_info': session.device_info,
                'created_at': session.created_at.isoformat(),
                'last_activity': session.last_activity.isoformat(),
                'expires_at': session.expires_at.isoformat()
            })
        
        return Response({
            'success': True,
            'message': 'User sessions retrieved',
            'data': sessions_data
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"User sessions error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Failed to retrieve sessions',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# ================= SUPER ADMIN ENDPOINTS =================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_all_users(request):
    """
    Get all users (Super Admin only).
    """
    user = request.user
    
    # Check if user is super admin
    if not user.has_role('super_admin'):
        return Response({
            'success': False,
            'message': 'Permission denied. Super Admin access required.'
        }, status=status.HTTP_403_FORBIDDEN)
    
    try:
        # Get pagination parameters
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        search = request.GET.get('search', '')
        role = request.GET.get('role', '')
        organization_id = request.GET.get('organization_id', '')
        
        # Build query
        query = {}
        if search:
            query['$or'] = [
                {'email__icontains': search},
                {'first_name__icontains': search},
                {'last_name__icontains': search}
            ]
        if role:
            query['role'] = role
        if organization_id:
            query['organization_id'] = organization_id
        
        # Get total count
        total_users = User.objects(**query).count() if query else User.objects.count()
        
        # Get paginated users
        skip = (page - 1) * page_size
        users = User.objects(**query).exclude('password').skip(skip).limit(page_size)
        
        serializer = UserSerializer(users, many=True)
        
        return Response({
            'status': 'success',
            'message': 'Users retrieved successfully',
            'results': serializer.data,
            'pagination': {
                'total': total_users,
                'page': page,
                'page_size': page_size,
                'total_pages': (total_users + page_size - 1) // page_size
            }
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Get all users error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Failed to retrieve users',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_user(request):
    """
    Create a new user (Super Admin only).
    """
    user = request.user
    
    # Check if user is super admin
    if not user.has_role('super_admin'):
        return Response({
            'success': False,
            'message': 'Permission denied. Super Admin access required.'
        }, status=status.HTTP_403_FORBIDDEN)
    
    try:
        # Validate required fields
        email = request.data.get('email')
        password = request.data.get('password')
        role = request.data.get('role', 'facility_manager')
        organization_id = request.data.get('organization_id')
        
        if not email or not password:
            return Response({
                'success': False,
                'message': 'Email and password are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Validate role
        valid_roles = [choice[0] for choice in User.ROLE_CHOICES]
        if role not in valid_roles:
            return Response({
                'success': False,
                'message': f'Invalid role. Valid roles: {valid_roles}'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if organization exists (required for facility roles only)
        if role in ['facility_owner', 'facility_manager']:
            if not organization_id:
                return Response({
                    'success': False,
                    'message': 'Organization is required for facility roles'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            try:
                organization = Organization.objects.get(id=organization_id)
            except DoesNotExist:
                return Response({
                    'success': False,
                    'message': 'Organization not found'
                }, status=status.HTTP_404_NOT_FOUND)
        else:
            # Regulatory roles (epa_authority, enforcement_officer) don't need organization
            organization = None
        
        # Check if email already exists
        if User.objects(email=email).first():
            return Response({
                'success': False,
                'message': 'Email already exists'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Create user
        new_user = User(
            email=email,
            password=make_password(password),
            first_name=request.data.get('first_name', ''),
            last_name=request.data.get('last_name', ''),
            phone=request.data.get('phone', ''),
            role=role,
            organization_id=str(organization.id) if organization else None,
            organization_name=organization.name if organization else None,
            is_active=request.data.get('is_active', True),
            metadata=request.data.get('metadata', {})
        )
        new_user.save()
        
        # Log user creation
        logger.info(f"Super Admin {user.email} created user {new_user.email} with role {role}")
        
        return Response({
            'success': True,
            'message': 'User created successfully',
            'data': UserSerializer(new_user).data
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        logger.error(f"Create user error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Failed to create user',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def manage_user(request, user_id):
    """
    Get, update, or delete a specific user (Super Admin only).
    """
    user = request.user
    
    # Check if user is super admin
    if not user.has_role('super_admin'):
        return Response({
            'success': False,
            'message': 'Permission denied. Super Admin access required.'
        }, status=status.HTTP_403_FORBIDDEN)
    
    try:
        target_user = User.objects.get(id=user_id)
        
        if request.method == 'GET':
            # Get user details
            serializer = UserSerializer(target_user)
            return Response({
                'success': True,
                'message': 'User retrieved successfully',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        elif request.method == 'PUT':
            # Update user
            before_state = UserSerializer(target_user).data
            
            # Update fields
            for field in ['first_name', 'last_name', 'phone', 'role', 'is_active']:
                if field in request.data:
                    setattr(target_user, field, request.data[field])
            
            # Update organization if provided
            if 'organization_id' in request.data:
                try:
                    new_org = Organization.objects.get(id=request.data['organization_id'])
                    target_user.organization_id = str(new_org.id)
                    target_user.organization_name = new_org.name
                except DoesNotExist:
                    return Response({
                        'success': False,
                        'message': 'Organization not found'
                    }, status=status.HTTP_404_NOT_FOUND)
            
            target_user.updated_at = datetime.utcnow()
            target_user.save()
            
            # Log user update
            logger.info(f"Super Admin {user.email} updated user {target_user.email}")
            
            return Response({
                'success': True,
                'message': 'User updated successfully',
                'data': UserSerializer(target_user).data
            }, status=status.HTTP_200_OK)
            
        elif request.method == 'DELETE':
            # Hard delete — permanently remove user from database
            user_email = target_user.email
            target_user.delete()
            
            logger.info(f"Super Admin {user.email} deleted user {user_email}")
            
            return Response({
                'success': True,
                'message': 'User deleted successfully'
            }, status=status.HTTP_200_OK)
            
    except DoesNotExist:
        return Response({
            'success': False,
            'message': 'User not found'
        }, status=status.HTTP_404_NOT_FOUND)
        
    except Exception as e:
        logger.error(f"Manage user error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Failed to manage user',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_system_stats(request):
    """
    Get system-wide statistics (Super Admin and EPA Authority).
    """
    user = request.user
    
    # Check if user is super admin or epa authority
    allowed_roles = ['super_admin', 'epa_authority']
    if not any(user.has_role(r) for r in allowed_roles):
        return Response({
            'success': False,
            'message': 'Permission denied. Super Admin or EPA Authority access required.'
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        # Inline imports to grab models from other apps safely
        from telemetry.models import SensorDevice
        from enforcement.models import ViolationTicket
        from .models import User, Organization

        # Calculate actual system statistics
        total_users = User.objects.count()
        total_organizations = Organization.objects.count()
        
        # Count active sensors and open violations
        active_sensors = SensorDevice.objects(is_active=True).count()
        open_violations = ViolationTicket.objects(status='open').count()

        return Response({
            'success': True,
            'message': 'System stats retrieved successfully',
            'data': {
                'total_users': total_users,
                'total_organizations': total_organizations,
                'active_sensors': active_sensors,
                'open_violations': open_violations
            }
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Get system stats error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Failed to retrieve system stats',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ================= FACILITY MANAGER ENDPOINTS =================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_facility_managers(request):
    """
    Get all facility managers in the owner's organization (Facility Owner only).
    """
    user = request.user
    
    if not user.has_role('facility_owner'):
        return Response({
            'success': False,
            'message': 'Permission denied. Facility Owner access required.'
        }, status=status.HTTP_403_FORBIDDEN)
    
    try:
        managers = User.objects(
            organization_id=user.organization_id,
            role='facility_manager',
            is_active=True
        ).exclude('password')
        
        serializer = SuperAdminUserSerializer(managers, many=True)
        
        return Response({
            'success': True,
            'message': 'Facility managers retrieved successfully',
            'data': serializer.data
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Get facility managers error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Failed to retrieve facility managers',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def invite_facility_manager(request):
    """
    Invite a facility manager (Facility Owner only).
    Creates a new user with facility_manager role in the owner's organization.
    """
    user = request.user
    
    if not user.has_role('facility_owner'):
        return Response({
            'success': False,
            'message': 'Permission denied. Facility Owner access required.'
        }, status=status.HTTP_403_FORBIDDEN)
    
    try:
        email = request.data.get('email')
        first_name = request.data.get('first_name', '')
        last_name = request.data.get('last_name', '')
        phone = request.data.get('phone', '')
        password = request.data.get('password', 'Manager@123')
        
        if not email:
            return Response({
                'success': False,
                'message': 'Email is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if email already exists
        if User.objects(email=email).first():
            return Response({
                'success': False,
                'message': 'A user with this email already exists'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Get organization
        try:
            organization = Organization.objects.get(id=user.organization_id)
        except DoesNotExist:
            return Response({
                'success': False,
                'message': 'Organization not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Create manager user
        manager = User(
            email=email,
            password=make_password(password),
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            role='facility_manager',
            organization_id=str(organization.id),
            organization_name=organization.name,
            is_active=True
        )
        manager.save()
        
        # Log manager creation
        AuditService.log_action(
            user=user,
            action=AuditActions.USER_CREATED,
            resource=AuditResources.USER,
            resource_id=str(manager.id),
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            request_method=request.method,
            request_path=request.path,
            after_state={'email': manager.email, 'role': 'facility_manager'},
            severity='MEDIUM'
        )
        
        logger.info(f"Facility Owner {user.email} invited manager {manager.email}")
        
        return Response({
            'success': True,
            'message': 'Facility manager invited successfully',
            'data': {
                'id': str(manager.id),
                'email': manager.email,
                'first_name': manager.first_name,
                'last_name': manager.last_name,
                'role': manager.role,
                'organization_name': manager.organization_name,
                'temporary_password': password
            }
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        logger.error(f"Invite manager error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Failed to invite facility manager',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def manage_facility_manager(request, manager_id):
    """
    Update or deactivate a facility manager (Facility Owner only).
    """
    user = request.user
    
    if not user.has_role('facility_owner'):
        return Response({
            'success': False,
            'message': 'Permission denied. Facility Owner access required.'
        }, status=status.HTTP_403_FORBIDDEN)
    
    try:
        manager = User.objects.get(id=manager_id, role='facility_manager', organization_id=user.organization_id)
        
        if request.method == 'PUT':
            for field in ['first_name', 'last_name', 'phone', 'is_active']:
                if field in request.data:
                    setattr(manager, field, request.data[field])
            
            manager.updated_at = datetime.utcnow()
            manager.save()
            
            return Response({
                'success': True,
                'message': 'Facility manager updated successfully',
                'data': SuperAdminUserSerializer(manager).data
            }, status=status.HTTP_200_OK)
            
        elif request.method == 'DELETE':
            manager.is_active = False
            manager.updated_at = datetime.utcnow()
            manager.save()
            
            return Response({
                'success': True,
                'message': 'Facility manager deactivated successfully'
            }, status=status.HTTP_200_OK)
            
    except DoesNotExist:
        return Response({
            'success': False,
            'message': 'Facility manager not found'
        }, status=status.HTTP_404_NOT_FOUND)
        
    except Exception as e:
        logger.error(f"Manage facility manager error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Failed to manage facility manager',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)