import sys
import os
from fpdf import FPDF

# Path Setup
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from nexus_genai_copilot.src.ingestion.indexer import KnowledgeIndexer

def generate_dummy_manual(path):
    """Creates a fake Restaurant SOP PDF."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    
    content = """
    NEXUS POS OPERATIONS MANUAL
    ===========================
    
    1. VOIDING TRANSACTIONS
    To void a transaction, a Manager Key Card is required. 
    Steps:
    - Tap 'Functions' on the main screen.
    - Select 'Void Order'.
    - Swipe the Manager Card.
    - Enter the reason code (1=Mistake, 2=Customer Left).
    Note: Voids over $50 require Regional Manager approval.

    2. OPENING THE REGISTER
    The register must be counted before every shift. 
    Ensure the float is exactly $200.
    If the float is short, log it in the discrepancy binder immediately.

    3. CLOSING THE KITCHEN
    - Turn off the Fryers at 10:30 PM.
    - Filter the oil using the red machine.
    - Wipe down all stainless steel surfaces with Sanitizer Solution #4.
    """
    
    pdf.multi_cell(0, 10, content)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pdf.output(path)
    print(f"📄 Generated dummy manual at: {path}")

def run_ingestion():
    # 1. Generate Data
    pdf_path = "nexus_genai_copilot/data/documents/sop_manual.pdf"
    generate_dummy_manual(pdf_path)
    
    # 2. Run Ingest
    print("\n--- 🚀 Starting Ingestion Pipeline ---")
    indexer = KnowledgeIndexer()
    indexer.ingest_file(pdf_path)

if __name__ == "__main__":
    run_ingestion()