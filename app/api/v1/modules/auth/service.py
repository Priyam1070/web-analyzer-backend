from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.api.v1.modules.auth.models import User
from app.api.v1.modules.dashboard.schemas import UserCreate, UserLogin
from app.api.v1.modules.auth.schemas import Token
from passlib.context import CryptContext
import jwt
from datetime import datetime, timedelta
import random
import string
import secrets
import smtplib

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=30)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, "your-secret-key", algorithm="HS256")

def create_refresh_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=7)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, "your-secret-key", algorithm="HS256")

def generate_otp() -> str:
    return ''.join(random.choices(string.digits, k=6))

_otp_storage = {}

def store_otp(email: str, otp: str, purpose: str) -> bool:
    try:
        import redis
        r = redis.from_url("redis://localhost:6379")
        key = f"otp:{purpose}:{email}"
        r.setex(key, 600, otp)
        print(f"OTP stored in Redis: {key} = {otp}")
        return True
    except Exception as e:
        print(f"Redis not available: {e}")
        key = f"otp:{purpose}:{email}"
        _otp_storage[key] = otp
        print(f"OTP stored in memory: {key} = {otp}")
        return True

def verify_otp_util(email: str, otp: str, purpose: str) -> bool:
    try:
        import redis
        r = redis.from_url("redis://localhost:6379")
        key = f"otp:{purpose}:{email}"
        stored_otp = r.get(key)
        if stored_otp and stored_otp.decode() == otp:
            r.delete(key)
            print(f"OTP verified from Redis: {otp}")
            return True
        return False
    except Exception as e:
        print(f"Redis not available, checking memory: {e}")
        key = f"otp:{purpose}:{email}"
        stored_otp = _otp_storage.get(key)
        if stored_otp and stored_otp == otp:
            del _otp_storage[key]
            print(f"OTP verified from memory: {otp}")
            return True
        print(f"OTP not found or invalid: {otp} for {email}")
        return False

def send_otp_email_direct(to_email, otp, purpose="verification"):
    try:
        message = f"Subject: Your OTP Code\r\n\r\nYour OTP is: {otp}"
        
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login("xpskool@gmail.com", "nxqu hvxo jbgz qsrc")
        server.sendmail("xpskool@gmail.com", to_email, message)
        server.quit()
        
        print(f"OTP {otp} sent successfully to {to_email}")
        return True
        
    except Exception as e:
        print(f"Email failed: {e}")
        print(f"OTP for testing: {otp}")
        return False

class EmailService:
    @staticmethod
    def send_otp_email(email: str, otp: str, purpose: str):
        return send_otp_email_direct(email, otp, purpose)

class AuthService:
    
    @staticmethod
    def register_user(db: Session, user_data: UserCreate) -> User:
        try:
            print(f"Registration attempt for: {user_data.email}")
            
            existing_user = db.query(User).filter(User.email == user_data.email).first()
            
            if existing_user:
                print(f"User already exists: {user_data.email}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already registered"
                )
        except Exception as e:
            print(f"Registration error: {str(e)}")
            raise e
        
        hashed_password = get_password_hash(user_data.password)
        secret_key = secrets.token_urlsafe(32)
        
        user = User(
            name=user_data.full_name or user_data.username or user_data.email.split('@')[0],
            email=user_data.email,
            mobile=getattr(user_data, 'mobile', None),
            password=hashed_password,
            secret_key=secret_key,
            auth_provider="local",
            status=1
        )
        
        try:
            db.add(user)
            db.commit()
            db.refresh(user)
            print(f"User created successfully: {user.id}")
        except Exception as e:
            print(f"Database error during user creation: {str(e)}")
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database error: {str(e)}"
            )
        
        otp = generate_otp()
        print(f"Generated OTP: {otp} for {user_data.email}")
        
        otp_stored = store_otp(user_data.email, otp, "email_verification")
        print(f"OTP stored: {otp_stored}")
        
        email_sent = EmailService.send_otp_email(user_data.email, otp, "email_verification")
        print(f"Email sent: {email_sent}")
        
        print(f"REGISTRATION SUCCESS - OTP: {otp} for {user_data.email}")
        
        return user
    
    @staticmethod
    def login_user(db: Session, user_data: UserLogin) -> Token:
        user = db.query(User).filter(User.email == user_data.email).first()
        
        if not user or not verify_password(user_data.password, user.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password"
            )
        
        if user.status != 1:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account is deactivated"
            )
        
        access_token = create_access_token(data={"sub": user.email, "user_id": user.id})
        refresh_token = create_refresh_token(data={"sub": user.email, "user_id": user.id})
        
        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer"
        )
    
    @staticmethod
    def verify_otp(db: Session, email: str, otp: str, purpose: str = "email_verification") -> bool:
        print(f"Verifying OTP: {otp} for {email} (purpose: {purpose})")
        
        is_valid = verify_otp_util(email, otp, purpose)
        if not is_valid:
            print(f"OTP verification failed for {email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired OTP"
            )
        
        if purpose == "email_verification":
            user = db.query(User).filter(User.email == email).first()
            if user:
                user.status = 1
                db.commit()
                print(f"User {email} verified and activated")
        
        return True
    
    @staticmethod
    def send_password_reset_otp(db: Session, email: str) -> bool:
        """Send password reset OTP to email"""
        try:
            user = db.query(User).filter(User.email == email).first()
            if not user:
                print(f"User not found for email: {email}")
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Email not found"
                )
            
            otp = generate_otp()
            store_otp(email, otp, "password_reset")
            EmailService.send_otp_email(email, otp, "password_reset")
            
            print(f"Password reset OTP sent: {otp} for {email}")
            return True
        except Exception as e:
            print(f"Error in send_password_reset_otp: {str(e)}")
            raise e
    
    @staticmethod
    def resend_otp(db: Session, email: str) -> bool:
        """Resend OTP"""
        return AuthService.send_password_reset_otp(db, email)
    
    @staticmethod
    def logout_user(db: Session, token: str) -> bool:
        """Logout user"""
        print(f"User logged out")
        return True
    
    @staticmethod
    def change_password(db: Session, email: str, old_password: str, new_password: str) -> bool:
        """Change user password"""
        user = db.query(User).filter(User.email == email).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        if not verify_password(old_password, user.password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Incorrect old password"
            )
        
        user.password = get_password_hash(new_password)
        db.commit()
        return True
    
    @staticmethod
    def refresh_token(db: Session, refresh_token: str) -> Token:
        """Refresh access token"""
        try:
            payload = jwt.decode(refresh_token, "your-secret-key", algorithms=["HS256"])
            email = payload.get("sub")
            user_id = payload.get("user_id")
            
            access_token = create_access_token(data={"sub": email, "user_id": user_id})
            new_refresh_token = create_refresh_token(data={"sub": email, "user_id": user_id})
            
            return Token(
                access_token=access_token,
                refresh_token=new_refresh_token,
                token_type="bearer"
            )
        except:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )