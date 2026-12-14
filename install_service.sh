#!/bin/bash

# Script to install fastapi_app.py as a systemd service in Ubuntu
# This script sets up the FastAPI application to run on port 5000

set -e

# Function to log messages with timestamp
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
}

# Check if running on Ubuntu
if [ ! -f /etc/lsb-release ] || ! grep -q "Ubuntu" /etc/lsb-release; then
    log "Error: This script is designed to run on Ubuntu."
    exit 1
fi

# Check if running as root
if [ "$(id -u)" -ne 0 ]; then
    log "Error: This script must be run as root. Try using sudo."
    exit 1
fi

# Get the absolute path of the project directory
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
log "Project directory: $PROJECT_DIR"

# Define service name and file paths
SERVICE_NAME="valtarobot-api"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
APP_FILE="${PROJECT_DIR}/fastapi_app.py"

# Check if the application file exists
if [ ! -f "$APP_FILE" ]; then
    log "Error: Application file not found at $APP_FILE"
    exit 1
fi

# Check if Python and pip are installed
if ! command -v python3 &> /dev/null; then
    log "Error: Python 3 is not installed. Please install Python 3."
    exit 1
fi

if ! command -v pip3 &> /dev/null; then
    log "Error: pip3 is not installed. Please install pip3."
    exit 1
fi

# Create a virtual environment if it doesn't exist
VENV_DIR="${PROJECT_DIR}/venv"
if [ ! -d "$VENV_DIR" ]; then
    log "Creating virtual environment at $VENV_DIR"
    python3 -m venv "$VENV_DIR"
fi

# Activate the virtual environment and install dependencies
log "Installing dependencies..."
source "${VENV_DIR}/bin/activate"
pip install -r "${PROJECT_DIR}/requirements.txt"
deactivate

# Create the systemd service file
log "Creating systemd service file at $SERVICE_FILE"
cat > "$SERVICE_FILE" << EOL
[Unit]
Description=ValTarobot FastAPI Application
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=${PROJECT_DIR}
Environment="PATH=${VENV_DIR}/bin"
ExecStart=${VENV_DIR}/bin/python ${APP_FILE}
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=${SERVICE_NAME}

[Install]
WantedBy=multi-user.target
EOL

# Set proper permissions
log "Setting permissions..."
chown www-data:www-data -R "$PROJECT_DIR"
chmod 755 "$APP_FILE"

# Reload systemd, enable and start the service
log "Enabling and starting the service..."
systemctl daemon-reload
systemctl enable "$SERVICE_NAME"
systemctl start "$SERVICE_NAME"

# Check service status
log "Checking service status..."
systemctl status "$SERVICE_NAME"

log "Installation complete. The FastAPI application is now running as a service on port 5000."
log "You can manage the service with the following commands:"
log "  - Start: sudo systemctl start $SERVICE_NAME"
log "  - Stop: sudo systemctl stop $SERVICE_NAME"
log "  - Restart: sudo systemctl restart $SERVICE_NAME"
log "  - Status: sudo systemctl status $SERVICE_NAME"
log "  - View logs: sudo journalctl -u $SERVICE_NAME"