#!/bin/bash
# Start the Self+Web RAG backend and frontend

set -e

echo "🚀 Starting Self+Web RAG..."

# Start the FastAPI backend in the background
echo "📡 Starting backend on http://localhost:8000..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Wait for backend to be ready
sleep 3

# Start the Streamlit frontend
echo "🖥️  Starting frontend on http://localhost:8501..."
streamlit run frontend/streamlit_app.py --server.port 8501 &
FRONTEND_PID=$!

echo ""
echo "✅ Self+Web RAG is running!"
echo "   Backend API:  http://localhost:8000"
echo "   Frontend UI:  http://localhost:8501"
echo "   API Docs:     http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop all services."

# Wait for either process to exit
wait $BACKEND_PID $FRONTEND_PID
