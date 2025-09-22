from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.api.v1.modules.dashboard.schemas import UserCreate, UserLogin, UserResponse
from app.api.v1.modules.auth.schemas import Token, ForgotPasswordRequest, VerifyOTPRequest, ChangePasswordRequest
from app.api.v1.modules.auth.service import AuthService

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    user = AuthService.register_user(db, user_data)
    return user


@router.post("/login", response_model=Token)
def login(user_data: UserLogin, db: Session = Depends(get_db)):
    """Login user and get access token"""
    return AuthService.login_user(db, user_data)


@router.post("/logout")
def logout(authorization: str = Header(None), db: Session = Depends(get_db)):
    """Logout user and invalidate session"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header required"
        )
    
    token = authorization.split(" ")[1]
    AuthService.logout_user(db, token)
    return {"message": "Successfully logged out"}


@router.post("/forgot-password")
def forgot_password(request: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Request password reset (send OTP to email)"""
    AuthService.send_password_reset_otp(db, request.email)
    return {"message": "Password reset OTP sent to email"}


@router.post("/verify-otp")
def verify_otp(request: VerifyOTPRequest, db: Session = Depends(get_db)):
    """Verify OTP sent to email/phone"""
    result = AuthService.verify_otp(db, request.email, request.otp)
    return {"message": "OTP verified successfully", "verified": result}


@router.post("/resend-otp")
def resend_otp(request: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Resend OTP if not received"""
    AuthService.resend_otp(db, request.email)
    return {"message": "OTP resent successfully"}


@router.post("/change-password")
def change_password(request: ChangePasswordRequest, db: Session = Depends(get_db)):
    """Change password when logged in"""
    AuthService.change_password(db, request.email, request.old_password, request.new_password)
    return {"message": "Password changed successfully"}


@router.post("/refresh", response_model=Token)
def refresh_token(refresh_token: str, db: Session = Depends(get_db)):
    """Refresh access token using refresh token"""
    return AuthService.refresh_token(db, refresh_token) 