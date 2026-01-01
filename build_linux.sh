#!/bin/bash
# Project: Odoo Thermal Packing Slip Generator
# Created by Chris Lee (OSH-labs)
# License: GPL-3.0-or-later

echo "===================================="
echo "Building Odoo Thermal Packing Slip Generator"
echo "===================================="
echo

# Install PyInstaller if not already installed
pip3 install pyinstaller

echo
echo "Building standalone executable..."
echo

# Build the executable
python3 -m PyInstaller --clean \
    --onefile \
    --name "packing-slip-watcher" \
    --add-data "Logo.png:." \
    auto_packing_slip.py

# Also create the manual generator
python3 -m PyInstaller --clean \
    --onefile \
    --name "generate-packing-slip" \
    label_generator.py

echo
echo "===================================="
echo "Build complete!"
echo "===================================="
echo
echo "Executable locations:"
echo "  - dist/packing-slip-watcher (auto-watcher)"
echo "  - dist/generate-packing-slip (manual generator)"
echo
echo "Transfer to Kubuntu system:"
echo "  scp dist/packing-slip-watcher user@kubuntu:/path/to/destination/"
echo "  scp Logo.png user@kubuntu:/path/to/destination/"
echo

# Make executables
chmod +x dist/packing-slip-watcher
chmod +x dist/generate-packing-slip

echo "Executables are ready to transfer!"

