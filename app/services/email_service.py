import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.core.config import settings


class EmailService:
    
    @staticmethod
    def send_email(to_email: str, subject: str, body: str) -> bool:
        """Send email using SMTP"""
        try:
            # Check if email credentials are configured
            if (settings.SMTP_USERNAME == "your-email@gmail.com" or 
                settings.SMTP_PASSWORD == "your-app-password"):
                print("❌ Email not configured. Please update email credentials.")
                print(f"📧 Email would be sent to: {to_email}")
                print(f"📋 Subject: {subject}")
                return False
            
            msg = MIMEMultipart()
            msg['From'] = settings.SMTP_USERNAME
            msg['To'] = to_email
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'html'))
            
            server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT)
            server.starttls()
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            text = msg.as_string()
            server.sendmail(settings.SMTP_USERNAME, to_email, text)
            server.quit()
            
            print(f"✅ Email sent successfully to {to_email}")
            return True
        except Exception as e:
            print(f"❌ Email sending failed: {e}")
            print(f"📧 Intended recipient: {to_email}")
            print(f"📋 Subject: {subject}")
            return False
    
    @staticmethod
    def send_otp_email(to_email: str, otp: str, purpose: str = "verification") -> bool:
        """Send OTP email"""
        subject = f"OTP for {purpose.title()}"
        body = f"""
        <html>
            <body>
                <h2>Your OTP Code</h2>
                <p>Your OTP code for {purpose} is: <strong>{otp}</strong></p>
                <p>This code will expire in 10 minutes.</p>
                <p>If you didn't request this, please ignore this email.</p>
            </body>
        </html>
        """
        
        success = EmailService.send_email(to_email, subject, body)
        if not success:
            print(f"📧 OTP for testing: {otp} (for {to_email})")
            print("⚠️  Please update email_config.py with your actual email credentials")
        
        return success
    
    @staticmethod
    def send_verification_email(to_email: str, verification_url: str) -> bool:
        """Send email verification link"""
        subject = "Verify Your Email Address"
        body = f"""
        <html>
            <body>
                <h2>Email Verification</h2>
                <p>Please click the link below to verify your email address:</p>
                <a href="{verification_url}">Verify Email</a>
                <p>If the link doesn't work, copy and paste this URL into your browser:</p>
                <p>{verification_url}</p>
                <p>This link will expire in 24 hours.</p>
            </body>
        </html>
        """
        return EmailService.send_email(to_email, subject, body) 