#!/bin/bash

# ============================================
# FLOW Trading Dashboard - Startup Script (UV)
# ============================================

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo -e "${CYAN}"
echo "  ◈ FLOW Trading Dashboard"
echo "  ─────────────────────────"
echo -e "${NC}"

# --------------------------------------------
# Step 1: Check dependencies
# --------------------------------------------
echo -e "${YELLOW}[1/5]${NC} Checking dependencies..."

if ! command -v uv &> /dev/null; then
    echo -e "${RED}Error: UV is not installed${NC}"
    echo "Install with: curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

if ! command -v node &> /dev/null; then
    echo -e "${RED}Error: Node.js is not installed${NC}"
    exit 1
fi

echo -e "  ✓ UV: $(uv --version)"
echo -e "  ✓ Node: $(node --version)"

# --------------------------------------------
# Step 2: Setup Python environment with UV
# --------------------------------------------
echo ""
echo -e "${YELLOW}[2/5]${NC} Setting up Python environment..."

if [ ! -d ".venv" ]; then
    uv venv
fi
uv pip install -r requirements.txt --quiet
echo -e "  ✓ Python environment ready"

# --------------------------------------------
# Step 3: Generate trading data
# --------------------------------------------
echo ""
echo -e "${YELLOW}[3/5]${NC} Simulating trading data..."

uv run python simulate_data.py

if [ -f "trading.duckdb" ]; then
    echo -e "  ✓ Database created"
else
    echo -e "${RED}Error: Database was not created${NC}"
    exit 1
fi

# --------------------------------------------
# Step 4: Install frontend dependencies
# --------------------------------------------
echo ""
echo -e "${YELLOW}[4/5]${NC} Setting up frontend..."

cd frontend
if [ ! -d "node_modules" ]; then
    npm install --silent
fi
echo -e "  ✓ Frontend packages installed"
cd ..

# --------------------------------------------
# Step 5: Start services
# --------------------------------------------
echo ""
echo -e "${YELLOW}[5/5]${NC} Starting services..."

cleanup() {
    echo ""
    echo -e "${YELLOW}Shutting down...${NC}"
    kill $API_PID 2>/dev/null || true
    kill $FRONTEND_PID 2>/dev/null || true
    exit 0
}

trap cleanup SIGINT SIGTERM

# Start FastAPI with UV
echo -e "${CYAN}Starting API server...${NC}"
uv run uvicorn api:app --host 0.0.0.0 --port 8000 --log-level warning &
API_PID=$!
sleep 2

if ! kill -0 $API_PID 2>/dev/null; then
    echo -e "${RED}Error: API server failed to start${NC}"
    exit 1
fi
echo -e "  ✓ API running (PID: $API_PID)"

# Start frontend
echo -e "${CYAN}Starting frontend...${NC}"
cd frontend
npm run dev -- --host &
FRONTEND_PID=$!
cd ..
sleep 3

echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}  ◈ FLOW is running!${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "  Dashboard:  ${CYAN}http://localhost:5173${NC}"
echo -e "  API:        ${CYAN}http://localhost:8000${NC}"
echo -e "  API Docs:   ${CYAN}http://localhost:8000/docs${NC}"
echo ""
echo -e "  Press ${YELLOW}Ctrl+C${NC} to stop"
echo ""

wait