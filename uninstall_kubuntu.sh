#!/bin/bash
# Project: Odoo Thermal Packing Slip Generator
# Created by Chris Lee (OSH-labs)
# License: GPL-3.0-or-later
# Kubuntu Uninstallation Script for Odoo Thermal Packing Slip Generator

echo "===================================="
echo "Odoo Thermal Packing Slip Generator Uninstaller"
echo "===================================="
echo

# Check if running with sudo
if [ "$EUID" -eq 0 ]; then 
    echo "Please do not run as root. Run as normal user."
    exit 1
fi

INSTALL_DIR="$HOME/packing-slip-generator"
SERVICE_NAME="packing-slip-watcher"

# Check if installation exists
if [ ! -d "$INSTALL_DIR" ]; then
    echo "⚠ No installation found at: $INSTALL_DIR"
    echo "Nothing to uninstall."
    exit 0
fi

echo "This will remove:"
echo "  - Application files from: $INSTALL_DIR"
echo "  - Systemd service: $SERVICE_NAME"
echo "  - Desktop entry"
echo
echo "⚠ WARNING: This cannot be undone!"
echo
read -p "Are you sure you want to uninstall? (yes/no): " -r
echo

if [[ ! $REPLY =~ ^[Yy][Ee][Ss]$ ]]; then
    echo "Uninstallation cancelled."
    exit 0
fi

echo "Uninstalling..."
echo

# Stop service if running
echo "Stopping service..."
if systemctl --user is-active --quiet "$SERVICE_NAME"; then
    systemctl --user stop "$SERVICE_NAME"
    echo "✓ Service stopped"
else
    echo "  Service not running"
fi

# Disable service
echo "Disabling service..."
if systemctl --user is-enabled --quiet "$SERVICE_NAME" 2>/dev/null; then
    systemctl --user disable "$SERVICE_NAME"
    echo "✓ Service disabled"
else
    echo "  Service not enabled"
fi

# Remove service file
echo "Removing service file..."
SERVICE_FILE="$HOME/.config/systemd/user/$SERVICE_NAME.service"
if [ -f "$SERVICE_FILE" ]; then
    rm "$SERVICE_FILE"
    echo "✓ Service file removed"
else
    echo "  Service file not found"
fi

# Remove desktop entry
echo "Removing desktop entry..."
DESKTOP_FILE="$HOME/.local/share/applications/$SERVICE_NAME.desktop"
if [ -f "$DESKTOP_FILE" ]; then
    rm "$DESKTOP_FILE"
    echo "✓ Desktop entry removed"
else
    echo "  Desktop entry not found"
fi

# Reload systemd
echo "Reloading systemd..."
systemctl --user daemon-reload
echo "✓ Systemd reloaded"

# Ask about removing installation directory
echo
read -p "Remove application files from $INSTALL_DIR? (yes/no): " -r
echo

if [[ $REPLY =~ ^[Yy][Ee][Ss]$ ]]; then
    echo "Removing application files..."
    rm -rf "$INSTALL_DIR"
    echo "✓ Application files removed"
else
    echo "Application files kept at: $INSTALL_DIR"
fi

echo
echo "===================================="
echo "Uninstallation Complete!"
echo "===================================="
echo
echo "The Odoo Thermal Packing Slip Generator has been uninstalled."
echo
