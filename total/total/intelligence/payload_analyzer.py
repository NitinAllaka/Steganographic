import os
import sys
import logging

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from security.encryption import encrypt_payload
from security.voice_key import extract_voice_key_material

logger = logging.getLogger('PayloadAnalyzer')

def analyze_payload_size(secret_input: bytes, key_material, use_voice_key=False) -> int:
    """
    Simulates encryption locally strictly determining exact bounded target sizes securely.
    Returns: exact bytes explicitly including AUTH TAG, MAGIC HEADER, SALT, and IV expansions.
    """
    if use_voice_key:
        crypto_key = extract_voice_key_material(key_material)
    else:
        crypto_key = key_material.encode() if isinstance(key_material, str) else key_material
        
    encrypted_payload = encrypt_payload(secret_input, crypto_key)
    
    # Do not log the actual payload. Only output lengths securely.
    size = len(encrypted_payload)
    logger.info(f"Payload Size Analysation Complete. Required bounds natively: {size} bytes.")
    
    return size
