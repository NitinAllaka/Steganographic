import zlib
import secrets
import struct
import hmac
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from hashlib import pbkdf2_hmac
from reedsolo import RSCodec, ReedSolomonError

MAGIC = b'STEG01'
VERSION = 1

def prepare_payload(payload_bytes: bytes, password: str, 
                   compress: bool = True, ecc_parity: int = 32) -> bytes:
    """
    Returns: header + encrypted_payload ready for embedding
    """
    # 1. Compress
    if compress:
        payload_bytes = zlib.compress(payload_bytes, level=9)
        flags = 0b00000010  # bit1=compressed
    else:
        flags = 0b00000000
    
    # 2. Generate salt
    salt = secrets.token_bytes(16)
    
    # Derive key
    # PBKDF2-HMAC-SHA256, 150000 iterations, 32 bytes key
    key = pbkdf2_hmac('sha256', password.encode(), salt, 150000, dklen=32)
    
    # 3. Encrypt with AES-GCM
    nonce = secrets.token_bytes(12)
    
    # ECC params for header
    ecc_params = struct.pack('BB', 255, ecc_parity) if ecc_parity > 0 else b'\x00\x00'
    
    # AAD: Magic + Version + ECC Params
    aad = MAGIC + bytes([VERSION]) + ecc_params
    
    cipher = AESGCM(key)
    ciphertext = cipher.encrypt(nonce, payload_bytes, aad)  # Includes 16-byte tag
    
    # 4. Apply Reed-Solomon ECC
    if ecc_parity > 0:
        flags |= 0b00000001  # bit0=ECC
        # Reed-Solomon encoding on chunks
        # Chunk size = 255 - parity_bytes
        chunk_size = 255 - ecc_parity
        rsc = RSCodec(nsym=ecc_parity)
        
        ecc_payload = bytearray()
        
        # Process in chunks
        for i in range(0, len(ciphertext), chunk_size):
            chunk = ciphertext[i:i+chunk_size]
            encoded_chunk = rsc.encode(chunk)
            ecc_payload.extend(encoded_chunk)
            
        final_payload = bytes(ecc_payload)
    else:
        final_payload = ciphertext
    
    # 5. Build header
    header = bytearray()
    header.extend(MAGIC)  # 6 bytes
    header.append(VERSION)  # 1 byte
    header.append(flags)  # 1 byte
    header.append(len(salt))  # 1 byte (0x10)
    header.extend(salt)  # 16 bytes
    header.append(len(nonce))  # 1 byte (0x0C)
    header.extend(nonce)  # 12 bytes
    header.append(16)  # Tag length (1 byte)
    header.extend(ecc_params)  # 2 bytes
    header.extend(struct.pack('>I', len(final_payload)))  # 4 bytes (big-endian)
    
    # CRC32 of header (excluding CRC itself)
    import zlib as zlib_crc
    crc = zlib_crc.crc32(bytes(header)) & 0xFFFFFFFF
    header.extend(struct.pack('>I', crc))  # 4 bytes
    
    return bytes(header) + final_payload


def parse_header(embedded_bytes: bytes) -> dict:
    """
    Parses and verifies the header from the embedded bytes.
    Returns a dictionary of header fields.
    """
    if len(embedded_bytes) < 49:
         raise ValueError("Data too short to contain header")

    if embedded_bytes[:6] != MAGIC:
        raise ValueError("Invalid magic bytes - not a supported steganography file")
    
    version = embedded_bytes[6]
    flags = embedded_bytes[7]
    salt_len = embedded_bytes[8]
    
    current_pos = 9
    salt = embedded_bytes[current_pos:current_pos+salt_len]
    current_pos += salt_len
    
    nonce_len = embedded_bytes[current_pos]
    current_pos += 1
    
    nonce = embedded_bytes[current_pos:current_pos+nonce_len]
    current_pos += nonce_len
    
    tag_len = embedded_bytes[current_pos]
    current_pos += 1
    
    ecc_params = embedded_bytes[current_pos:current_pos+2]
    current_pos += 2
    
    payload_len = struct.unpack('>I', embedded_bytes[current_pos:current_pos+4])[0]
    current_pos += 4
    
    header_crc = struct.unpack('>I', embedded_bytes[current_pos:current_pos+4])[0]
    header_end_pos = current_pos + 4
    
    # Validate CRC
    header_for_crc = embedded_bytes[:current_pos]
    import zlib as zlib_crc
    if zlib_crc.crc32(header_for_crc) & 0xFFFFFFFF != header_crc:
        raise ValueError("Header CRC mismatch - file corrupted")
        
    return {
        'version': version,
        'flags': flags,
        'salt': salt,
        'nonce': nonce,
        'ecc_params': ecc_params,
        'payload_len': payload_len,
        'header_end_pos': header_end_pos
    }

def extract_payload(embedded_bytes: bytes, password: str) -> bytes:
    """
    Reverse of prepare_payload. 
    embedded_bytes typically starts with the header.
    """
    # 1. Parse header
    header = parse_header(embedded_bytes)
    
    flags = header['flags']
    salt = header['salt']
    nonce = header['nonce']
    ecc_params = header['ecc_params']
    payload_len = header['payload_len']
    header_end_pos = header['header_end_pos']
    version = header['version']
    
    # 2. Extract encrypted payload
    ecc_payload = embedded_bytes[header_end_pos:header_end_pos+payload_len]
    
    if len(ecc_payload) != payload_len:
        raise ValueError(f"Incomplete payload. Expected {payload_len}, got {len(ecc_payload)}")

    # 3. Decode Reed-Solomon if used
    if flags & 0b00000001:
        ecc_parity = ecc_params[1]
        rsc = RSCodec(nsym=ecc_parity)
        
        # RS block size is always 255 in our implementation when parity is used
        rs_block_size = 255
        decoded_payload = bytearray()
        
        for i in range(0, len(ecc_payload), rs_block_size):
            chunk = ecc_payload[i:i+rs_block_size]
            try:
                decoded_chunk = rsc.decode(chunk)[0]
                decoded_payload.extend(decoded_chunk)
            except ReedSolomonError:
                raise ValueError("Too many errors for Reed-Solomon to correct")
        
        ciphertext = bytes(decoded_payload)
    else:
        ciphertext = ecc_payload
    
    # 4. Decrypt
    key = pbkdf2_hmac('sha256', password.encode(), salt, 150000, dklen=32)
    aad = MAGIC + bytes([version]) + ecc_params
    
    cipher = AESGCM(key)
    try:
        plaintext = cipher.decrypt(nonce, ciphertext, aad)
    except Exception:
         raise ValueError("Decryption failed. Wrong password or corrupted data.")
    
    # 5. Decompress if needed
    if flags & 0b00000010:
        try:
            plaintext = zlib.decompress(plaintext)
        except zlib.error:
             raise ValueError("Decompression failed. Payload corrupted.")
    
    return plaintext
