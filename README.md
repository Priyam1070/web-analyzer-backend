# FastAPI Authentication System

A complete FastAPI authentication system with user registration, login, email verification, OTP functionality, and password reset capabilities using PostgreSQL and Redis.

## Features

- ✅ User Registration and Login
- ✅ JWT Token Authentication (Access + Refresh Tokens)
- ✅ Email Verification with OTP
- ✅ Password Reset with OTP
- ✅ User Profile Management
- ✅ PostgreSQL Database
- ✅ Redis for OTP Storage
- ✅ Email Notifications
- ✅ Clean Modular Architecture
- ✅ Database Migrations with Alembic
- ✅ Comprehensive API Documentation

## Project Structure

```
python/
├── app/
│   ├── api/
│   │   ├── __init__.py
│   │   ├── auth.py          # Authentication routes
│   │   ├── users.py         # User management routes
│   │   ├── otp.py           # OTP routes
│   │   └── dependencies.py  # API dependencies
│   ├── models/
│   │   ├── __init__.py
│   │   └── user.py          # User model
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── user.py          # User Pydantic schemas
│   │   ├── auth.py          # Auth Pydantic schemas
│   │   └── otp.py           # OTP Pydantic schemas
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py  # Authentication business logic
│   │   ├── user_service.py  # User management business logic
│   │   └── otp_service.py   # OTP business logic
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── auth.py          # JWT and password utilities
│   │   ├── email.py         # Email sending utilities
│   │   └── otp.py           # OTP generation and verification
│   ├── __init__.py
│   ├── config.py            # Application configuration
│   └── database.py          # Database configuration
├── alembic/                 # Database migrations
├── main.py                  # FastAPI application entry point
├── requirements.txt         # Python dependencies
├── env.example              # Environment variables template
└── README.md               # This file
```

## Prerequisites

- Python 3.8+
- PostgreSQL
- Redis
- SMTP server (Gmail, SendGrid, etc.)

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd python
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp env.example .env
   # Edit .env with your configuration
   ```

5. **Configure PostgreSQL**
   - Create a database named `fastapi_auth_db`
   - Update the `DATABASE_URL` in `.env`

6. **Configure Redis**
   - Start Redis server
   - Update the `REDIS_URL` in `.env` if needed

7. **Configure Email Settings**
   - Update SMTP settings in `.env`
   - For Gmail, use App Password instead of regular password

8. **Run database migrations**
   ```bash
   alembic upgrade head
   ```

9. **Start the application**
   ```bash
   python main.py
   # Or
   uvicorn main:app --reload
   ```

## Environment Variables

Copy `env.example` to `.env` and configure:

```env
# Database Configuration
DATABASE_URL=postgresql://username:password@localhost:5432/fastapi_auth_db

# JWT Configuration
SECRET_KEY=your-secret-key-here-make-it-long-and-secure
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Email Configuration
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password

# Redis Configuration
REDIS_URL=redis://localhost:6379

# OTP Configuration
OTP_EXPIRE_MINUTES=10
OTP_LENGTH=6

# Application Configuration
APP_NAME=FastAPI Auth System
DEBUG=True
```

## API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login user
- `POST /api/v1/auth/refresh` - Refresh access token

### Users
- `GET /api/v1/users/me` - Get current user profile
- `PUT /api/v1/users/me` - Update user profile
- `POST /api/v1/users/verify-email` - Verify email with OTP
- `POST /api/v1/users/resend-verification` - Resend verification email
- `POST /api/v1/users/forgot-password` - Request password reset
- `POST /api/v1/users/reset-password` - Reset password with OTP

### OTP
- `POST /api/v1/otp/send` - Send OTP for verification/password reset
- `POST /api/v1/otp/verify` - Verify OTP
- `POST /api/v1/otp/resend` - Resend OTP

## Usage Examples

### 1. Register a new user
```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "username": "testuser",
    "full_name": "Test User",
    "password": "<your-secure-password>"
  }'
```

### 2. Login
```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "<your-password>"
  }'
```

### 3. Send OTP for email verification
```bash
curl -X POST "http://localhost:8000/api/v1/otp/send" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "purpose": "verification"
  }'
```

### 4. Verify OTP
```bash
curl -X POST "http://localhost:8000/api/v1/otp/verify" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "otp": "123456",
    "purpose": "verification"
  }'
```

### 5. Request password reset
```bash
curl -X POST "http://localhost:8000/api/v1/users/forgot-password" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com"
  }'
```

## API Documentation

Once the application is running, you can access:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Database Migrations

```bash
# Create a new migration
alembic revision --autogenerate -m "Description of changes"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

## Security Features

- Password hashing with bcrypt
- JWT tokens with expiration
- Email verification required
- OTP-based password reset
- Rate limiting (can be added)
- CORS protection

## Development

### Running Tests
```bash
# Add pytest to requirements.txt and run:
pytest
```

### Code Formatting
```bash
# Add black to requirements.txt and run:
black .
```

### Linting
```bash
# Add flake8 to requirements.txt and run:
flake8 .
```

## Production Deployment

1. Set `DEBUG=False` in environment variables
2. Use a proper secret key
3. Configure CORS properly
4. Use HTTPS
5. Set up proper logging
6. Use environment-specific database URLs
7. Configure proper email service
8. Set up monitoring and health checks

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License. 
 
## Quick Start (Backend + Frontend)

### Backend
```bash
cd website-analysis-backend-main
python -m venv venv
venv\Scripts\activate  # PowerShell/CMD on Windows
pip install -r requirements.txt
python main.py
```

- Health: http://127.0.0.1:8000/health
- Docs: http://127.0.0.1:8000/docs
- Register page (Jinja2): http://127.0.0.1:8000/register

### Frontend (Vite + React + TS)
```bash
cd ../shri-admin-main
npm install
npm run dev
```

- App: http://localhost:5173
