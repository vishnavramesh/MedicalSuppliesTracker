#!/bin/bash
# Stop the frontend server running on port 8080

echo "Stopping frontend server on port 8080..."

# Find and kill processes on port 8080
PIDS=$(lsof -ti :8080)

if [ -z "$PIDS" ]; then
    echo "No process found on port 8080"
else
    echo "Found process(es): $PIDS"
    echo "$PIDS" | xargs kill -9 2>/dev/null
    echo "✅ Frontend server stopped"
fi
