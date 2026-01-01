#!/bin/bash
# Project: Odoo Thermal Packing Slip Generator
# Created by Chris Lee (OSH-labs)
# License: GPL-3.0-or-later
# Kubuntu Installation Script for Odoo Thermal Packing Slip Generator

set -e

echo "===================================="
echo "Odoo Thermal Packing Slip Generator Installer"
echo "===================================="
echo

# Check if running with sudo
if [ "$EUID" -eq 0 ]; then 
    echo "Please do not run as root. Run as normal user."
    exit 1
fi

INSTALL_DIR="$HOME/packing-slip-generator"
USER_HOME="$HOME"
SERVICE_NAME="packing-slip-watcher"
SERVICE_RUNNING=false

# Check if already installed
if [ -d "$INSTALL_DIR" ]; then
    echo "⚠ Installation detected at: $INSTALL_DIR"
    echo "This will update the existing installation."
    
    # Check if service is running
    if systemctl --user is-active --quiet "$SERVICE_NAME"; then
        SERVICE_RUNNING=true
        echo "Service is currently running and will be stopped during update."
    fi
else
    echo "This will install the Odoo Thermal Packing Slip Generator to: $INSTALL_DIR"
fi

echo "Press Enter to continue or Ctrl+C to cancel..."
read

# Stop service if running
if [ "$SERVICE_RUNNING" = true ]; then
    echo "Stopping service..."
    systemctl --user stop "$SERVICE_NAME" || true
fi

# Create installation directory
echo "Creating installation directory..."
mkdir -p "$INSTALL_DIR"

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Copy files (exclude venv if it exists)
echo "Copying files..."
if [ "$SCRIPT_DIR" != "$INSTALL_DIR" ]; then
    if command -v rsync &> /dev/null; then
        rsync -av --exclude='venv' --exclude='__pycache__' --exclude='*.pyc' "$SCRIPT_DIR/" "$INSTALL_DIR/"
    else
        # Fallback to cp if rsync not available
        cp -r "$SCRIPT_DIR"/* "$INSTALL_DIR/" 2>/dev/null || true
        cp -r "$SCRIPT_DIR"/.* "$INSTALL_DIR/" 2>/dev/null || true
    fi
else
    echo "Already in installation directory, skipping copy..."
fi

# Create virtual environment
echo "Setting up virtual environment..."
cd "$INSTALL_DIR"
if [ ! -d "venv" ]; then
    echo "Creating new virtual environment..."
    python3 -m venv venv
else
    echo "Virtual environment exists, will update dependencies..."
fi

# Install dependencies
echo "Installing/updating dependencies..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
deactivate

cd -

# Install desktop entry
echo "Installing desktop entry..."
mkdir -p "$USER_HOME/.local/share/applications"
cat > "$USER_HOME/.local/share/applications/packing-slip-watcher.desktop" << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Packing Slip Watcher
Comment=Auto-generate packing slips from delivery slip PDFs
Exec=$INSTALL_DIR/venv/bin/python $INSTALL_DIR/auto_packing_slip.py
Icon=$INSTALL_DIR/Logo.png
Terminal=true
Categories=Utility;Office;
StartupNotify=false
Path=$INSTALL_DIR
EOF

chmod +x "$USER_HOME/.local/share/applications/packing-slip-watcher.desktop"

# Create systemd user service
echo "Creating systemd service..."
mkdir -p "$USER_HOME/.config/systemd/user"
cat > "$USER_HOME/.config/systemd/user/packing-slip-watcher.service" << EOF
[Unit]
Description=Packing Slip Auto-Generator
After=graphical-session.target

[Service]
Type=simple
WorkingDirectory=$INSTALL_DIR
ExecStart=$INSTALL_DIR/venv/bin/python $INSTALL_DIR/auto_packing_slip.py
Restart=always
RestartSec=10

[Install]
WantedBy=default.target
EOF

# Reload systemd
systemctl --user daemon-reload

# Restart service if it was running
if [ "$SERVICE_RUNNING" = true ]; then
    echo "Restarting service..."
    systemctl --user restart "$SERVICE_NAME"
    echo "✓ Service restarted"
fi

echo
echo "===================================="
if [ -d "$INSTALL_DIR/venv" ] && [ "$SERVICE_RUNNING" = true ]; then
    echo "Update Complete!"
else
    echo "Installation Complete!"
fi
echo "===================================="
echo
echo "To start the watcher now:"
echo "  systemctl --user start packing-slip-watcher"
echo
echo "To enable auto-start on login:"
echo "  systemctl --user enable packing-slip-watcher"
echo
echo "To check status:"
echo "  systemctl --user status packing-slip-watcher"
echo
echo "To stop the watcher:"
echo "  systemctl --user stop packing-slip-watcher"
echo
echo "You can also launch from the application menu:"
echo "  Search for 'Packing Slip Watcher'"
echo
