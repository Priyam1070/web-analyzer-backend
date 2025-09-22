from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.api.v1.modules.dashboard.schemas import UserResponse, UserUpdate, PasswordReset, PasswordResetConfirm
from app.api.v1.modules.dashboard.service import UserService
from app.deps.auth import get_current_active_user, get_current_verified_user
from app.api.v1.modules.auth.models import User

router = APIRouter()


@router.get("/me", response_model=UserResponse)
def get_current_user_profile(current_user: User = Depends(get_current_active_user)):
    """Get current user profile"""
    return current_user


@router.put("/me", response_model=UserResponse)
def update_current_user_profile(
    user_data: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update current user profile"""
    return UserService.update_user_profile(db, current_user.id, user_data)


@router.post("/verify-email")
def verify_email(email: str, otp: str, db: Session = Depends(get_db)):
    """Verify user email with OTP"""
    UserService.verify_email(db, email, otp)
    return {"message": "Email verified successfully"}


@router.post("/resend-verification")
def resend_verification_email(email: str, db: Session = Depends(get_db)):
    """Resend verification email"""
    UserService.resend_verification_email(db, email)
    return {"message": "Verification email sent"}


@router.post("/forgot-password")
def forgot_password(password_reset: PasswordReset, db: Session = Depends(get_db)):
    """Request password reset"""
    UserService.request_password_reset(db, password_reset.email)
    return {"message": "Password reset email sent"}


@router.post("/reset-password")
def reset_password(
    email: str,
    otp: str,
    new_password: str,
    db: Session = Depends(get_db)
):
    """Reset password with OTP verification"""
    UserService.reset_password(db, email, otp, new_password)
    return {"message": "Password reset successfully"} 