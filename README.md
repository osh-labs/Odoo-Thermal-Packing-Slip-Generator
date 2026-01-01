# Odoo Thermal Packing Slip Generator

Automatic packing slip generator for Odoo. A workaround for Odoo online systems that lack customizable delivery slip generation. Monitors downloads folder for Odoo delivery slip PDFs and automatically generates and prints 4x6" packing labels with custom formatting and branding.

## Features

- Auto-detects delivery slip PDFs in Downloads folder
- Extracts recipient and item information from Odoo delivery slips
- Generates professional 4x6" labels with company logo
- Auto-prints to default printer (optional)
- Multi-page PDF support for large orders
- Multi-label support (splits items across multiple labels if needed)
- Filters out shipping line items automatically
- Designed for Linux (tested on Kubuntu)

## Tested Hardware

- Printer: Offnova 4B-2054N thermal printer (203 DPI)
- Connection: USB
- Driver: Manufacturer-supplied Linux driver
- Print system: CUPS

## Installation on Linux

**Two installation options:**
- **Option A: Automated installer** - Use `install_kubuntu.sh` (Quick, recommended)
- **Option B: Manual installation** - Follow steps below (Better for understanding/customization)

---

### Option A: Automated Installation (Recommended)

```bash
cd ~/packing-slip-generator
chmod +x install_kubuntu.sh
./install_kubuntu.sh
```

This will automatically:
- Copy files to `~/packing-slip-generator`
- Set up the virtual environment
- Install all dependencies
- Create and enable the systemd service
- Configure auto-start on login

**For updates:** Simply run the installer again. It will:
- Detect the existing installation
- Stop the service during update
- Update all files and dependencies
- Restart the service automatically

Skip to [Step 6](#step-6-configure-printer-if-not-already-set-up) after running the installer.

---

### Option B: Manual Installation

### Step 1: Transfer Files

From your Windows machine, transfer the entire folder to the Kubuntu system:

```powershell
# Using SCP (replace 'user' and 'kubuntu-ip' with actual values)
scp -r "c:\Users\SIGINT\Nextcloud2\SE Expedition Medical\Retail Storefront\Warehouse printing app" user@kubuntu-ip:~/packing-slip-generator
```

Or use WinSCP, FileZilla, or another file transfer tool.

### Step 2: Install Dependencies

On the Kubuntu machine, open a terminal:

```bash
cd ~/packing-slip-generator

# Create a virtual environment
python3 -m venv venv

# Activate the virtual environment
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt
```

### Step 3: Test the Application

Test that everything works before setting up auto-start:

```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Run the watcher (press Ctrl+C to stop)
python auto_packing_slip.py
```

The watcher should start and display:
```
Packing Slip Auto-Generator
Watching: /home/username/Downloads
Auto-print: Enabled
```

Press Ctrl+C to stop the test.

### Step 4: Set Up Auto-Start on Login

Create a systemd service so the watcher starts automatically:

```bash
# Create systemd user directory
mkdir -p ~/.config/systemd/user/

# Create service file
nano ~/.config/systemd/user/packing-slip-watcher.service
```

Paste this content (replace YOUR_USERNAME with your actual username):

```ini
[Unit]
Description=Packing Slip Auto-Generator

[Service]
Type=simple
WorkingDirectory=/home/YOUR_USERNAME/packing-slip-generator
ExecStart=/home/YOUR_USERNAME/packing-slip-generator/venv/bin/python /home/YOUR_USERNAME/packing-slip-generator/auto_packing_slip.py
Restart=always

[Install]
WantedBy=default.target
```

Save and exit (Ctrl+X, then Y, then Enter).

### Step 5: Enable and Start the Service

```bash
# Reload systemd
systemctl --user daemon-reload

# Enable auto-start on login
systemctl --user enable packing-slip-watcher

# Start the service now
systemctl --user start packing-slip-watcher

# Check status (should show "active (running)" in green)
systemctl --user status packing-slip-watcher
```

You should see output like:
```
● packing-slip-watcher.service - Packing Slip Auto-Generator
   Loaded: loaded
   Active: active (running)
```

You should see "Active: active (running)" in green.

### Step 6: Configure Printer (if not already set up)

```bash
# Install CUPS if not installed
sudo apt install cups system-config-printer

# Find available printers
lpstat -p -d

# Set default printer (replace PrinterName with your printer)
lpadmin -d "PrinterName"

# Test print
lpr Logo.png
```

---

## Installation Complete!

The packing slip generator is now:
- Running in the background
- Monitoring ~/Downloads for delivery slip PDFs
- Will auto-start on every login

## Updating

To update to a new version:

1. Transfer the updated files to the Kubuntu system
2. Run the installer again:
   ```bash
   cd ~/packing-slip-generator
   ./install_kubuntu.sh
   ```

The installer will automatically:
- Detect the existing installation
- Stop the running service
- Update all files and dependencies
- Restart the service

No manual service management needed!

## Usage

### How It Works

Once the service is running, no user interaction is needed!

**Automatic Process:**
1. Download delivery slip PDF from Odoo (must have "Delivery Slip" in filename)
2. PDF is saved to Downloads folder
3. Watcher detects the new file within 2 seconds
4. Packing slip labels are automatically generated as PNG files
5. Labels are automatically printed to default printer

### Service Management Commands

```bash
# Check if watcher is running
systemctl --user status packing-slip-watcher

# Stop the watcher
systemctl --user stop packing-slip-watcher

# Start the watcher
systemctl --user start packing-slip-watcher

# Restart the watcher (after config changes)
systemctl --user restart packing-slip-watcher

# Disable auto-start on login
systemctl --user disable packing-slip-watcher

# View real-time logs
journalctl --user -u packing-slip-watcher -f
```

### Manual Mode (Generate from specific PDF)

If you need to manually generate a label from a PDF:

```bash
cd ~/packing-slip-generator
source venv/bin/activate
python label_generator.py
```

## Configuration

To change settings, edit `auto_packing_slip.py`:

```bash
cd ~/packing-slip-generator
nano auto_packing_slip.py
```

Available settings (near top of file):
- `DOWNLOADS_DIR` - Folder to monitor (default: `~/Downloads`)
- `AUTO_PRINT` - Enable/disable automatic printing (default: `True`)
- `LOGO_PATH` - Path to company logo image

After making changes, restart the service:
```bash
systemctl --user restart packing-slip-watcher
```
Troubleshooting

### Watcher not detecting files
```bash
# Check if service is running
systemctl --user status packing-slip-watcher

# View real-time logs
journalctl --user -u packing-slip-watcher -f

# Verify Downloads folder path
ls ~/Downloads
```

### Printing not working
```bash
# Verify printer is set as default
lpstat -d

# Test manual print
cd ~/packing-slip-generator
lpr Logo.png

# Check if AUTO_PRINT is enabled in auto_packing_slip.py
grep AUTO_PRINT auto_packing_slip.py
```

### PDF not being processed
- Verify filename contains "Delivery Slip" (case-insensitive)
- Check file is actually in ~/Downloads folder
- Wait 2-3 seconds after download completes
- Check logs: `journalctl --user -u packing-slip-watcher -n 50`

### Generated labels not printing
- Check if labels are being generated (look for PackingSlip_*.png files)
- Verify printer is online: `lpstat -p`
- Try manual print: `lpr PackingSlip_S00199.png`
- Set AUTO_PRINT to False to only generate (not print) for testing

## Uninstallation

### Automated Uninstallation (Recommended)

```bash
cd ~/packing-slip-generator
chmod +x uninstall_kubuntu.sh
./uninstall_kubuntu.sh
```

The uninstaller will:
- Stop and disable the systemd service
- Remove the service file and desktop entry
- Ask for confirmation before removing application files
- Clean up all installed components

### Manual Uninstallation

If you prefer to uninstall manually:

```bash
# Stop and disable service
systemctl --user stop packing-slip-watcher
systemctl --user disable packing-slip-watcher

# Remove service file
rm ~/.config/systemd/user/packing-slip-watcher.service

# Remove desktop entry
rm ~/.local/share/applications/packing-slip-watcher.desktop

# Reload systemd
systemctl --user daemon-reload

# Remove application folder
rm -rf ~/packing-slip-generator
```

## 
### Troubleshooting Printer Issues
```bash
# Check printer status
lpstat -t

# View print queue
lpq

# Cancel print jobs
lprm -

# Restart CUPS service
sudo systemctl restart cups

```bash
./build_linux.sh
```

Executables will be in the `dist/` folder.

## Printer Setup

### Windows
- Set default printer in Windows Settings
- Labels will automatically print to default printer

### Linux (CUPS)
```bash
# Find printer name
lpstat -p -d

# Set default printer
lpadmin -d "PrinterName"
```

## Requirements

- Python 3.8+
- Linux OS (tested on Kubuntu 24.04)
- CUPS printing system
- For auto-print: Configured thermal or standard printer
- For logo: Logo.png file in application directory

### Tested Printer Configuration

- **Model**: Offnova 4B-2054N (4BARCODE 4B-2054N)
- **Resolution**: 203 DPI
- **Label Size**: 4" x 6" (102mm x 152mm)
- **Connection**: USB
- **Driver**: Manufacturer-supplied Linux driver (.ppd file)
- **Print System**: CUPS

Other 203 DPI thermal printers should work with similar configurations.

## Contributing

Contributions are welcome! Please open an issue or submit a pull request.

## License

Licensed under GPL-3.0-or-later. See LICENSE for full text.

## Attribution

Created by Chris Lee (OSH-labs).
