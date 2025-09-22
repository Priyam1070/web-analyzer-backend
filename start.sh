#!/bin/bash

# FastAPI Authentication System Startup Script
# Exit on any error
set -e

echo "🚀 Starting FastAPI Authentication System..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt || { echo "❌ Failed to install dependencies"; exit 1; }

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚙️  Creating .env file from template..."
    cp env.example .env
    echo "⚠️  Please edit .env file with your configuration before running the application"
    echo "   - Set your database URL"
    echo "   - Configure email settings"
    echo "   - Set a secure secret key"
    exit 1
fi

# Run database migrations
echo "🗄️  Running database migrations..."
alembic upgrade head || { echo "❌ Failed to run database migrations"; exit 1; }

# Start the application
echo "🌟 Starting FastAPI application..."
echo "📖 API Documentation will be available at:"
echo "   - Swagger UI: http://localhost:8000/docs"
echo "   - ReDoc: http://localhost:8000/redoc"
echo ""
echo "Press Ctrl+C to stop the application"
echo ""

uvicorn main:app --host 0.0.0.0 --port 8000 --reload || { echo "❌ Failed to start application"; exit 1; }