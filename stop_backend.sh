#!/bin/bash
# Stop the backend server running on port 8000

echo "Stopping backend server on port 8000..."

# Find and kill processes on port 8000 (uvicorn)
PIDS=$(lsof -ti :8000)

if [ -z "$PIDS" ]; then
    echo "No process found on port 8000"
else
    echo "Found process(es): $PIDS"
    echo "$PIDS" | xargs kill -9 2>/dev/null
    echo "✅ Backend server stopped"
fi
