from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.api.v1.modules.auth.models import User
from app.api.v1.modules.dashboard.schemas import UserUpdate, PasswordResetConfirm
from app.core.security import get_password_hash, verify_token
from app.utils.otp import generate_otp, store_otp, verify_otp
from app.services.email_service import EmailService
from datetime import datetime, timedelta
import secrets


class UserService:
    
    @staticmethod
    def get_user_by_email(db: Session, email: str) -> User:
        """Get user by email"""
        return db.query(User).filter(User.email == email).first()
    
    @staticmethod
    def get_user_by_id(db: Session, user_id: int) -> User:
        """Get user by ID"""
        return db.query(User).filter(User.id == user_id).first()
    
    @staticmethod
    def update_user_profile(db: Session, user_id: int, user_data: UserUpdate) -> User:
        """Update user profile"""
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Check if username is being changed and if it's already taken
        if user_data.username and user_data.username != user.username:
            existing_user = db.query(User).filter(User.username == user_data.username).first()
            if existing_user:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Username already taken"
                )
        
        # Update fields
        if user_data.username:
            user.username = user_data.username
        if user_data.full_name:
            user.full_name = user_data.full_name
        
        db.commit()
        db.refresh(user)
        return user
    
    @staticmethod
    def verify_email(db: Session, email: str, otp: str) -> bool:
        """Verify user email with OTP"""
        user = db.query(User).filter(User.email == email).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        if user.is_verified:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already verified"
            )
        
        # Verify OTP
        if not verify_otp(email, otp, "verification"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired OTP"
            )
        
        # Mark user as verified
        user.is_verified = True
        user.verification_token = None
        user.verification_token_expires = None
        
        db.commit()
        return True
    
    @staticmethod
    def resend_verification_email(db: Session, email: str) -> bool:
        """Resend verification email"""
        user = db.query(User).filter(User.email == email).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        if user.is_verified:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already verified"
            )
        
        # Generate and send new OTP
        otp = generate_otp()
        if store_otp(email, otp, "verification"):
            EmailService.send_otp_email(email, otp, "verification")
            return True
        
        return False
    
    @staticmethod
    def request_password_reset(db: Session, email: str) -> bool:
        """Request password reset"""
        user = db.query(User).filter(User.email == email).first()
        if not user:
            # Don't reveal if user exists or not for security
            return True
        
        # Generate reset token
        reset_token = secrets.token_urlsafe(32)
        user.reset_token = reset_token
        user.reset_token_expires = datetime.utcnow() + timedelta(hours=1)
        
        # Generate and send OTP
        otp = generate_otp()
        if store_otp(email, otp, "password_reset"):
            EmailService.send_otp_email(email, otp, "password_reset")
            db.commit()
            return True
        
        return False
    
    @staticmethod
    def reset_password(db: Session, email: str, otp: str, new_password: str) -> bool:
        """Reset password with OTP verification"""
        user = db.query(User).filter(User.email == email).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Verify OTP
        if not verify_otp(email, otp, "password_reset"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired OTP"
            )
        
        # Update password
        user.hashed_password = get_password_hash(new_password)
        user.reset_token = None
        user.reset_token_expires = None
        
        db.commit()
        return True 