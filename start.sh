#!/bin/bash
# Start the Self+Web RAG backend and frontend locally

set -e

echo "🚀 Starting Self+Web RAG..."

# Use the project's virtual environment and change to backend directory
VENV_PATH="/home/vk/Desktop/SuperProject /RAGproject/venv"
BACKEND_DIR="/home/vk/Desktop/SuperProject /RAGproject/backend"
FRONTEND_DIR="/home/vk/Desktop/SuperProject /RAGproject/frontend"

# Determine if we should use Docker or direct execution
USE_DOCKER=${USE_DOCKER:-false}

if [ "$USE_DOCKER" = true ]; then
    # Docker-based startup
    echo "🐳 Starting backend via Docker on http://localhost:8000..."
    docker run -d --name self-rag -p 8000:8000 -e PORT=8000 self-rag-backend:latest
    echo "Waiting for backend to be ready..."
    for i in {1..10}; do
        if curl -s http://localhost:8000/health > /dev/null 2>&1; then
            echo "✅ Backend is ready!"
            break
        fi
        echo "⏳ Waiting... ($i/10)"
        sleep 2
    done

    # Start the frontend (Vite dev server)
    echo "⚡ Starting frontend via Vite on http://localhost:5173..."
    cd "$FRONTEND_DIR" && npm run dev &
    FRONTEND_PID=$!

    echo ""
    echo "✅ Self+Web RAG is running!"
    echo "   Backend API:  http://localhost:8000"
    echo "   Frontend UI:  http://localhost:5173"
    echo "   API Docs:     http://localhost:8000/docs"
    echo ""
    echo "Press Ctrl+C to stop all services."

    # Wait for background processes
    trap "docker stop self-rag; kill $FRONTEND_PID 2>/dev/null; exit 0" INT TERM
    wait
else
    # Direct execution (no Docker) - use the project's venv
    echo "📡 Starting backend on http://localhost:8000..."
    cd "$BACKEND_DIR" && source "$VENV_PATH/bin/activate"
    uvicorn app.main:app --host 0.0.0.0 --port 8000 &
    BACKEND_PID=$!

    # Wait for backend to be ready
    sleep 3

    # Start the Vite frontend
    echo "⚡ Starting frontend via Vite on http://localhost:5173..."
    cd "$FRONTEND_DIR" && npm run dev &
    FRONTEND_PID=$!

    echo ""
    echo "✅ Self+Web RAG is running!"
    echo "   Backend API:  http://localhost:8000"
    echo "   Frontend UI:  http://localhost:5173"
    echo "   API Docs:     http://localhost:8000/docs"
    echo ""
    echo "Press Ctrl+C to stop all services."

    # Wait for either process to exit
    trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" INT TERM
    wait
fi