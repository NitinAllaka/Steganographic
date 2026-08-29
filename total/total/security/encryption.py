import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from .payload_formatter import pack_payload, unpack_payload

def derive_key(password_or_key_material: bytes, salt: bytes, iterations: int = 100000) -> bytes:
    """Produces a secure deterministic 256-bit representation from arbitrary bytes and a known salt."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=iterations,
    )
    return kdf.derive(password_or_key_material)

def encrypt_payload(input_bytes: bytes, password_or_key_material: bytes) -> bytes:
    """
    Encrypts carrier-independent binary arrays securely.
    - Autogenerates secure SALT and IV elements cleanly.
    - Encrypts target buffers utilizing standard 256-bit PBKDF2 derived keys across GCM Authenticated cipher.
    """
    salt = os.urandom(16)
    iv = os.urandom(12)
    
    key = derive_key(password_or_key_material, salt)
    aesgcm = AESGCM(key)
    
    # Returns attached ciphertext || auth_tag format via standard crypto backend mapping
    encrypted_data = aesgcm.encrypt(nonce=iv, data=input_bytes, associated_data=None)
    
    ciphertext = encrypted_data[:-16]
    auth_tag = encrypted_data[-16:]
    
    return pack_payload(salt, iv, ciphertext, auth_tag)

def decrypt_payload(encrypted_bytes: bytes, password_or_key_material: bytes) -> bytes:
    """
    Decrypts standardized payloads validating the attached MAC inherently embedded.
    """
    try:
        salt, iv, ciphertext, auth_tag = unpack_payload(encrypted_bytes)
    except Exception as e:
        raise ValueError("Payload formatting error or generic tampering detected.") from e
        
    key = derive_key(password_or_key_material, salt)
    aesgcm = AESGCM(key)
    
    data_to_decrypt = ciphertext + auth_tag
    try:
        decrypted_data = aesgcm.decrypt(nonce=iv, data=data_to_decrypt, associated_data=None)
        return decrypted_data
    except Exception as e:
        raise ValueError("Authentication failed! Data tampered or incorrect password.") from e
