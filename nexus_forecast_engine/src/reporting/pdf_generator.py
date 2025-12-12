from fpdf import FPDF
import pandas as pd
from datetime import datetime
import os

class PrepListGenerator(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 15)
        self.cell(0, 10, 'Nexus AI - Daily Kitchen Prep List', 0, 1, 'C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

    def create_report(self, predictions: pd.DataFrame, date: str, output_path: str):
        self.add_page()
        self.set_font('Arial', '', 12)
        
        # Subheader
        self.cell(0, 10, f"Target Date: {date}", 0, 1, 'L')
        self.ln(5)
        
        # Table Header
        self.set_font('Arial', 'B', 12)
        self.set_fill_color(200, 220, 255) # Light Blue
        self.cell(40, 10, 'Item ID', 1, 0, 'C', 1)
        self.cell(80, 10, 'Item Name', 1, 0, 'C', 1)
        self.cell(40, 10, 'Forecast Qty', 1, 0, 'C', 1)
        self.cell(30, 10, 'Check', 1, 1, 'C', 1) # Checkbox column
        
        # Table Body
        self.set_font('Arial', '', 11)
        for _, row in predictions.iterrows():
            qty = row['predicted_qty']
            
            # Highlight High Prep Items (Bold if > 50)
            if qty > 50:
                self.set_font('Arial', 'B', 11)
            else:
                self.set_font('Arial', '', 11)
                
            self.cell(40, 10, str(row['item_id']), 1)
            self.cell(80, 10, str(row['item_name'])[:35], 1) # Truncate long names
            self.cell(40, 10, str(qty), 1, 0, 'C')
            self.cell(30, 10, '[   ]', 1, 1, 'C') # Empty box for staff to check off
            
        # Save
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        self.output(output_path)
        print(f"📄 PDF Report generated: {output_path}")