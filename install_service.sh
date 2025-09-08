#!/bin/bash

# RFID Access Control System - Service Installation Script
# This script sets up the RFID access control system as a systemd service

set -euo pipefail

echo "🔐 RFID Access Control System - Service Installation"
echo "=================================================="

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "❌ This script must be run as root (use sudo)"
    exit 1
fi

# Configuration
SERVICE_USER="maxpark"
PROJECT_DIR="/home/$SERVICE_USER/Downloads/maxpark_controller_pi"
SERVICE_FILE="rfid-access-control.service"
SERVICE_NAME="rfid-access-control"

echo "📋 Configuration:"
echo "  User: $SERVICE_USER"
echo "  Project Directory: $PROJECT_DIR"
echo "  Service Name: $SERVICE_NAME"

# Check if project directory exists
if [ ! -d "$PROJECT_DIR" ]; then
    echo "❌ Project directory not found: $PROJECT_DIR"
    echo "Please make sure the RFID access control system is installed in the correct location."
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "$PROJECT_DIR/venv" ]; then
    echo "🐍 Creating Python virtual environment..."
    cd "$PROJECT_DIR"
    sudo -u $SERVICE_USER python3 -m venv venv
    sudo -u $SERVICE_USER "$PROJECT_DIR/venv/bin/pip" install --upgrade pip
    sudo -u $SERVICE_USER "$PROJECT_DIR/venv/bin/pip" install -r requirements.txt
fi

# Install pigpiod if not already installed
if ! command -v pigpiod &> /dev/null; then
    echo "🐷 Installing pigpiod..."
    apt-get update
    apt-get install -y pigpiod
fi

# Enable pigpiod service
echo "🔧 Enabling pigpiod service..."
systemctl enable pigpiod
systemctl start pigpiod

# Copy service file
echo "📄 Installing systemd service..."
cp "$PROJECT_DIR/$SERVICE_FILE" "/etc/systemd/system/$SERVICE_FILE"

# Set correct permissions
chmod 644 "/etc/systemd/system/$SERVICE_FILE"

# Reload systemd
echo "🔄 Reloading systemd..."
systemctl daemon-reload

# Enable and start the service
echo "🚀 Enabling and starting RFID access control service..."
systemctl enable $SERVICE_NAME
systemctl start $SERVICE_NAME

# Check service status
echo "📊 Service Status:"
systemctl status $SERVICE_NAME --no-pager -l

echo ""
echo "✅ Installation Complete!"
echo ""
echo "📋 Service Management Commands:"
echo "  Start:   sudo systemctl start $SERVICE_NAME"
echo "  Stop:    sudo systemctl stop $SERVICE_NAME"
echo "  Restart: sudo systemctl restart $SERVICE_NAME"
echo "  Status:  sudo systemctl status $SERVICE_NAME"
echo "  Logs:    sudo journalctl -u $SERVICE_NAME -f"
echo ""
echo "🌐 Web Interface: http://$(hostname -I | awk '{print $1}'):5001"
echo ""
echo "🔧 The service will automatically start on boot and restart if it crashes."
