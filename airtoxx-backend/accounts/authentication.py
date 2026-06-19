"""
Custom JWT Authentication for MongoEngine
Independent implementation that doesn't rely on Django ORM or rest_framework_simplejwt
"""

import jwt
from datetime import datetime, timedelta
from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from mongoengine import DoesNotExist
import logging

from .models import User

logger = logging.getLogger(__name__)


class CustomJWTAuthentication(BaseAuthentication):
    """
    Custom JWT Authentication backend for MongoEngine.
    Works with MongoDB instead of Django ORM.
    """
    
    def authenticate(self, request):
        """
        Authenticate the request and return a two-tuple of (user, token).
        """
        # Get the JWT token from the Authorization header
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        if not auth_header:
            return None
        
        # Check if it's a Bearer token
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            return None
        
        token = parts[1]
        
        try:
            # Decode the JWT token
            payload = jwt.decode(
                token, 
                settings.SECRET_KEY, 
                algorithms=['HS256']
            )
            
            # Get user ID from payload
            user_id = payload.get('user_id')
            if not user_id:
                raise AuthenticationFailed('Invalid token: no user ID')
            
            # Get user from MongoDB
            user = User.objects.get(id=user_id, is_active=True)
            
            # Add role information to the request
            request.user_role = user.role
            request.user_organization = user.organization_id
            
            return (user, token)
            
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed('Token has expired')
        except jwt.InvalidTokenError:
            raise AuthenticationFailed('Invalid token')
        except DoesNotExist:
            raise AuthenticationFailed('User not found')
        except Exception as e:
            logger.error(f"Authentication error: {str(e)}")
            raise AuthenticationFailed(f'Authentication failed: {str(e)}')


class CustomJWTUtils:
    """
    Utility class for JWT token generation and validation
    """
    
    @staticmethod
    def generate_tokens(user):
        """
        Generate access and refresh tokens for a user
        """
        # Access token payload
        access_payload = {
            'user_id': str(user.id),
            'email': user.email,
            'role': user.role,
            'organization_id': user.organization_id,
            'exp': datetime.utcnow() + timedelta(minutes=60),  # 1 hour
            'iat': datetime.utcnow(),
            'token_type': 'access'
        }
        
        # Refresh token payload
        refresh_payload = {
            'user_id': str(user.id),
            'exp': datetime.utcnow() + timedelta(days=7),  # 7 days
            'iat': datetime.utcnow(),
            'token_type': 'refresh'
        }
        
        # Generate tokens
        access_token = jwt.encode(access_payload, settings.SECRET_KEY, algorithm='HS256')
        refresh_token = jwt.encode(refresh_payload, settings.SECRET_KEY, algorithm='HS256')
        
        return {
            'access': access_token,
            'refresh': refresh_token
        }
    
    @staticmethod
    def validate_token(token):
        """
        Validate a JWT token and return the payload
        """
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
            return payload
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed('Token has expired')
        except jwt.InvalidTokenError:
            raise AuthenticationFailed('Invalid token')
    
    @staticmethod
    def get_user_from_token(token):
        """
        Get user from JWT token
        """
        try:
            payload = CustomJWTUtils.validate_token(token)
            user_id = payload.get('user_id')
            if not user_id:
                return None
            
            return User.objects.get(id=user_id, is_active=True)
        except:
            return None


def get_user_by_email(email):
    """
    Helper function to get user by email from MongoDB.
    """
    try:
        return User.objects.get(email=email, is_active=True)
    except DoesNotExist:
        return None

def get_user_by_id(user_id):
    """
    Helper function to get user by ID from MongoDB.
    """
    try:
        return User.objects.get(id=user_id, is_active=True)
    except DoesNotExist:
        return None

def get_users_by_organization(organization_id, role=None):
    """
    Get all users for an organization, optionally filtered by role.
    """
    query = User.objects(organization_id=organization_id, is_active=True)
    if role:
        query = query.filter(role=role)
    return query

def get_organization_users(organization_id):
    """
    Get all users in an organization.
    """
    return User.objects(organization_id=organization_id, is_active=True)

def check_user_permission(user, required_role=None, organization_id=None):
    """
    Check if user has required permissions.
    """
    if not user or not user.is_active:
        return False
    
    if required_role and user.role != required_role:
        return False
    
    if organization_id and user.organization_id != organization_id:
        return False
    
    return True