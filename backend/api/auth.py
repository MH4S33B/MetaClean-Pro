"""
MetaClean Pro - Authentication API

Simple token-based authentication system (optional feature).

Endpoints:
- POST /auth/login - Authenticate and get token
- POST /auth/logout - Invalidate token
- GET /auth/verify - Verify token validity
- GET /auth/status - Check authentication status

Security:
- Simple token-based auth (not production-grade)
- File-based session storage
- Configurable token expiration
- Basic rate limiting

Note: This is a simplified auth system for demo purposes.
For production, use proper OAuth2/JWT with database storage.
"""

import os
import json
import secrets
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict

from fastapi import APIRouter, HTTPException, status, Header, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import aiofiles

from config import settings
from utils.logger import get_logger
from utils.security import verify_password, hash_password

logger = get_logger(__name__)
router = APIRouter()
security = HTTPBearer(auto_error=False)


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class LoginRequest(BaseModel):
    """Login request model."""
    username: str
    password: str


class TokenResponse(BaseModel):
    """Token response model."""
    success: bool
    token: str
    expires_at: str
    message: str


class StatusResponse(BaseModel):
    """Authentication status response."""
    authenticated: bool
    username: Optional[str] = None
    expires_at: Optional[str] = None


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

# Note: This function is now imported from utils.security
# Keeping this comment for reference purposes only
# def hash_password(password: str) -> str:
#     """
#     Hash password using SHA-256.
#     
#     Note: This is simplified for demo. Use bcrypt/argon2 in production.
#     
#     Args:
#         password: Plain text password
#     
#     Returns:
#         Hashed password
#     """
#     return hashlib.sha256(password.encode()).hexdigest()


def generate_token() -> str:
    """
    Generate a secure random token.
    
    Returns:
        Random token string
    """
    return secrets.token_urlsafe(32)


async def save_session(token: str, username: str) -> Dict:
    """
    Save session to file.
    
    Args:
        token: Authentication token
        username: Username
    
    Returns:
        Session data dictionary
    """
    expires_at = datetime.utcnow() + timedelta(hours=settings.TOKEN_EXPIRE_HOURS)
    
    session_data = {
        "token": token,
        "username": username,
        "created_at": datetime.utcnow().isoformat(),
        "expires_at": expires_at.isoformat(),
        "last_activity": datetime.utcnow().isoformat()
    }
    
    session_file = settings.SESSIONS_DIR / f"{token}.json"
    
    try:
        async with aiofiles.open(session_file, 'w') as f:
            await f.write(json.dumps(session_data, indent=2))
        
        logger.info(f"✅ Session created for user: {username}")
        return session_data
        
    except Exception as e:
        logger.error(f"❌ Failed to save session: {e}")
        raise


async def get_session(token: str) -> Optional[Dict]:
    """
    Retrieve session from file.
    
    Args:
        token: Authentication token
    
    Returns:
        Session data or None if not found/expired
    """
    session_file = settings.SESSIONS_DIR / f"{token}.json"
    
    if not session_file.exists():
        return None
    
    try:
        async with aiofiles.open(session_file, 'r') as f:
            content = await f.read()
            session_data = json.loads(content)
        
        # Check if expired
        expires_at = datetime.fromisoformat(session_data["expires_at"])
        if datetime.utcnow() > expires_at:
            logger.info(f"🕒 Session expired: {token[:10]}...")
            await delete_session(token)
            return None
        
        # Update last activity
        session_data["last_activity"] = datetime.utcnow().isoformat()
        async with aiofiles.open(session_file, 'w') as f:
            await f.write(json.dumps(session_data, indent=2))
        
        return session_data
        
    except Exception as e:
        logger.error(f"❌ Failed to read session: {e}")
        return None


async def delete_session(token: str) -> bool:
    """
    Delete session file.
    
    Args:
        token: Authentication token
    
    Returns:
        True if deleted successfully
    """
    session_file = settings.SESSIONS_DIR / f"{token}.json"
    
    try:
        if session_file.exists():
            session_file.unlink()
            logger.info(f"🗑️  Session deleted: {token[:10]}...")
            return True
        return False
    except Exception as e:
        logger.error(f"❌ Failed to delete session: {e}")
        return False


async def verify_credentials(username: str, password: str) -> bool:
    """
    Verify username and password.
    
    Args:
        username: Username
        password: Password
    
    Returns:
        True if credentials are valid
    """
    # Simple check against configured admin credentials
    if username == "admin":
        # For now, comparing plain text with the configured password
        # In a real application, the admin password would be properly hashed and stored
        return password == settings.ADMIN_PASSWORD
    
    return False


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[Dict]:
    """
    Dependency to get current authenticated user.
    
    Args:
        credentials: HTTP Authorization credentials
    
    Returns:
        User session data or None
    """
    if not credentials:
        return None
    
    token = credentials.credentials
    session = await get_session(token)
    
    return session


async def require_auth(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Dict:
    """
    Dependency that requires authentication.
    
    Args:
        credentials: HTTP Authorization credentials
    
    Returns:
        User session data
    
    Raises:
        401: If not authenticated
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "success": False,
                "error": "Authentication required",
                "message": "Please login to access this resource"
            },
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    token = credentials.credentials
    session = await get_session(token)
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "success": False,
                "error": "Invalid or expired token",
                "message": "Please login again"
            },
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    return session


# ============================================================================
# AUTHENTICATION ENDPOINTS
# ============================================================================

@router.post("/login")
async def login(request: LoginRequest):
    """
    Authenticate user and generate access token.
    
    Args:
        request: Login credentials
    
    Returns:
        JSON with authentication token
    
    Raises:
        401: Invalid credentials
        503: Authentication disabled
    """
    try:
        # Check if auth is enabled
        if not settings.ENABLE_AUTH:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "success": False,
                    "error": "Authentication is disabled",
                    "message": "This instance does not require authentication"
                }
            )
        
        logger.info(f"🔐 Login attempt for user: {request.username}")
        
        # Verify credentials
        if not await verify_credentials(request.username, request.password):
            logger.warning(f"❌ Failed login attempt: {request.username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "success": False,
                    "error": "Invalid credentials",
                    "message": "Username or password is incorrect"
                }
            )
        
        # Generate token and create session
        token = generate_token()
        session = await save_session(token, request.username)
        
        logger.info(f"✅ User logged in: {request.username}")
        
        return {
            "success": True,
            "token": token,
            "expires_at": session["expires_at"],
            "message": "Login successful",
            "user": {
                "username": request.username
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Login error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Login failed",
                "message": str(e)
            }
        )


@router.post("/logout")
async def logout(session: Dict = Depends(require_auth)):
    """
    Logout and invalidate token.
    
    Args:
        session: Current user session
    
    Returns:
        JSON confirmation of logout
    """
    try:
        token = session.get("token")
        username = session.get("username")
        
        await delete_session(token)
        
        logger.info(f"👋 User logged out: {username}")
        
        return {
            "success": True,
            "message": "Logout successful"
        }
        
    except Exception as e:
        logger.error(f"❌ Logout error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Logout failed"
            }
        )


@router.get("/verify")
async def verify_token(session: Optional[Dict] = Depends(get_current_user)):
    """
    Verify if token is valid.
    
    Args:
        session: Current user session (optional)
    
    Returns:
        JSON with token validity status
    """
    if session:
        return {
            "valid": True,
            "username": session.get("username"),
            "expires_at": session.get("expires_at")
        }
    else:
        return {
            "valid": False,
            "message": "Token is invalid or expired"
        }


@router.get("/status")
async def get_auth_status(session: Optional[Dict] = Depends(get_current_user)):
    """
    Get current authentication status.
    
    Args:
        session: Current user session (optional)
    
    Returns:
        JSON with authentication status
    """
    if not settings.ENABLE_AUTH:
        return {
            "enabled": False,
            "authenticated": False,
            "message": "Authentication is disabled on this instance"
        }
    
    if session:
        return {
            "enabled": True,
            "authenticated": True,
            "user": {
                "username": session.get("username"),
                "expires_at": session.get("expires_at")
            }
        }
    else:
        return {
            "enabled": True,
            "authenticated": False,
            "message": "Not authenticated"
        }


@router.get("/sessions/active")
async def get_active_sessions(session: Dict = Depends(require_auth)):
    """
    Get list of active sessions (admin only).
    
    Args:
        session: Current user session
    
    Returns:
        JSON with active session list
    """
    try:
        sessions = []
        
        for session_file in settings.SESSIONS_DIR.glob("*.json"):
            try:
                async with aiofiles.open(session_file, 'r') as f:
                    content = await f.read()
                    session_data = json.loads(content)
                
                # Check if expired
                expires_at = datetime.fromisoformat(session_data["expires_at"])
                if datetime.utcnow() <= expires_at:
                    sessions.append({
                        "username": session_data.get("username"),
                        "created_at": session_data.get("created_at"),
                        "expires_at": session_data.get("expires_at"),
                        "last_activity": session_data.get("last_activity")
                    })
                else:
                    # Clean up expired session
                    await delete_session(session_data["token"])
                    
            except Exception as e:
                logger.error(f"Error reading session file {session_file}: {e}")
                continue
        
        return {
            "success": True,
            "count": len(sessions),
            "sessions": sessions
        }
        
    except Exception as e:
        logger.error(f"❌ Error listing sessions: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Failed to list sessions"
            }
        )


@router.post("/sessions/cleanup")
async def cleanup_expired_sessions(session: Dict = Depends(require_auth)):
    """
    Clean up all expired sessions (admin only).
    
    Args:
        session: Current user session
    
    Returns:
        JSON with cleanup statistics
    """
    try:
        deleted_count = 0
        
        for session_file in settings.SESSIONS_DIR.glob("*.json"):
            try:
                async with aiofiles.open(session_file, 'r') as f:
                    content = await f.read()
                    session_data = json.loads(content)
                
                # Check if expired
                expires_at = datetime.fromisoformat(session_data["expires_at"])
                if datetime.utcnow() > expires_at:
                    await delete_session(session_data["token"])
                    deleted_count += 1
                    
            except Exception as e:
                logger.error(f"Error processing session file {session_file}: {e}")
                continue
        
        logger.info(f"🧹 Cleaned up {deleted_count} expired sessions")
        
        return {
            "success": True,
            "message": f"Cleaned up {deleted_count} expired sessions",
            "deleted_count": deleted_count
        }
        
    except Exception as e:
        logger.error(f"❌ Error cleaning up sessions: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Failed to cleanup sessions"
            }
        )


# ============================================================================
# MIDDLEWARE HELPER (for protecting routes)
# ============================================================================

async def optional_auth_dependency(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[Dict]:
    """
    Optional authentication dependency.
    Returns session if authenticated, None otherwise (does not raise error).
    
    Use this for endpoints that work with or without auth.
    """
    if not settings.ENABLE_AUTH:
        return None
    
    if not credentials:
        return None
    
    return await get_session(credentials.credentials)


# Export dependencies for use in other routers
__all__ = [
    "router",
    "require_auth",
    "optional_auth_dependency",
    "get_current_user"
]