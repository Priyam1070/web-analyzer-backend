import random
import string
from typing import Optional
import redis
from app.core.config import settings

# Redis client for OTP storage
redis_client = redis.from_url(settings.redis_url)

def generate_otp(length: int = 6) -> str:
    """Generate random OTP"""
    return ''.join(random.choices(string.digits, k=length))

def store_otp(email: str, otp: str, purpose: str, expire_minutes: int = 10) -> bool:
    """Store OTP in Redis with expiration"""
    try:
        key = f"otp:{purpose}:{email}"
        redis_client.setex(key, expire_minutes * 60, otp)
        return True
    except Exception:
        return False

def verify_otp(email: str, otp: str, purpose: str) -> bool:
    """Verify OTP from Redis"""
    try:
        key = f"otp:{purpose}:{email}"
        stored_otp = redis_client.get(key)
        if stored_otp and stored_otp.decode() == otp:
            redis_client.delete(key)  # Delete after successful verification
            return True
        return False
    except Exception:
        return False

def delete_otp(email: str, purpose: str) -> bool:
    """Delete OTP from Redis"""
    try:
        key = f"otp:{purpose}:{email}"
        redis_client.delete(key)
        return True
    except Exception:
        return False