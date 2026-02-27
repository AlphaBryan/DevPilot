#!/bin/bash
# Start script for DevOps Agent
# Launches cloudflared tunnel and FastAPI server

set -e  # Exit on error

echo "=========================================="
echo "DevOps Agent - Starting Server"
echo "=========================================="
echo ""

# Activate virtual environment
if [ -d "venv" ]; then
    echo "🔌 Activating virtual environment..."
    source venv/bin/activate || source venv/Scripts/activate
    echo "✅ Virtual environment activated"
else
    echo "❌ Virtual environment not found. Run ./setup.sh first."
    exit 1
fi
echo ""

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "❌ .env file not found. Run ./setup.sh first and configure .env"
    exit 1
fi

# Start cloudflared tunnel in background
echo "☁️  Starting cloudflared tunnel..."
cloudflared tunnel --url http://localhost:8000 > cloudflared.log 2>&1 &
CLOUDFLARED_PID=$!
echo "✅ cloudflared started (PID: $CLOUDFLARED_PID)"
echo ""

# Wait for tunnel to initialize
echo "⏳ Waiting for tunnel to initialize..."
sleep 3
echo ""

# Extract public URL from cloudflared logs
echo "🔗 Public URL:"
if [ -f "cloudflared.log" ]; then
    TUNNEL_URL=$(grep -o 'https://[^[:space:]]*\.trycloudflare\.com' cloudflared.log | head -n1)
    if [ -n "$TUNNEL_URL" ]; then
        echo ""
        echo "=========================================="
        echo "  $TUNNEL_URL"
        echo "=========================================="
        echo ""
        echo "📋 Webhook URL for Azure DevOps:"
        echo "  $TUNNEL_URL/webhook/devops"
        echo ""
        echo "🔧 Manual trigger URL example:"
        echo "  $TUNNEL_URL/trigger/12345"
        echo ""
    else
        echo "⚠️  Could not extract tunnel URL from logs"
        echo "Check cloudflared.log for details"
        echo ""
    fi
fi

# Cleanup function
cleanup() {
    echo ""
    echo "🛑 Shutting down..."
    kill $CLOUDFLARED_PID 2>/dev/null || true
    echo "✅ Stopped cloudflared"
    exit 0
}

trap cleanup INT TERM

echo "=========================================="
echo "🚀 Starting FastAPI server..."
echo "=========================================="
echo ""

# Start FastAPI server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
