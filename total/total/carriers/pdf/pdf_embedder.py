import os
import sys

try:
    from PyPDF2 import PdfReader, PdfWriter
    HAS_PYPDF2 = True
except ImportError:
    HAS_PYPDF2 = False

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from carriers.base_carrier import BaseCarrier

class PdfCarrier(BaseCarrier):
    """
    Implements structural injection steganography into standard PDF metadata containers.
    Injects custom Dictionary entries dynamically bypassing structural destruction while preserving view logic.
    """
    
    def capacity(self, carrier_path: str) -> int:
        if not HAS_PYPDF2:
            raise ImportError("PyPDF2 is required for PDF operations. Please 'pip install PyPDF2'.")
        # PDF Metadata length constraints are typically software bounded (e.g., 64KB+ natively).
        # We enforce a synthetic conservative 65535 byte structural safety threshold
        return 65535
        
    def embed(self, carrier_path: str, payload_bytes: bytes, output_path: str) -> str:
        if not HAS_PYPDF2:
            raise ImportError("PyPDF2 is required for PDF operations. Please 'pip install PyPDF2'.")
        reader = PdfReader(carrier_path)
        writer = PdfWriter()
        
        # Mirror source architecture strictly preserving the viewable structure natively
        for page in reader.pages:
            writer.add_page(page)
            
        metadata = reader.metadata
        if metadata:
            writer.add_metadata(metadata)
            
        # Ensure UTF-8 clean transport encoding over binary PDF metadata streams safely via Hex translation
        hex_payload = payload_bytes.hex()
        
        # Inject standard payload dynamically into a non-reserved Adobe Dictionary space
        writer.add_metadata({
            "/StructPayload": hex_payload
        })
        
        with open(output_path, "wb") as f_out:
            writer.write(f_out)
            
        return output_path
        
    def extract(self, carrier_path: str) -> bytes:
        if not HAS_PYPDF2:
            raise ImportError("PyPDF2 is required for PDF operations. Please 'pip install PyPDF2'.")
        reader = PdfReader(carrier_path)
        metadata = reader.metadata
        
        if not metadata or "/StructPayload" not in metadata:
            return b""
            
        hex_payload = metadata["/StructPayload"]
        return bytes.fromhex(hex_payload)
# Triggering reload
