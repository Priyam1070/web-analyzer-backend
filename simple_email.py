import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def send_otp_email_simple(to_email, otp, purpose="verification"):
    """
    Simple OTP email sender using smtplib
    Replace the credentials below with your actual Gmail credentials
    """
    
    # Gmail SMTP Configuration
    smtp_server = "smtp.gmail.com"
    smtp_port = 587
    from_email = "priyam.kloudon@gmail.com"  # Your Gmail
    password = "your-app-password"  # Your Gmail App Password (16 characters)
    
    try:
        # Create message
        msg = MIMEMultipart()
        msg['From'] = from_email
        msg['To'] = to_email
        msg['Subject'] = f"Your OTP Code - {purpose.title()}"
        
        # Email body
        body = f"""
        <html>
            <body style="font-family: Arial, sans-serif;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <h2 style="color: #333;">🔐 Your OTP Code</h2>
                    <p>Hello!</p>
                    <p>Your OTP code for <strong>{purpose}</strong> is:</p>
                    <div style="background: #f0f0f0; padding: 20px; text-align: center; margin: 20px 0;">
                        <h1 style="color: #007bff; font-size: 32px; margin: 0;">{otp}</h1>
                    </div>
                    <p>This code will expire in <strong>10 minutes</strong>.</p>
                    <p>If you didn't request this code, please ignore this email.</p>
                    <hr style="margin: 30px 0;">
                    <p style="color: #666; font-size: 12px;">
                        This is an automated message from your FastAPI application.
                    </p>
                </div>
            </body>
        </html>
        """
        
        msg.attach(MIMEText(body, 'html'))
        
        # Send email using smtplib
        print(f"📤 Sending OTP {otp} to {to_email}...")
        
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()  # Enable TLS encryption
        server.login(from_email, password)
        server.sendmail(from_email, to_email, msg.as_string())
        server.quit()
        
        print(f"✅ OTP email sent successfully to {to_email}")
        return True
        
    except smtplib.SMTPAuthenticationError:
        print("❌ Gmail authentication failed!")
        print("🔧 Make sure you're using Gmail App Password (not regular password)")
        print("📧 OTP for testing:", otp)
        return False
        
    except smtplib.SMTPException as e:
        print(f"❌ SMTP error: {e}")
        print("📧 OTP for testing:", otp)
        return False
        
    except Exception as e:
        print(f"❌ Email sending failed: {e}")
        print("📧 OTP for testing:", otp)
        return False

# Test function
if __name__ == "__main__":
    # Test the email function
    test_email = "priyam.kloudon@gmail.com"
    test_otp = "123456"
    
    print("🧪 Testing OTP email sending...")
    success = send_otp_email_simple(test_email, test_otp, "email_verification")
    
    if success:
        print("🎉 Email test successful! Check your inbox.")
    else:
        print("❌ Email test failed. Update credentials in the script.")