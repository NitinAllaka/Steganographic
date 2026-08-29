MAGIC_HEADER = b"SECUREv1"

import struct

def pack_payload(salt: bytes, iv: bytes, ciphertext: bytes, auth_tag: bytes) -> bytes:
    """
    Structures the encrypted output consistently avoiding trailing carrier noise safely.
    Format: | MAGIC_HEADER | LENGTH (4 bytes) | SALT (16) | IV (12) | CIPHERTEXT | AUTH TAG (16) |
    """
    core_payload = salt + iv + ciphertext + auth_tag
    length_bytes = struct.pack(">I", len(core_payload))
    return MAGIC_HEADER + length_bytes + core_payload

def unpack_payload(payload_bytes: bytes) -> tuple:
    """
    Reverse the packing logic gracefully unpacking standard fields explicitly reading via strict bounds.
    Returns: (salt, iv, ciphertext, auth_tag)
    """
    if not payload_bytes.startswith(MAGIC_HEADER):
        # We explicitly search for MAGIC_HEADER in case noise exists at the exact front (e.g., offsets)
        magic_idx = payload_bytes.find(MAGIC_HEADER)
        if magic_idx == -1:
            raise ValueError("Invalid payload: Missing SECUREv1 magic header.")
        payload_bytes = payload_bytes[magic_idx:]
        
    offset = len(MAGIC_HEADER)
    
    # 1. Read Payload Length (4 Bytes uint32)
    payload_len = struct.unpack(">I", payload_bytes[offset:offset+4])[0]
    offset += 4
    
    # 2. Extract strictly bounded Payload 
    actual_payload = payload_bytes[offset:offset + payload_len]
    if len(actual_payload) < 44: # Minimally: 16 (salt) + 12 (iv) + 16 (auth_tag)
        raise ValueError("Invalid payload: Truncated bounding limits natively.")
        
    p_off = 0
    # Next 16 bytes: PBKDF2 Salt
    salt = actual_payload[p_off:p_off+16]
    p_off += 16
    
    # Next 12 bytes: AES-GCM IV/Nonce
    iv = actual_payload[p_off:p_off+12]
    p_off += 12
    
    # Trailing 16 bytes: Authentication Tag
    auth_tag = actual_payload[-16:]
    
    # Middle region: Ciphertext
    ciphertext = actual_payload[p_off:-16]
    
    return salt, iv, ciphertext, auth_tag
