#!/bin/bash
#
# Install script for last30days API on your VPS
#
# Usage:
#   chmod +x install.sh
#   ./install.sh
#

set -e

echo "=== last30days API Installer ==="
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is required but not installed."
    exit 1
fi

PYTHON_VERSION=$(python3 --version)
echo "Found: $PYTHON_VERSION"

# Create installation directory
INSTALL_DIR="$HOME/last30days"
echo "Installing to: $INSTALL_DIR"

if [ -d "$INSTALL_DIR" ]; then
    echo "Directory exists, updating..."
else
    mkdir -p "$INSTALL_DIR"
fi

# Clone or update repo
if [ -d "$INSTALL_DIR/.git" ]; then
    echo "Updating repository..."
    cd "$INSTALL_DIR"
    git pull
else
    echo "Cloning repository..."
    # Replace with your actual repo URL
    git clone https://github.com/YOUR_USERNAME/last30days-skill.git "$INSTALL_DIR" || {
        echo ""
        echo "NOTE: Could not clone from GitHub."
        echo "Please manually copy the last30days-skill folder to: $INSTALL_DIR"
        echo ""
    }
fi

cd "$INSTALL_DIR"

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r n8n-integration/requirements.txt

# Create config directory
CONFIG_DIR="$HOME/.config/last30days"
mkdir -p "$CONFIG_DIR"

# Check for .env file
if [ ! -f "$CONFIG_DIR/.env" ]; then
    echo ""
    echo "=== API Keys Required ==="
    echo "Create $CONFIG_DIR/.env with:"
    echo ""
    echo "  OPENAI_API_KEY=sk-..."
    echo "  XAI_API_KEY=xai-..."
    echo ""

    # Create template
    cat > "$CONFIG_DIR/.env.template" << 'EOF'
# last30days API Keys
# At least one is required. Both recommended for full coverage.

# OpenAI API Key (for Reddit search via web_search)
OPENAI_API_KEY=sk-your-key-here

# xAI API Key (for X/Twitter search)
XAI_API_KEY=xai-your-key-here
EOF
    echo "Template created at: $CONFIG_DIR/.env.template"
fi

# Create systemd service file
echo ""
echo "=== Creating systemd service ==="
SERVICE_FILE="$HOME/.config/systemd/user/last30days-api.service"
mkdir -p "$HOME/.config/systemd/user"

cat > "$SERVICE_FILE" << EOF
[Unit]
Description=last30days Research API
After=network.target

[Service]
Type=simple
WorkingDirectory=$INSTALL_DIR
ExecStart=$INSTALL_DIR/venv/bin/gunicorn -w 2 -b 0.0.0.0:5050 n8n-integration.api:app
Restart=always
RestartSec=10
Environment=PATH=$INSTALL_DIR/venv/bin:/usr/local/bin:/usr/bin:/bin

[Install]
WantedBy=default.target
EOF

echo "Service file created: $SERVICE_FILE"
echo ""
echo "=== Installation Complete ==="
echo ""
echo "Next steps:"
echo ""
echo "1. Add your API keys:"
echo "   nano $CONFIG_DIR/.env"
echo ""
echo "2. Enable and start the service:"
echo "   systemctl --user daemon-reload"
echo "   systemctl --user enable last30days-api"
echo "   systemctl --user start last30days-api"
echo ""
echo "3. Check status:"
echo "   systemctl --user status last30days-api"
echo ""
echo "4. Test the API:"
echo "   curl http://localhost:5050/health"
echo ""
echo "5. The API will be available at:"
echo "   http://YOUR_VPS_IP:5050/research"
echo ""
