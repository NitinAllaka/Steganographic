import os
import sys
import numpy as np
import soundfile as sf
import logging

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from enhancement.inference import EnhancementInference
from security.encryption import encrypt_payload, decrypt_payload
from security.voice_key import extract_voice_key_material
from stego.lsb_stego import embed, extract, check_capacity
from evaluation.metrics import evaluate_metrics

# Establish secure application-centric generic logging formatting
logging.basicConfig(level=logging.INFO, format='%(asctime)s - System - [%(levelname)s]  %(message)s')
logger = logging.getLogger('SecurePipeline')

class SecureOrchestrator:
    def __init__(self, model_checkpoint=None):
        self.enhancer = EnhancementInference(model_checkpoint)
        logger.info("Pipeline Orchestrator Initialized")
        
    def _resolve_key(self, key_material, use_voice_key: bool) -> bytes:
        if use_voice_key:
            if not os.path.exists(key_material):
                raise FileNotFoundError("Voice key material WAV path does not exist.")
            logger.info("Deriving Biometric Cryptographic Keys...")
            return extract_voice_key_material(key_material)
        
        if isinstance(key_material, str):
            return key_material.encode()
        return key_material

    def secure_embed(self, input_audio_path: str, secret_input: bytes, key_material, use_voice_key=False, out_path="stego_output.wav"):
        """
        Unified Sender-side Pipeline:
        Enhance Audio -> Key Derivation -> Payload Encryption -> Capacity Bounds -> Embed
        """
        logger.info(f"Processing Carrier Target: {input_audio_path}")
        
        # Step 1: Preprocessing & Enhancement
        enhanced_audio = self.enhancer.enhance(input_audio_path)
        logger.info("Speech Enhancement U-Net Pass Complete.")
        
        # Diagnostics
        original, _ = sf.read(input_audio_path)
        
        # Step 2: Encrypt strictly independently
        resolved_key = self._resolve_key(key_material, use_voice_key)
        encrypted_payload = encrypt_payload(secret_input, resolved_key)
        logger.info(f"Generated Standalone Encrypted Frame: {len(encrypted_payload)} bytes")
        
        # Step 3: Validate Capacity against Enhanced dimensions explicitly
        try:
            check_capacity(enhanced_audio, len(encrypted_payload))
        except ValueError as e:
            logger.error(str(e))
            raise
            
        # Step 4: Embed Secure Module into Independent Stego Flow
        stego_audio = embed(enhanced_audio, encrypted_payload)
        logger.info("Steganographic Payload embedded strictly.")
        
        # Step 5: Output rendering
        sf.write(out_path, stego_audio, 16000)
        logger.info(f"Successfully generated secure output: {out_path}")
        
        return out_path, enhanced_audio

    def secure_extract(self, stego_audio_path: str, key_material, use_voice_key=False):
        """
        Receiver-side Flow:
        Extract Encrypted Bounds -> Derive Keys -> AES-GCM Decrypt -> Recover Array
        """
        logger.info(f"Initializing extraction targeting: {stego_audio_path}")
        
        try:
            # Step 1: Execute Steganography Extractor locally
            encrypted_payload = extract(stego_audio_path)
            
            # Step 2: Retrieve accurate payload contents through Decryptor Orchestration
            resolved_key = self._resolve_key(key_material, use_voice_key)
            secret = decrypt_payload(encrypted_payload, resolved_key)
            
            logger.info("Successfully Decrypted and Recovered Secret Information!")
            return secret
            
        except Exception as e:
            logger.error("Authentication/Decryption Pipeline Failed securely mitigating plain text tampering.")
            raise
