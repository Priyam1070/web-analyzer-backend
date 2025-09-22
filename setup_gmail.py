#!/usr/bin/env python3
"""
Gmail Setup Script for OTP Email Sending
Run this script to configure Gmail for sending OTP emails
"""

import os
import sys

def setup_gmail():
    print("🔧 Gmail Setup for OTP Email Sending")
    print("=" * 50)
    
    print("\n📧 Step 1: Enable 2-Factor Authentication")
    print("1. Go to: https://myaccount.google.com/security")
    print("2. Enable '2-Step Verification' if not already enabled")
    
    print("\n🔑 Step 2: Generate App Password")
    print("1. In Google Account → Security → 2-Step Verification")
    print("2. Scroll down to 'App passwords'")
    print("3. Select 'Mail' and generate password")
    print("4. Copy the 16-character password (like: abcd efgh ijkl mnop)")
    
    print("\n⚙️ Step 3: Update Configuration")
    email = input("Enter your Gmail address: ").strip()
    app_password = input("Enter your Gmail App Password (16 chars): ").strip()
    
    # Update config file
    config_path = "app/core/config.py"
    
    try:
        with open(config_path, 'r') as f:
            content = f.read()
        
        # Replace email and password
        content = content.replace(
            'SMTP_USERNAME: str = "priyam.kloudon@gmail.com"',
            f'SMTP_USERNAME: str = "{email}"'
        )
        content = content.replace(
            'SMTP_PASSWORD: str = "your-app-password"',
            f'SMTP_PASSWORD: str = "{app_password}"'
        )
        
        with open(config_path, 'w') as f:
            f.write(content)
        
        print(f"\n✅ Configuration updated successfully!")
        print(f"📧 Email: {email}")
        print(f"🔑 Password: {'*' * len(app_password)}")
        
        print("\n🚀 Next Steps:")
        print("1. Restart your FastAPI server")
        print("2. Try registering a new user")
        print("3. Check your email for OTP!")
        
    except Exception as e:
        print(f"\n❌ Error updating config: {e}")
        print("\nManual setup:")
        print(f"Edit app/core/config.py and set:")
        print(f'SMTP_USERNAME: str = "{email}"')
        print(f'SMTP_PASSWORD: str = "{app_password}"')

if __name__ == "__main__":
    setup_gmail()