#!/bin/bash
# Start both backend and frontend dev servers
echo "Starting MemPalace Viewer..."
echo "Backend:  http://localhost:8000"
echo "Frontend: http://localhost:5173"
echo ""

# Start backend in background
cd "$(dirname "$0")/backend"
python main.py &
BACKEND_PID=$!

# Start frontend
cd "$(dirname "$0")/frontend"
npm run dev &
FRONTEND_PID=$!

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" EXIT
wait
