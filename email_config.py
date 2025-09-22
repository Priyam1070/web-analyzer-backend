# Email Configuration Setup
# Replace these with your actual Gmail credentials

# For Gmail, you need to:
# 1. Enable 2-Factor Authentication
# 2. Generate an App Password (not your regular password)
# 3. Use the App Password here

EMAIL_CONFIG = {
    "SMTP_HOST": "smtp.gmail.com",
    "SMTP_PORT": 587,
    "SMTP_USERNAME": "your-email@gmail.com",  # Replace with your Gmail
    "SMTP_PASSWORD": "your-app-password"      # Replace with Gmail App Password
}

# How to get Gmail App Password:
# 1. Go to Google Account settings
# 2. Security → 2-Step Verification (enable if not enabled)
# 3. App passwords → Generate password for "Mail"
# 4. Use that 16-character password here

# Example:
# EMAIL_CONFIG = {
#     "SMTP_HOST": "smtp.gmail.com",
#     "SMTP_PORT": 587,
#     "SMTP_USERNAME": "myemail@gmail.com",
#     "SMTP_PASSWORD": "abcd efgh ijkl mnop"  # 16-character app password
# }