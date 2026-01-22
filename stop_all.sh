#!/bin/bash
# Stop both frontend and backend servers

echo "Stopping all servers..."
./stop_backend.sh
./stop_frontend.sh
echo ""
echo "✅ All servers stopped"
