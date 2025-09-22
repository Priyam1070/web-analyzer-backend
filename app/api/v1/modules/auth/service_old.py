from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.api.v1.modules.auth.models import User
from app.api.v1.modules.dashboard.schemas import UserCreate, UserLogin
from app.api.v1.modules.auth.schemas import Token
# Temporary inline implementations to fix import errors
from passlib.context import CryptContext
import jwt
from datetime import datetime, timedelta
import random
import string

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

# In-memory OTP storage for testing (replace with Redis in production)
_otp_storage = {}

def store_otp(email: str, otp: str, purpose: str) -> bool:
    try:
        # Try to store in Redis first
        import redis
        r = redis.from_url("redis://localhost:6379")
        key = f"otp:{purpose}:{email}"
        r.setex(key, 600, otp)  # 10 minutes expiry
        print(f"✅ OTP stored in Redis: {key} = {otp}")
        return True
    except Exception as e:
        print(f"⚠️ Redis not available: {e}")
        # Fallback: store in memory
        key = f"otp:{purpose}:{email}"
        _otp_storage[key] = otp
        print(f"📝 OTP stored in memory: {key} = {otp}")
        return True

def verify_otp_util(email: str, otp: str, purpose: str) -> bool:
    try:
        # Try Redis first
        import redis
        r = redis.from_url("redis://localhost:6379")
        key = f"otp:{purpose}:{email}"
        stored_otp = r.get(key)
        if stored_otp and stored_otp.decode() == otp:
            r.delete(key)  # Delete after verification
            print(f"✅ OTP verified from Redis: {otp}")
            return True
        return False
    except Exception as e:
        print(f"⚠️ Redis not available, checking memory: {e}")
        # Fallback: check memory storage
        key = f"otp:{purpose}:{email}"
        stored_otp = _otp_storage.get(key)
        if stored_otp and stored_otp == otp:
            del _otp_storage[key]  # Delete after verification
            print(f"✅ OTP verified from memory: {otp}")
            return True
        print(f"❌ OTP not found or invalid: {otp} for {email}")
        print(f"📋 Available OTPs: {list(_otp_storage.keys())}")
        return False

def send_otp_email_direct(to_email, otp, purpose="verification"):
    """Direct smtplib email sender - UPDATE CREDENTIALS BELOW"""
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    
    # 🔧 UPDATE THESE CREDENTIALS WITH YOUR GMAIL INFO
    smtp_server = "smtp.gmail.com"
    smtp_port = 587
    from_email = "xpskool@gmail.com"  # 👈 Your Gmail
    password = "nxqu hvxo jbgz qsrc"    # 👈 Your Gmail App Password
    
    try:
        subject = "Your OTP Code"
        body = f"Your OTP is: {otp}"
        message = f"Subject: {subject}\r\n\r\n{body}"
        
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(from_email, password)
        server.sendmail(from_email, to_email, message)
        server.quit()
        
        print(f"✅ OTP {otp} sent successfully to {to_email}")
        return True
        
    except Exception as e:
        print(f"❌ Email failed: {e}")
        print(f"📧 OTP for testing: {otp}")
        return False

class EmailService:
    @staticmethod
    def send_otp_email(email: str, otp: str, purpose: str):
        # Use the direct smtplib function
        return send_otp_email_direct(email, otp, purpose)
from datetime import datetime, timedelta
import secrets
import smtplib


class AuthService:
    
    @staticmethod
    def register_user(db: Session, user_data: UserCreate) -> User:
        """Register a new user"""
        try:
            print(f"📝 Registration attempt for: {user_data.email}")
            
            # Check if user already exists
            existing_user = db.query(User).filter(User.email == user_data.email).first()
            
            if existing_user:
                print(f"❌ User already exists: {user_data.email}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already registered"
                )
        except Exception as e:
            print(f"❌ Registration error: {str(e)}")
            raise e
        
        # Create new user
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
            print(f"✅ User created successfully: {user.id}")
        except Exception as e:
            print(f"❌ Database error during user creation: {str(e)}")
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database error: {str(e)}"
            )
        
        # Send verification OTP email
        otp = generate_otp()
        print(f"🔐 Generated OTP: {otp} for {user_data.email}")
        
        otp_stored = store_otp(user_data.email, otp, "email_verification")
        print(f"💾 OTP stored: {otp_stored}")
        
        email_sent = EmailService.send_otp_email(user_data.email, otp, "email_verification")
        print(f"📧 Email sent: {email_sent}")
        
        print(f"\n🎯 REGISTRATION SUCCESS - OTP: {otp} for {user_data.email}\n")
        
        return user
    
    @staticmethod
    def login_user(db: Session, user_data: UserLogin) -> Token:
        """Login user and return tokens"""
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
        
        # Create tokens
        access_token = create_access_token(data={"sub": user.email, "user_id": user.id})
        refresh_token = create_refresh_token(data={"sub": user.email, "user_id": user.id})
        
        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer"
        )
    
    @staticmethod
    def refresh_token(db: Session, refresh_token: str) -> Token:
        """Refresh access token using refresh token"""
        from app.core.security import verify_token
        
        payload = verify_token(refresh_token, "refresh")
        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
        
        user = db.query(User).filter(User.email == payload.get("sub")).first()
        if not user or user.status != 1:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive"
            )
        
        # Create new tokens
        access_token = create_access_token(data={"sub": user.email, "user_id": user.id})
        new_refresh_token = create_refresh_token(data={"sub": user.email, "user_id": user.id})
        
        return Token(
            access_token=access_token,
            refresh_token=new_refresh_token,
            token_type="bearer"
        )
    
    @staticmethod
    def logout_user(db: Session, token: str):
        """Logout user and invalidate session"""
        try:
            # Decode token to get user info
            payload = jwt.decode(token, "your-secret-key", algorithms=["HS256"])
            user_id = payload.get("user_id")
            email = payload.get("sub")
            
            # Verify user exists and is active
            user = db.query(User).filter(User.id == user_id, User.email == email).first()
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token"
                )
            
            # In a real implementation, add token to blacklist
            # For now, just log the logout
            print(f"User {user_id} ({email}) logged out successfully")
            return True
            
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired"
            )
        except jwt.InvalidTokenError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
    
    @staticmethod
    def send_password_reset_otp(db: Session, email: str):
        """Send password reset OTP to email"""
        user = db.query(User).filter(User.email == email).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User with this email not found"
            )
        
        # Generate and store OTP
        otp = generate_otp()
        if store_otp(email, otp, "password_reset"):
            EmailService.send_otp_email(email, otp, "password_reset")
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to generate OTP"
            )
    
    @staticmethod
    def verify_otp(db: Session, email: str, otp: str, purpose: str = "email_verification") -> bool:
        """Verify OTP for given email and purpose"""
        print(f"🔍 Verifying OTP: {otp} for {email} (purpose: {purpose})")
        
        is_valid = verify_otp_util(email, otp, purpose)
        if not is_valid:
            print(f"❌ OTP verification failed for {email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired OTP"
            )
        
        # If email verification OTP, mark user as verified
        if purpose == "email_verification":
            user = db.query(User).filter(User.email == email).first()
            if user:
                user.status = 1
                db.commit()
                print(f"✅ User {email} verified and activated")
        
        return True
    
    @staticmethod
    def resend_otp(db: Session, email: str):
        """Resend OTP to email"""
        user = db.query(User).filter(User.email == email).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User with this email not found"
            )
        
        # Generate and store new OTP
        otp = generate_otp()
        if store_otp(email, otp, "password_reset"):
            EmailService.send_otp_email(email, otp, "password_reset")
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to generate OTP"
            )
    
    @staticmethod
    def change_password(db: Session, email: str, old_password: str, new_password: str):
        """Change user password"""
        user = db.query(User).filter(User.email == email).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Verify old password
        if not verify_password(old_password, user.password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Incorrect current password"
            )
        
        # Update password
        user.password = get_password_hash(new_password)
        db.commit()
        
        return True 