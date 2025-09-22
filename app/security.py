"""
Security configuration and utilities
"""
from fastapi import HTTPException, status
from fastapi.security import HTTPBearer
from typing import List, Optional
import re

# Security headers middleware
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "SAMEORIGIN",
    "X-XSS-Protection": "1; mode=block",
    "Content-Security-Policy": "default-src 'self' 'unsafe-inline' 'unsafe-eval' data:",
}

# CORS configuration
ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
]

# Input validation patterns
EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
USERNAME_PATTERN = re.compile(r'^[a-zA-Z0-9_]{3,20}$')

def validate_email(email: str) -> bool:
    """Validate email format"""
    return bool(EMAIL_PATTERN.match(email))

def validate_username(username: str) -> bool:
    """Validate username format"""
    return bool(USERNAME_PATTERN.match(username))

def sanitize_input(input_str: str, max_length: int = 255) -> str:
    """Sanitize user input"""
    if not input_str:
        return ""
    
    # Remove potential XSS characters
    sanitized = re.sub(r'[<>"\']', '', input_str.strip())
    
    # Limit length
    return sanitized[:max_length]

class SecurityHTTPBearer(HTTPBearer):
    """Enhanced HTTP Bearer with additional security checks"""
    
    def __init__(self, auto_error: bool = True):
        super().__init__(auto_error=auto_error)
    
    async def __call__(self, request):
        credentials = await super().__call__(request)
        if credentials and not self._is_valid_token_format(credentials.credentials):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token format"
            )
        return credentials
    
    def _is_valid_token_format(self, token: str) -> bool:
        """Basic token format validation"""
        return len(token) > 10 and '.' in token