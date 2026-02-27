#!/bin/bash
# Setup script for DevOps Agent
# This script prepares the environment and dependencies

set -e  # Exit on error

echo "=========================================="
echo "DevOps Agent - Setup"
echo "=========================================="
echo ""

# Check Python version
echo "🐍 Checking Python version..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.11 or higher."
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
echo "✅ Found Python $PYTHON_VERSION"
echo ""

# Create virtual environment
echo "📦 Creating virtual environment..."
if [ -d "venv" ]; then
    echo "⚠️  Virtual environment already exists, skipping creation"
else
    python3 -m venv venv
    echo "✅ Virtual environment created"
fi
echo ""

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source venv/bin/activate || source venv/Scripts/activate
echo "✅ Virtual environment activated"
echo ""

# Install dependencies
echo "📥 Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
echo "✅ Dependencies installed"
echo ""

# Check Claude Code CLI
echo "🤖 Checking Claude Code CLI..."
if ! command -v claude &> /dev/null; then
    echo "⚠️  Claude Code CLI not found!"
    echo ""
    echo "Please install it with:"
    echo "  npm install -g @anthropic-ai/claude-code"
    echo ""
    echo "Or download from: https://docs.anthropic.com/claude/docs/claude-code"
    echo ""
else
    CLAUDE_VERSION=$(claude --version 2>&1 || echo "unknown")
    echo "✅ Claude Code CLI found: $CLAUDE_VERSION"
fi
echo ""

# Check cloudflared
echo "☁️  Checking cloudflared..."
if ! command -v cloudflared &> /dev/null; then
    echo "⚠️  cloudflared not found!"
    echo ""
    echo "Please install it from:"
    echo "  https://developers.cloudflare.com/cloudflare-one/connections/connect-apps/install-and-setup/installation/"
    echo ""
    echo "Or install via package manager:"
    echo "  - macOS: brew install cloudflare/cloudflare/cloudflared"
    echo "  - Linux: Download from releases page"
    echo "  - Windows: Download from releases page"
    echo ""
else
    CLOUDFLARED_VERSION=$(cloudflared --version 2>&1 | head -n1)
    echo "✅ cloudflared found: $CLOUDFLARED_VERSION"
fi
echo ""

# Setup .env file
echo "⚙️  Setting up configuration..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✅ Created .env file from template"
    echo ""
    echo "⚠️  IMPORTANT: Edit .env file with your Azure DevOps credentials"
    echo "   Required values:"
    echo "   - DEVOPS_ORG"
    echo "   - DEVOPS_PROJECT"
    echo "   - DEVOPS_PAT"
    echo "   - DEVOPS_REPO_NAME"
    echo "   - REPO_PATH"
    echo "   - MY_NAME"
    echo ""
else
    echo "✅ .env file already exists"
fi
echo ""

# Azure DevOps webhook setup instructions
echo "=========================================="
echo "Azure DevOps Webhook Setup"
echo "=========================================="
echo ""
echo "After starting the server (./start.sh), configure the Service Hook:"
echo ""
echo "1. Go to Azure DevOps Project Settings > Service Hooks"
echo "2. Click '+ Create subscription'"
echo "3. Select 'Web Hooks' and click Next"
echo "4. Configure trigger:"
echo "   - Event type: 'Work item updated'"
echo "   - Filters: (optional) Area path, Work item type, etc."
echo "5. Click Next"
echo "6. Action configuration:"
echo "   - URL: [Copy from start.sh output]/webhook/devops"
echo "   - HTTP headers: (optional) X-Webhook-Secret: your-secret"
echo "7. Click Finish"
echo ""
echo "=========================================="
echo ""

echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Edit .env with your configuration"
echo "  2. Run ./start.sh to start the server"
echo ""
