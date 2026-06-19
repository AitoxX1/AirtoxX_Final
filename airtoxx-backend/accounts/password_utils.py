"""
Custom password hashing utilities for MongoEngine models.
Replaces Django's built-in auth hashers since we're using MongoDB.
"""
import hashlib
import secrets
import bcrypt

def make_password(password):
    """Hash a password using bcrypt."""
    if not password:
        return None
    
    # Generate salt and hash
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def check_password(password, hashed):
    """Check if a password matches a hash."""
    if not password or not hashed:
        return False
    
    try:
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    except Exception:
        return False

def generate_secure_token():
    """Generate a secure random token."""
    return secrets.token_urlsafe(32)