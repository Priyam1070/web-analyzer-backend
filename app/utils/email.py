from app.services.email_service import EmailService

def send_email(to_email: str, subject: str, body: str) -> bool:
    """Send email using EmailService"""
    try:
        EmailService.send_email(to_email, subject, body)
        return True
    except Exception:
        return False

def send_otp_email(to_email: str, otp: str, purpose: str) -> bool:
    """Send OTP email using EmailService"""
    try:
        EmailService.send_otp_email(to_email, otp, purpose)
        return True
    except Exception:
        return False

__all__ = ["send_email", "send_otp_email"]
