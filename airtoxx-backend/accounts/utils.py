"""
Account utility functions
Common utilities for authentication and permission checking
"""

import jwt
from django.conf import settings
from django.http import JsonResponse
from functools import wraps
from datetime import datetime

from .models import User


def jwt_required(func):
    """
    Decorator to require JWT authentication
    """
    @wraps(func)
    def wrapper(request, *args, **kwargs):
        try:
            # Get token from header
            auth_header = request.headers.get('Authorization')
            if not auth_header or not auth_header.startswith('Bearer '):
                return JsonResponse({'error': 'No token provided'}, status=401)
            
            token = auth_header.split(' ')[1]
            
            # Decode token
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
            
            # Get user
            user_id = payload.get('user_id')
            if not user_id:
                return JsonResponse({'error': 'Invalid token'}, status=401)
            
            try:
                user = User.objects.get(id=user_id, is_active=True)
                request.user = user
                return func(request, *args, **kwargs)
            except User.DoesNotExist:
                return JsonResponse({'error': 'User not found'}, status=401)
                
        except jwt.ExpiredSignatureError:
            return JsonResponse({'error': 'Token has expired'}, status=401)
        except jwt.InvalidTokenError:
            return JsonResponse({'error': 'Invalid token'}, status=401)
        except Exception as e:
            return JsonResponse({'error': f'Authentication error: {str(e)}'}, status=401)
    
    return wrapper


def get_user_from_token(request):
    """
    Get user from JWT token in request
    """
    try:
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return None
        
        token = auth_header.split(' ')[1]
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
        
        user_id = payload.get('user_id')
        if not user_id:
            return None
        
        return User.objects.get(id=user_id, is_active=True)
    except:
        return None


def check_permission(user, required_roles):
    """
    Check if user has required roles
    
    Args:
        user: User object
        required_roles: List of required roles or single role string
    
    Returns:
        Boolean indicating if user has permission
    """
    if not user or not user.is_active:
        return False
    
    if isinstance(required_roles, str):
        required_roles = [required_roles]
    
    return user.role in required_roles


def get_client_ip(request):
    """
    Get client IP address from request
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip