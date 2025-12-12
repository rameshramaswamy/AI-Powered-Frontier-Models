import os
from pypdf import PdfReader
from typing import List, Dict

class DocumentLoader:
    def load_pdf(self, file_path: str) -> List[Dict]:
        """
        Reads a PDF and returns a list of text chunks with metadata.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        reader = PdfReader(file_path)
        chunks = []
        
        # 1. Read Page by Page
        full_text = ""
        for page_num, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                full_text += text + "\n"

        # 2. Naive Chunking (Enterprise optimization: Use RecursiveCharacterTextSplitter via LangChain later)
        # For now, we split by paragraphs or fixed size
        raw_chunks = self._chunk_text(full_text, chunk_size=500, overlap=50)
        
        for i, chunk_text in enumerate(raw_chunks):
            chunks.append({
                "text": chunk_text,
                "source": os.path.basename(file_path),
                "chunk_id": i
            })
            
        return chunks

    def _chunk_text(self, text: str, chunk_size: int, overlap: int) -> List[str]:
        """Splits text into sliding windows."""
        chunks = []
        start = 0
        text_len = len(text)
        
        while start < text_len:
            end = start + chunk_size
            chunk = text[start:end]
            
            # Clean up whitespace
            chunk = " ".join(chunk.split())
            if chunk:
                chunks.append(chunk)
            
            # Move forward, keeping overlap
            start += (chunk_size - overlap)
            
        return chunks