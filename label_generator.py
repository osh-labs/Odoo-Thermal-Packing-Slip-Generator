# Project: Odoo Thermal Packing Slip Generator
# Created by Chris Lee (OSH-labs)
# License: GPL-3.0-or-later
"""
Label Generator for 4x6 Packing Slips
Generates PNG images for thermal printer labels from delivery slip data.
"""

from PIL import Image, ImageDraw, ImageFont
from typing import List, Dict, Tuple
import textwrap
import os
from pathlib import Path


class LabelGenerator:
    """Generates 4x6" packing slip labels as PNG images."""
    
    # Label dimensions - Create slightly oversized to compensate for printer margins
    # Reduced bleed area to prevent cutoff
    LABEL_WIDTH = 860   # ~4.24 inches * 203 DPI (extra 0.24" for bleed)
    LABEL_HEIGHT = 1268 # ~6.25 inches * 203 DPI (extra 0.25" for bleed)
    DPI = 203
    
    # Smaller margins since we have bleed area
    MARGIN = 25  # pixels (~0.12 inches at 203 DPI)
    LINE_SPACING = 6
    SECTION_SPACING = 15
    
    # Font sizes (reduced by 25% to prevent overlap)
    FONT_SIZE_HEADER = 36
    FONT_SIZE_TITLE = 27
    FONT_SIZE_NORMAL = 24
    FONT_SIZE_SMALL = 21
    FONT_SIZE_FOOTER = 18
    
    # Maximum lines per label (including wrapped lines)
    MAX_LINES_PER_LABEL = 20
    
    def __init__(self, logo_path: str = None):
        """Initialize label generator."""
        self.logo_path = logo_path
        self.logo = None
        
        # Load logo if provided
        if logo_path and os.path.exists(logo_path):
            try:
                self.logo = Image.open(logo_path)
                # Resize logo to fit in header
                logo_height = 80
                aspect_ratio = self.logo.width / self.logo.height
                logo_width = int(logo_height * aspect_ratio)
                self.logo = self.logo.resize((logo_width, logo_height), Image.Resampling.LANCZOS)
            except Exception as e:
                print(f"Warning: Could not load logo: {e}")
                self.logo = None
        
        # Try to load fonts (fallback to default if not available)
        self.fonts = self._load_fonts()
    
    def _load_fonts(self) -> Dict:
        """Load fonts for different sizes."""
        fonts = {}
        # Linux font paths
        font_names = [
            '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
            '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
            '/usr/share/fonts/truetype/ubuntu/Ubuntu-B.ttf',
            '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
            '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
            'DejaVuSans-Bold.ttf',
            'LiberationSans-Bold.ttf',
        ]
        
        for size_name, size in [
            ('header', self.FONT_SIZE_HEADER),
            ('title', self.FONT_SIZE_TITLE),
            ('normal', self.FONT_SIZE_NORMAL),
            ('small', self.FONT_SIZE_SMALL),
            ('footer', self.FONT_SIZE_FOOTER)
        ]:
            font = None
            for font_name in font_names:
                try:
                    font = ImageFont.truetype(font_name, size)
                    break
                except Exception as e:
                    continue
            
            if font is None:
                # Fallback to default font
                print(f"WARNING: Could not load TrueType font for {size_name}")
                print("Install fonts: sudo apt install fonts-dejavu fonts-liberation")
                font = ImageFont.load_default()
            
            fonts[size_name] = font
        
        return fonts
    
    def generate_labels(self, data: Dict, output_prefix: str = "label") -> List[str]:
        """
        Generate one or more labels from parsed delivery slip data.
        
        Args:
            data: Dictionary with 'recipient', 'order', and 'items' keys
            output_prefix: Prefix for output files (e.g., "label" -> "label_001.png")
            
        Returns:
            List of generated file paths
        """
        # Filter out shipping items
        items = [item for item in data['items'] if 'shipping' not in item['product'].lower()]
        order_number = data['order'].get('order_number', 'UNKNOWN')
        
        # Split items into pages based on line count (including wrapped lines)
        labels_data = self._split_items_by_lines(items)
        total_labels = len(labels_data)
        
        output_files = []
        
        for label_num, label_items in enumerate(labels_data, 1):
            # Generate label with order number in filename
            if total_labels > 1:
                output_file = f"PackingSlip_{order_number}_{label_num}.png"
            else:
                output_file = f"PackingSlip_{order_number}.png"
            
            self._generate_single_label(
                data['recipient'],
                data['order'],
                label_items,
                label_num,
                total_labels,
                output_file
            )
            output_files.append(output_file)
        
        return output_files
    
    def _split_items_by_lines(self, items: List[Dict]) -> List[List[Dict]]:
        """Split items into pages based on line count, accounting for wrapped lines."""
        if not items:
            return [[]]
        
        # Create temporary draw context to measure text wrapping
        temp_img = Image.new('RGB', (self.LABEL_WIDTH, self.LABEL_HEIGHT), 'white')
        temp_draw = ImageDraw.Draw(temp_img)
        
        product_col_x = self.MARGIN
        qty_col_x = self.LABEL_WIDTH - self.MARGIN - 80
        max_width = qty_col_x - product_col_x - 20
        
        labels_data = []
        current_label_items = []
        current_line_count = 0
        
        for item in items:
            # Calculate how many lines this item will take
            product_text = item['product']
            wrapped_lines = self._wrap_text(temp_draw, product_text, max_width, self.fonts['small'])
            lines_needed = len(wrapped_lines)
            
            # Check if adding this item would exceed the line limit
            if current_line_count + lines_needed > self.MAX_LINES_PER_LABEL and current_label_items:
                # Start a new label
                labels_data.append(current_label_items)
                current_label_items = [item]
                current_line_count = lines_needed
            else:
                # Add to current label
                current_label_items.append(item)
                current_line_count += lines_needed
        
        # Add the last label if it has items
        if current_label_items:
            labels_data.append(current_label_items)
        
        return labels_data if labels_data else [[]]
    
    def _generate_single_label(
        self,
        recipient: Dict,
        order: Dict,
        items: List[Dict],
        label_num: int,
        total_labels: int,
        output_file: str
    ):
        """Generate a single label PNG."""
        # Create blank white image
        img = Image.new('RGB', (self.LABEL_WIDTH, self.LABEL_HEIGHT), 'white')
        draw = ImageDraw.Draw(img)
        
        y = self.MARGIN
        
        # Header with logo
        y = self._draw_header(draw, y)
        y += self.SECTION_SPACING
        
        # Recipient info
        y = self._draw_recipient(draw, recipient, y)
        y += self.SECTION_SPACING
        
        # Order details
        y = self._draw_order_details(draw, order, y)
        y += self.SECTION_SPACING
        
        # Items list
        y = self._draw_items(draw, items, y)
        
        # Footer with page numbers
        self._draw_footer(draw, label_num, total_labels)
        
        # Save with 203 DPI metadata
        img.save(output_file, 'PNG', dpi=(self.DPI, self.DPI))
        print(f"Generated: {output_file}")
    
    def _draw_header(self, draw: ImageDraw, y: int) -> int:
        """Draw header with logo."""
        if self.logo:
            # Center logo
            x = (self.LABEL_WIDTH - self.logo.width) // 2
            # Paste logo (need to use alpha channel if available)
            if self.logo.mode in ('RGBA', 'LA'):
                # Create a temporary image to paste with transparency
                temp_img = Image.new('RGB', (self.LABEL_WIDTH, self.LABEL_HEIGHT), 'white')
                temp_img.paste(self.logo, (x, y), self.logo)
                draw._image.paste(temp_img.crop((0, y, self.LABEL_WIDTH, y + self.logo.height)), (0, y))
            else:
                draw._image.paste(self.logo, (x, y))
            y += self.logo.height + 10
            
            # Add "Delivery Slip" header below logo
            header_text = "Delivery Slip"
            bbox = draw.textbbox((0, 0), header_text, font=self.fonts['header'])
            text_width = bbox[2] - bbox[0]
            x = (self.LABEL_WIDTH - text_width) // 2
            draw.text((x, y), header_text, fill='black', font=self.fonts['header'])
            y += self.FONT_SIZE_HEADER + 8
        else:
            # Draw company name as text
            company_name = "Southeast Expedition Medical, LLC"
            bbox = draw.textbbox((0, 0), company_name, font=self.fonts['header'])
            text_width = bbox[2] - bbox[0]
            x = (self.LABEL_WIDTH - text_width) // 2
            draw.text((x, y), company_name, fill='black', font=self.fonts['header'])
            y += self.FONT_SIZE_HEADER + 8
        
        # Draw horizontal line under header
        draw.line([(self.MARGIN, y), (self.LABEL_WIDTH - self.MARGIN, y)], fill='black', width=2)
        y += 8
        
        return y
    
    def _draw_recipient(self, draw: ImageDraw, recipient: Dict, y: int) -> int:
        """Draw recipient information."""
        x = self.MARGIN
        
        # "SHIP TO:" title
        draw.text((x, y), "SHIP TO:", fill='black', font=self.fonts['title'])
        y += self.FONT_SIZE_TITLE + self.LINE_SPACING
        
        # Name
        draw.text((x, y), recipient['name'], fill='black', font=self.fonts['normal'])
        y += self.FONT_SIZE_NORMAL + self.LINE_SPACING
        
        # Address line 1
        if recipient['address_line1']:
            draw.text((x, y), recipient['address_line1'], fill='black', font=self.fonts['normal'])
            y += self.FONT_SIZE_NORMAL + self.LINE_SPACING
        
        # Address line 2 (if exists)
        if recipient['address_line2']:
            draw.text((x, y), recipient['address_line2'], fill='black', font=self.fonts['normal'])
            y += self.FONT_SIZE_NORMAL + self.LINE_SPACING
        
        # City, State ZIP
        city_state_zip = f"{recipient['city']}, {recipient['state']} {recipient['zip']}"
        draw.text((x, y), city_state_zip, fill='black', font=self.fonts['normal'])
        y += self.FONT_SIZE_NORMAL + self.LINE_SPACING
        
        # Phone
        if recipient['phone']:
            draw.text((x, y), f"Phone: {recipient['phone']}", fill='black', font=self.fonts['small'])
            y += self.FONT_SIZE_SMALL + self.LINE_SPACING
        
        return y
    
    def _draw_order_details(self, draw: ImageDraw, order: Dict, y: int) -> int:
        """Draw order details."""
        x = self.MARGIN
        
        # Order number and date
        order_info = f"Order: {order['order_number']}  |  Date: {order['date']}"
        draw.text((x, y), order_info, fill='black', font=self.fonts['small'])
        y += self.FONT_SIZE_SMALL + self.LINE_SPACING
        
        # Reference
        if order['reference']:
            ref_info = f"Ref: {order['reference']}"
            draw.text((x, y), ref_info, fill='black', font=self.fonts['small'])
            y += self.FONT_SIZE_SMALL + self.LINE_SPACING
        
        return y
    
    def _draw_items(self, draw: ImageDraw, items: List[Dict], y: int) -> int:
        """Draw items list."""
        x = self.MARGIN
        
        # Items header
        draw.text((x, y), "ITEMS:", fill='black', font=self.fonts['normal'])
        y += self.FONT_SIZE_NORMAL + self.LINE_SPACING
        
        # Draw underline
        draw.line([(x, y), (self.LABEL_WIDTH - self.MARGIN, y)], fill='black', width=2)
        y += 5 + self.LINE_SPACING
        
        # Column headers (Product and Quantity only)
        product_col_x = x
        qty_col_x = self.LABEL_WIDTH - self.MARGIN - 80  # Qty column position
        
        draw.text((product_col_x, y), "Product", fill='gray', font=self.fonts['small'])
        draw.text((qty_col_x, y), "Qty", fill='gray', font=self.fonts['small'])
        y += self.FONT_SIZE_SMALL + self.LINE_SPACING + 5
        
        # List items
        for i, item in enumerate(items, 1):
            # Product name column
            product_text = item['product']
            
            # Wrap long product names
            max_width = qty_col_x - product_col_x - 20  # Space between product and qty
            wrapped_lines = self._wrap_text(draw, product_text, max_width, self.fonts['small'])
            
            # Draw product name (first line)
            first_line = wrapped_lines[0] if wrapped_lines else product_text
            draw.text((product_col_x, y), first_line, fill='black', font=self.fonts['small'])
            
            # Draw quantity on same line
            qty_text = f"{int(item['quantity']) if item['quantity'].is_integer() else item['quantity']}"
            draw.text((qty_col_x, y), qty_text, fill='black', font=self.fonts['small'])
            y += self.FONT_SIZE_SMALL + self.LINE_SPACING
            
            # Draw remaining wrapped lines (indented under product column)
            for line in wrapped_lines[1:]:
                draw.text((product_col_x, y), line, fill='black', font=self.fonts['small'])
                y += self.FONT_SIZE_SMALL + self.LINE_SPACING
            
            y += 5  # Extra spacing between items
        
        return y
    
    def _wrap_text(self, draw: ImageDraw, text: str, max_width: int, font) -> List[str]:
        """Wrap text to fit within max_width."""
        words = text.split()
        lines = []
        current_line = []
        
        for word in words:
            test_line = ' '.join(current_line + [word])
            bbox = draw.textbbox((0, 0), test_line, font=font)
            width = bbox[2] - bbox[0]
            
            if width <= max_width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                    current_line = [word]
                else:
                    # Single word is too long, force it on its own line
                    lines.append(word)
                    current_line = []
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return lines if lines else [text]
    
    def _draw_footer(self, draw: ImageDraw, label_num: int, total_labels: int):
        """Draw footer with page numbers."""
        footer_text = f"Label {label_num} of {total_labels}"
        
        # Calculate text size and position (centered, higher to avoid printer margin)
        bbox = draw.textbbox((0, 0), footer_text, font=self.fonts['footer'])
        text_width = bbox[2] - bbox[0]
        x = (self.LABEL_WIDTH - text_width) // 2
        y = self.LABEL_HEIGHT - 80 - self.FONT_SIZE_FOOTER  # Keep away from bottom margin
        
        # Draw separator line
        line_y = y - 15
        draw.line([(self.MARGIN, line_y), (self.LABEL_WIDTH - self.MARGIN, line_y)], fill='gray', width=1)
        
        # Draw footer text
        draw.text((x, y), footer_text, fill='gray', font=self.fonts['footer'])


def generate_labels_from_pdf(pdf_path: str, output_prefix: str = "label", logo_path: str = None) -> List[str]:
    """
    Convenience function to generate labels directly from a PDF.
    
    Args:
        pdf_path: Path to delivery slip PDF
        output_prefix: Prefix for output files
        logo_path: Path to company logo image
        
    Returns:
        List of generated label file paths
    """
    from pdf_parser import parse_delivery_slip
    
    # Parse PDF
    print("Parsing delivery slip...")
    data = parse_delivery_slip(pdf_path)
    
    # Generate labels
    print(f"Generating labels ({len(data['items'])} items)...")
    generator = LabelGenerator(logo_path)
    output_files = generator.generate_labels(data, output_prefix)
    
    print(f"\nSuccess! Generated {len(output_files)} label(s):")
    for file in output_files:
        print(f"  - {file}")
    
    return output_files


if __name__ == "__main__":
    # Test the label generator
    workspace_dir = Path(__file__).parent
    pdf_path = workspace_dir / "Delivery Slip sample.pdf"
    logo_path = workspace_dir / "Logo.png"
    
    if not pdf_path.exists():
        print(f"ERROR: PDF file not found at: {pdf_path}")
    else:
        # Check for logo
        if not logo_path.exists():
            print(f"Warning: Logo not found at {logo_path}, will use text header")
            logo_path = None
        
        # Generate labels
        generate_labels_from_pdf(str(pdf_path), "packing_slip", str(logo_path) if logo_path else None)
