from pydantic_settings import BaseSettings
from typing import Optional, List



class Settings(BaseSettings):
    # Database Configuration
    database_url: str = "postgresql+psycopg2://postgres:12345678@localhost:5432/Analyzer.kloudon"
    
    # JWT Configuration
    SECRET_KEY: str = "your-secret-key-here-make-it-long-and-secure"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # Email Configuration
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = "priyam.kloudon@gmail.com"  # Your Gmail
    SMTP_PASSWORD: str = "your-app-password"  # Replace with your Gmail App Password
    
    # Redis Configuration
    redis_url: str = "redis://localhost:6379"
    
    # OTP Configuration
    otp_expire_minutes: int = 10
    otp_length: int = 6
    
    # Application Configuration
    app_name: str = "FastAPI Auth System"
    debug: bool = True
    
    # FastAPI Configuration
    PROJECT_NAME: str = "Website Analysis Backend"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "A FastAPI backend for website analysis"
    API_V1_STR: str = "/api/v1"
    ALLOWED_HOSTS: List[str] = ["*"]
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "allow"


settings = Settings() 