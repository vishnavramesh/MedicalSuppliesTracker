#!/bin/bash

# Start Frontend Server Script
cd "$(dirname "$0")/frontend"

PORT=${1:-8080}

echo "Starting frontend server on http://localhost:$PORT"
echo "Make sure the backend is running on http://localhost:8000"

# Try Python 3 first, fall back to Node.js http-server if available
if command -v python3 &> /dev/null; then
    python3 -m http.server $PORT
elif command -v node &> /dev/null && command -v npx &> /dev/null; then
    npx http-server -p $PORT
else
    echo "Error: Neither Python 3 nor Node.js found. Please install one to serve the frontend."
    exit 1
fi
