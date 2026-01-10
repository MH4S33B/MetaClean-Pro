"""
MetaClean Pro - Security Utilities

Core security functions for authentication, encryption, and validation.

Functions:
- Password hashing and verification
- Token generation and validation
- Rate limiting
- Input sanitization
- Secure random generation

Note: This is a simplified security implementation for demo purposes.
For production, use industry-standard libraries like passlib, python-jose, etc.
"""

import secrets
import hashlib
import hmac
import time
from datetime import datetime, timedelta
from typing import Optional, Dict
from collections import defaultdict
from pathlib import Path
try:
    from passlib.context import CryptContext
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
except ImportError:
    pwd_context = None

from config import settings
from .logger import get_logger

logger = get_logger(__name__)


# ============================================================================
# PASSWORD HASHING
# ============================================================================

def hash_password(password: str, salt: Optional[str] = None) -> str:
    """
    Hash password using SHA-256 with salt. Bcrypt support available if properly configured.
    
    Args:
        password: Plain text password
        salt: Optional salt (generated if not provided)
    
    Returns:
        Hashed password (format: salt$sha256_hash)
    """
    # Fallback to SHA-256 with salt
    if salt is None:
        salt = secrets.token_hex(16)
    
    # Combine salt and password
    salted = f"{salt}{password}{settings.SECRET_KEY}"
    
    # Hash using SHA-256
    hashed = hashlib.sha256(salted.encode()).hexdigest()
    
    return f"{salt}${hashed}"


def verify_password(password: str, hashed_password: str) -> bool:
    """
    Verify password against hashed version (supports bcrypt and SHA-256).
    
    Args:
        password: Plain text password to verify
        hashed_password: Stored hashed password (format: bcrypt hash or salt$hash)
    
    Returns:
        True if password matches
    """
    try:
        # Check if bcrypt is available and the hash looks like bcrypt
        if pwd_context is not None and hashed_password.startswith('$2b$'):
            return pwd_context.verify(password, hashed_password)
        
        # Handle SHA-256 format (salt$hash)
        parts = hashed_password.split('$')
        if len(parts) != 2:
            return False
        
        salt, stored_hash = parts
        
        # Hash the provided password with the stored salt
        test_hash = hash_password(password, salt).split('$')[1]
        
        # Use constant-time comparison to prevent timing attacks
        return hmac.compare_digest(test_hash, stored_hash)
        
    except Exception as e:
        logger.error(f"Password verification error: {e}")
        return False


# ============================================================================
# TOKEN GENERATION
# ============================================================================

def generate_secure_token(length: int = 32) -> str:
    """
    Generate cryptographically secure random token.
    
    Args:
        length: Number of random bytes (will be hex encoded, so final length is 2x)
    
    Returns:
        Secure random token string
    """
    return secrets.token_urlsafe(length)


def generate_api_key() -> str:
    """
    Generate API key with prefix.
    
    Returns:
        API key in format: mcp_xxxxxxxxxxxxxxxxxxxxx
    """
    random_part = secrets.token_hex(20)
    return f"mcp_{random_part}"


def create_session_token(user_id: str, expires_hours: int = None) -> Dict:
    """
    Create session token with expiration.
    
    Args:
        user_id: User identifier
        expires_hours: Token expiration in hours
    
    Returns:
        Dictionary with token and expiration info
    """
    if expires_hours is None:
        expires_hours = settings.TOKEN_EXPIRE_HOURS
    
    token = generate_secure_token()
    expires_at = datetime.utcnow() + timedelta(hours=expires_hours)
    
    return {
        "token": token,
        "user_id": user_id,
        "created_at": datetime.utcnow().isoformat(),
        "expires_at": expires_at.isoformat(),
        "expires_in_seconds": expires_hours * 3600
    }


def validate_token_expiry(expires_at: str) -> bool:
    """
    Check if token has expired.
    
    Args:
        expires_at: ISO format datetime string
    
    Returns:
        True if token is still valid
    """
    try:
        expiry = datetime.fromisoformat(expires_at)
        return datetime.utcnow() < expiry
    except:
        return False


# ============================================================================
# RATE LIMITING
# ============================================================================

class RateLimiter:
    """
    Simple in-memory rate limiter.
    
    For production, use Redis-based rate limiting.
    """
    
    def __init__(self):
        self._requests = defaultdict(list)
        self._blocked = {}
    
    def is_allowed(
        self,
        identifier: str,
        max_requests: int = None,
        window_seconds: int = None
    ) -> bool:
        """
        Check if request is allowed based on rate limits.
        
        Args:
            identifier: IP address or user ID
            max_requests: Maximum requests allowed in window
            window_seconds: Time window in seconds
        
        Returns:
            True if request is allowed
        """
        if not settings.RATE_LIMIT_ENABLED:
            return True
        
        if max_requests is None:
            max_requests = settings.RATE_LIMIT_REQUESTS
        
        if window_seconds is None:
            window_seconds = settings.RATE_LIMIT_WINDOW
        
        current_time = time.time()
        
        # Check if blocked
        if identifier in self._blocked:
            block_until = self._blocked[identifier]
            if current_time < block_until:
                logger.warning(f"🚫 Rate limit: {identifier} is blocked")
                return False
            else:
                # Unblock
                del self._blocked[identifier]
        
        # Get recent requests
        requests = self._requests[identifier]
        
        # Remove old requests outside window
        cutoff_time = current_time - window_seconds
        requests = [req_time for req_time in requests if req_time > cutoff_time]
        self._requests[identifier] = requests
        
        # Check if limit exceeded
        if len(requests) >= max_requests:
            # Block for window duration
            self._blocked[identifier] = current_time + window_seconds
            logger.warning(
                f"🚫 Rate limit exceeded: {identifier} "
                f"({len(requests)} requests in {window_seconds}s)"
            )
            return False
        
        # Add current request
        requests.append(current_time)
        
        return True
    
    def reset(self, identifier: str):
        """Reset rate limit for identifier."""
        if identifier in self._requests:
            del self._requests[identifier]
        if identifier in self._blocked:
            del self._blocked[identifier]
    
    def get_remaining(self, identifier: str) -> int:
        """Get remaining requests for identifier."""
        if not settings.RATE_LIMIT_ENABLED:
            return settings.RATE_LIMIT_REQUESTS
        
        current_time = time.time()
        cutoff_time = current_time - settings.RATE_LIMIT_WINDOW
        
        requests = self._requests.get(identifier, [])
        recent_requests = [r for r in requests if r > cutoff_time]
        
        return max(0, settings.RATE_LIMIT_REQUESTS - len(recent_requests))


# Global rate limiter instance
rate_limiter = RateLimiter()


# ============================================================================
# INPUT SANITIZATION
# ============================================================================

def sanitize_string(input_string: str, max_length: int = 200) -> str:
    """
    Sanitize string input to prevent injection attacks.
    
    Args:
        input_string: String to sanitize
        max_length: Maximum allowed length
    
    Returns:
        Sanitized string
    """
    if not input_string:
        return ""
    
    # Truncate to max length
    sanitized = input_string[:max_length]
    
    # Remove control characters
    sanitized = ''.join(char for char in sanitized if ord(char) >= 32 or char in '\n\t')
    
    # Remove null bytes
    sanitized = sanitized.replace('\x00', '')
    
    return sanitized.strip()


def sanitize_path(path_string: str) -> str:
    """
    Sanitize file path to prevent path traversal.
    
    Args:
        path_string: Path string to sanitize
    
    Returns:
        Sanitized path string
    """
    # Remove dangerous sequences
    dangerous = ['..', '~', '$', '`', '|', ';', '&', '<', '>', '\n', '\r', '\0']
    
    sanitized = path_string
    for danger in dangerous:
        sanitized = sanitized.replace(danger, '')
    
    # Additional security: normalize path and ensure it's safe
    try:
        # Create a path from the sanitized string
        path_obj = Path(sanitized)
        
        # Convert to string and normalize
        normalized = path_obj.as_posix()
        
        # Ensure the path doesn't try to escape the base directory
        # by checking for any remaining path traversal attempts
        if '..' in normalized or normalized.startswith('/'):
            return ""  # Invalid path
        
        return normalized
    except (ValueError, RuntimeError, OSError):
        # If any error occurs during path processing, return empty string
        return ""


def validate_email(email: str) -> bool:
    """
    Basic email validation.
    
    Args:
        email: Email address to validate
    
    Returns:
        True if email format is valid
    """
    import re
    
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_username(username: str) -> bool:
    """
    Validate username format.
    
    Args:
        username: Username to validate
    
    Returns:
        True if username is valid
    """
    import re
    
    # 3-20 characters, alphanumeric plus underscore and hyphen
    pattern = r'^[a-zA-Z0-9_-]{3,20}$'
    return bool(re.match(pattern, username))


# ============================================================================
# SECURE RANDOM GENERATION
# ============================================================================

def generate_random_string(length: int = 16, charset: str = None) -> str:
    """
    Generate random string from character set.
    
    Args:
        length: Length of string
        charset: Character set to use (default: alphanumeric)
    
    Returns:
        Random string
    """
    if charset is None:
        charset = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    
    return ''.join(secrets.choice(charset) for _ in range(length))


def generate_otp(length: int = 6) -> str:
    """
    Generate numeric OTP (One-Time Password).
    
    Args:
        length: Number of digits
    
    Returns:
        Numeric OTP string
    """
    return ''.join(secrets.choice('0123456789') for _ in range(length))


# ============================================================================
# CRYPTOGRAPHIC UTILITIES
# ============================================================================

def constant_time_compare(a: str, b: str) -> bool:
    """
    Compare two strings in constant time to prevent timing attacks.
    
    Args:
        a: First string
        b: Second string
    
    Returns:
        True if strings match
    """
    return hmac.compare_digest(a.encode(), b.encode())


def sign_data(data: str) -> str:
    """
    Create HMAC signature for data.
    
    Args:
        data: Data to sign
    
    Returns:
        HMAC signature (hex)
    """
    h = hmac.new(
        settings.SECRET_KEY.encode(),
        data.encode(),
        hashlib.sha256
    )
    return h.hexdigest()


def verify_signature(data: str, signature: str) -> bool:
    """
    Verify HMAC signature.
    
    Args:
        data: Original data
        signature: Signature to verify
    
    Returns:
        True if signature is valid
    """
    expected = sign_data(data)
    return constant_time_compare(expected, signature)


# ============================================================================
# SECURITY HEADERS
# ============================================================================

def get_security_headers() -> Dict[str, str]:
    """
    Get recommended security headers.
    
    Returns:
        Dictionary of security headers
    """
    return {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "X-XSS-Protection": "1; mode=block",
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
        "Content-Security-Policy": (
            "default-src 'self' https:; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' blob: https://cdn.tailwindcss.com https://cdnjs.cloudflare.com; "
            "style-src 'self' 'unsafe-inline' blob: https://cdnjs.cloudflare.com https://fonts.googleapis.com; "
            "img-src 'self' data: blob: https: https://api.dicebear.com; "
            "font-src 'self' data: https://cdnjs.cloudflare.com https://fonts.gstatic.com; "
            "connect-src 'self' http://127.0.0.1:8000 http://localhost:8000 http://localhost:5173 http://127.0.0.1:5173; "
            "frame-ancestors 'none';"
        ),
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "geolocation=(), microphone=(), camera=()"
    }


# ============================================================================
# AUDIT LOGGING
# ============================================================================

async def log_security_event(
    event_type: str,
    user_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    details: Optional[Dict] = None
):
    """
    Log security-related event for audit trail.
    
    Args:
        event_type: Type of security event
        user_id: User identifier (if applicable)
        ip_address: IP address of request
        details: Additional event details
    """
    if not settings.AUDIT_ENABLED:
        return
    
    try:
        event = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type,
            "user_id": user_id,
            "ip_address": ip_address,
            "details": details or {}
        }
        
        # Log to file
        audit_file = settings.LOGS_DIR / "security_audit.log"
        
        import aiofiles
        import json
        
        async with aiofiles.open(audit_file, 'a') as f:
            await f.write(json.dumps(event) + '\n')
        
        # Also log to standard logger
        logger.info(f"🔐 Security Event: {event_type} - User: {user_id} - IP: {ip_address}")
        
    except Exception as e:
        logger.error(f"Failed to log security event: {e}")


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    # Password functions
    "hash_password",
    "verify_password",
    
    # Token functions
    "generate_secure_token",
    "generate_api_key",
    "create_session_token",
    "validate_token_expiry",
    
    # Rate limiting
    "RateLimiter",
    "rate_limiter",
    
    # Sanitization
    "sanitize_string",
    "sanitize_path",
    "validate_email",
    "validate_username",
    
    # Random generation
    "generate_random_string",
    "generate_otp",
    
    # Cryptographic utilities
    "constant_time_compare",
    "sign_data",
    "verify_signature",
    
    # Security headers
    "get_security_headers",
    
    # Audit logging
    "log_security_event"
]