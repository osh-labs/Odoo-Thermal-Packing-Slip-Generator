# Project: Odoo Thermal Packing Slip Generator
# Created by Chris Lee (OSH-labs)
# License: GPL-3.0-or-later
"""
PDF Parser for Delivery Slips
Extracts recipient information and line items from Odoo delivery slip PDFs.
"""

import pdfplumber
import re
from typing import Dict, List, Optional


class DeliverySlipParser:
    """Parser for extracting data from delivery slip PDFs."""
    
    def __init__(self, pdf_path: str):
        """Initialize parser with PDF path."""
        self.pdf_path = pdf_path
        self.text = ""
        self.lines = []
        
    def parse(self) -> Dict:
        """Parse the PDF and return structured data."""
        with pdfplumber.open(self.pdf_path) as pdf:
            # Extract text from all pages
            all_text = []
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    all_text.append(page_text)
            
            self.text = '\n'.join(all_text)
            self.lines = [line.strip() for line in self.text.split('\n')]
        
        return {
            'recipient': self.extract_recipient(),
            'order': self.extract_order_details(),
            'items': self.extract_line_items()
        }
    
    def extract_recipient(self) -> Dict:
        """Extract recipient/delivery address information."""
        recipient = {
            'name': '',
            'address_line1': '',
            'address_line2': '',
            'city': '',
            'state': '',
            'zip': '',
            'country': '',
            'phone': ''
        }
        
        # Find "Delivery Address:" marker
        try:
            delivery_idx = next(i for i, line in enumerate(self.lines) if 'Delivery Address:' in line)
            
            # Extract recipient info (next ~6 lines after marker)
            info_lines = []
            for i in range(delivery_idx + 1, min(delivery_idx + 8, len(self.lines))):
                line = self.lines[i].strip()
                # Stop at empty line or next section
                if not line or line.startswith('WH/OUT/') or line.startswith('Order'):
                    break
                info_lines.append(line)
            
            # Parse the info lines
            if len(info_lines) >= 1:
                recipient['name'] = info_lines[0]
            
            if len(info_lines) >= 2:
                recipient['address_line1'] = info_lines[1]
            
            # City, State ZIP line (e.g., "Lexington KY 40508")
            if len(info_lines) >= 3:
                city_state_zip = info_lines[2]
                # Parse "City ST ZIP" format
                match = re.match(r'(.+?)\s+([A-Z]{2})\s+(\d{5}(?:-\d{4})?)', city_state_zip)
                if match:
                    recipient['city'] = match.group(1)
                    recipient['state'] = match.group(2)
                    recipient['zip'] = match.group(3)
                else:
                    recipient['address_line2'] = city_state_zip
            
            # Country
            if len(info_lines) >= 4:
                if info_lines[3] in ['United States', 'USA', 'US']:
                    recipient['country'] = info_lines[3]
            
            # Phone number (might have icon/spacing issues)
            # Look for phone pattern in remaining lines
            for line in info_lines:
                phone_match = re.search(r'(\d{10})', line)
                if phone_match:
                    phone = phone_match.group(1)
                    # Format as (XXX) XXX-XXXX
                    recipient['phone'] = f"({phone[:3]}) {phone[3:6]}-{phone[6:]}"
                    break
                    
        except (StopIteration, IndexError) as e:
            print(f"Warning: Could not fully parse recipient info: {e}")
        
        return recipient
    
    def extract_order_details(self) -> Dict:
        """Extract order number, date, carrier, etc."""
        order = {
            'order_number': '',
            'reference': '',
            'date': '',
            'carrier': '',
            'weight': ''
        }
        
        # Find WH/OUT reference
        for line in self.lines:
            if line.startswith('WH/OUT/'):
                order['reference'] = line.strip()
                break
        
        # Look for order details in table-like structure
        # Format: "S00199 12/31/2025 13:44:12 USPS Padded Envelope 0.29 lb"
        for line in self.lines:
            # Look for order number pattern (S followed by digits)
            order_match = re.search(r'(S\d+)\s+(\d{1,2}/\d{1,2}/\d{4})', line)
            if order_match:
                order['order_number'] = order_match.group(1)
                order['date'] = order_match.group(2)
                
                # Extract carrier and weight from same line
                carrier_match = re.search(r'(USPS|FedEx|UPS|DHL)\s+([^0-9]+)\s+(\d+\.\d+\s*lb)', line, re.IGNORECASE)
                if carrier_match:
                    order['carrier'] = f"{carrier_match.group(1)} {carrier_match.group(2).strip()}"
                    order['weight'] = carrier_match.group(3)
                break
        
        return order
    
    def extract_line_items(self) -> List[Dict]:
        """Extract product line items with SKU, name, and quantity."""
        items = []
        
        # Find "Product" header line
        try:
            product_header_idx = next(i for i, line in enumerate(self.lines) 
                                     if line.startswith('Product') and 'Ordered' in line)
            
            # Parse items starting after header
            for i in range(product_header_idx + 1, len(self.lines)):
                line = self.lines[i].strip()
                
                # Skip empty lines, page footers, but continue parsing
                if not line:
                    continue
                
                # Skip page footers/headers but keep parsing
                if line.startswith('(') or line.startswith('http') or line.startswith('Page ') or 'Page' in line and 'of' in line:
                    continue
                
                # Skip if we hit the "Product" header again (next page)
                if line.startswith('Product') and 'Ordered' in line:
                    continue
                
                # Parse item line format: "[SKU] Product Name 1.00 Units 1.00 Units"
                # or "Product Name 1.00 Units 1.00 Units"
                
                # Extract SKU if present (in brackets)
                sku = ''
                product_name = line
                sku_match = re.match(r'\[([^\]]+)\]\s+(.+)', line)
                if sku_match:
                    sku = sku_match.group(1)
                    product_name = sku_match.group(2)
                
                # Extract quantity (ordered) and product name
                # Pattern: "Product Name 1.00 Units 1.00 Units"
                qty_pattern = r'(.+?)\s+(\d+\.?\d*)\s+Units\s+\d+\.?\d*\s+Units'
                match = re.match(qty_pattern, product_name)
                
                if match:
                    product_name = match.group(1).strip()
                    quantity = float(match.group(2))
                    
                    # Skip shipping line items (optional)
                    if 'Shipping' not in product_name or True:  # Include all for now
                        items.append({
                            'sku': sku,
                            'product': product_name,
                            'quantity': quantity,
                            'uom': 'Units'
                        })
                else:
                    # Fallback: try to extract at least the product name
                    # Remove trailing "Units" patterns
                    clean_name = re.sub(r'\s+\d+\.?\d*\s+Units.*$', '', product_name)
                    if clean_name and sku:
                        items.append({
                            'sku': sku,
                            'product': clean_name.strip(),
                            'quantity': 1.0,
                            'uom': 'Units'
                        })
                        
        except (StopIteration, IndexError) as e:
            print(f"Warning: Could not parse line items: {e}")
        
        return items


def parse_delivery_slip(pdf_path: str) -> Dict:
    """
    Convenience function to parse a delivery slip PDF.
    
    Args:
        pdf_path: Path to the delivery slip PDF file
        
    Returns:
        Dictionary containing recipient, order, and items data
    """
    parser = DeliverySlipParser(pdf_path)
    return parser.parse()


if __name__ == "__main__":
    # Test the parser
    pdf_path = r"c:\Users\SIGINT\Nextcloud2\SE Expedition Medical\Retail Storefront\Warehouse printing app\Delivery Slip sample.pdf"
    
    print("=" * 80)
    print("PARSING DELIVERY SLIP PDF")
    print("=" * 80)
    
    data = parse_delivery_slip(pdf_path)
    
    print("\n--- RECIPIENT INFO ---")
    for key, value in data['recipient'].items():
        print(f"{key:20s}: {value}")
    
    print("\n--- ORDER DETAILS ---")
    for key, value in data['order'].items():
        print(f"{key:20s}: {value}")
    
    print("\n--- LINE ITEMS ---")
    print(f"Total items: {len(data['items'])}\n")
    for i, item in enumerate(data['items'], 1):
        print(f"Item {i}:")
        print(f"  SKU: {item['sku']}")
        print(f"  Product: {item['product']}")
        print(f"  Quantity: {item['quantity']} {item['uom']}")
        print()
    
    print("=" * 80)
    print("PARSING COMPLETE")
    print("=" * 80)
