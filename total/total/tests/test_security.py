import os
import unittest
import numpy as np
import soundfile as sf
import sys

# Ensure security module is discoverable from this path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from security.encryption import encrypt_payload, decrypt_payload
from security.voice_key import extract_voice_key_material

class TestSecurityModule(unittest.TestCase):
    def setUp(self):
        self.dummy_wav = "dummy_voice.wav"
        sr = 16000
        # 3 seconds of standardized 440Hz generated sine audio
        t = np.linspace(0, 3, sr * 3, False)
        audio = np.sin(440 * 2 * np.pi * t)
        
        # Add some mock variability so MFCCs have non-zero variance
        audio += np.random.normal(0, 0.1, len(t))
        
        sf.write(self.dummy_wav, audio, sr)

    def tearDown(self):
        if os.path.exists(self.dummy_wav):
            os.remove(self.dummy_wav)

    def test_encrypt_decrypt_roundtrip(self):
        secret_data = b"Highly confidential payload structure referencing embedded secrets!"
        password = b"SuperSecretPassword"
        
        encrypted = encrypt_payload(secret_data, password)
        self.assertNotEqual(secret_data, encrypted)
        
        decrypted = decrypt_payload(encrypted, password)
        self.assertEqual(secret_data, decrypted)

    def test_voice_key_reproducibility(self):
        key1 = extract_voice_key_material(self.dummy_wav)
        key2 = extract_voice_key_material(self.dummy_wav)
        
        self.assertEqual(key1, key2)
        # SHA-256 produces 32-byte digests securely
        self.assertEqual(len(key1), 32) 

    def test_voice_encryption_roundtrip(self):
        secret_data = b"Testing biometric encryption explicitly"
        voice_password = extract_voice_key_material(self.dummy_wav)
        
        encrypted = encrypt_payload(secret_data, voice_password)
        decrypted = decrypt_payload(encrypted, voice_password)
        
        self.assertEqual(secret_data, decrypted)

    def test_tampering_detection(self):
        secret_data = b"Data to be tampered with aggressively"
        password = b"Pass123456"
        
        encrypted = encrypt_payload(secret_data, password)
        
        # Tamper heavily avoiding index errors
        tampered_buffer = bytearray(encrypted)
        # Header is 8 (magic) + 16 (salt) + 12 (iv) = 36 bytes. Tamper slightly past this.
        tampered_buffer[40] = tampered_buffer[40] ^ 1
        
        with self.assertRaises(ValueError) as context:
            decrypt_payload(bytes(tampered_buffer), password)
            
        self.assertIn("Authentication failed", str(context.exception))
        
    def test_header_validation(self):
        secret_data = b"Validation Check"
        password = b"Pass123"
        encrypted = encrypt_payload(secret_data, password)
        
        # Remove the MAGIC header entirely
        stripped = encrypted[8:]
        
        with self.assertRaises(ValueError) as context:
            decrypt_payload(stripped, password)
            
        self.assertIn("formatting error", str(context.exception))

if __name__ == "__main__":
    unittest.main()
