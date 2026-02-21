#!/bin/bash
# MediSafe AI MVP - Backend Startup Script

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🏥 Starting MediSafe AI MVP Backend...${NC}"

# Change to script directory
cd "$(dirname "$0")"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Virtual environment not found. Creating...${NC}"
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

# Check if .env exists
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}Creating .env from .env.example...${NC}"
    cp .env.example .env
fi

# Create data directory if it doesn't exist
mkdir -p ../data

echo -e "${GREEN}✅ Environment ready${NC}"
echo -e "${GREEN}📍 Starting server on http://localhost:8000${NC}"
echo -e "${GREEN}📚 API Docs: http://localhost:8000/docs${NC}"
echo ""

# Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
