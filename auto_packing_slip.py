#!/usr/bin/env python3
# Project: Odoo Thermal Packing Slip Generator
# Created by Chris Lee (OSH-labs)
# License: GPL-3.0-or-later
"""
Odoo Thermal Packing Slip Generator
Watches Downloads folder for delivery slip PDFs and auto-generates/prints labels.
"""

import time
import subprocess
import sys
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from label_generator import generate_labels_from_pdf

# Configuration
DOWNLOADS_DIR = Path.home() / "Downloads"
WORKSPACE_DIR = Path(__file__).parent
LOGO_PATH = WORKSPACE_DIR / "Logo.png"

# Set to True to auto-print, False to only generate
AUTO_PRINT = True


class DeliverySlipHandler(FileSystemEventHandler):
    """Handler for detecting and processing delivery slip PDFs."""
    
    def on_created(self, event):
        """Called when a new file is created in the downloads folder."""
        if event.is_directory:
            return
        
        filepath = Path(event.src_path)
        
        # Only process PDFs with "Delivery Slip" in the filename
        if filepath.suffix.lower() != '.pdf':
            return
        
        if 'delivery slip' not in filepath.name.lower():
            return
        
        print(f"\n{'='*60}")
        print(f"📦 New delivery slip detected: {filepath.name}")
        print(f"{'='*60}")
        
        # Wait for file to finish downloading
        time.sleep(2)
        
        try:
            # Generate packing slip labels
            print("Generating packing slip labels...")
            labels = generate_labels_from_pdf(
                str(filepath), 
                logo_path=str(LOGO_PATH) if LOGO_PATH.exists() else None
            )
            
            if AUTO_PRINT:
                # Auto-print each label
                for label in labels:
                    print(f"Printing {label}...")
                    self._print_label(label)
                
                print("✓ Labels printed successfully!")
            else:
                print("✓ Labels generated successfully!")
                for label in labels:
                    print(f"  - {label}")
            
        except Exception as e:
            print(f"✗ Error processing delivery slip: {e}")
            import traceback
            traceback.print_exc()
    
    def _print_label(self, label_path: str):
        """Print a label file using lpr (Linux)."""
        label_path = Path(label_path)
        
        if not label_path.exists():
            print(f"Warning: Label file not found: {label_path}")
            return
        
        # Linux - use lpr
        try:
            subprocess.run(['lpr', str(label_path)], check=True)
        except subprocess.CalledProcessError as e:
            print(f"Print error: {e}")
            print("Make sure CUPS is installed and printer is configured")
        except FileNotFoundError:
            print("lpr command not found. Install CUPS: sudo apt install cups")


def main():
    """Start watching the downloads folder."""
    print("=" * 60)
    print("🚀 Packing Slip Auto-Generator")
    print("=" * 60)
    print(f"Watching: {DOWNLOADS_DIR}")
    print(f"Auto-print: {'✓ Enabled' if AUTO_PRINT else '✗ Disabled'}")
    print(f"Logo: {'✓ Found' if LOGO_PATH.exists() else '✗ Not found'}")
    print("=" * 60)
    print("\nWaiting for delivery slip PDFs...")
    print("(Files must contain 'Delivery Slip' in the filename)")
    print("\nPress Ctrl+C to stop\n")
    
    # Verify downloads directory exists
    if not DOWNLOADS_DIR.exists():
        print(f"Error: Downloads directory not found: {DOWNLOADS_DIR}")
        sys.exit(1)
    
    # Set up file watcher
    event_handler = DeliverySlipHandler()
    observer = Observer()
    observer.schedule(event_handler, str(DOWNLOADS_DIR), recursive=False)
    observer.start()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\nStopping watcher...")
        observer.stop()
    
    observer.join()
    print("Watcher stopped.")


if __name__ == "__main__":
    main()
