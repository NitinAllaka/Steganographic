import os
import sys
import logging

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from carriers.audio.audio_embedder import AudioCarrier
from carriers.image.image_embedder import ImageCarrier
from carriers.pdf.pdf_embedder import PdfCarrier
from carriers.video.video_embedder import VideoCarrier
from security.encryption import encrypt_payload, decrypt_payload
from security.voice_key import extract_voice_key_material

logger = logging.getLogger('UniversalOrchestrator')
logging.basicConfig(level=logging.INFO)

class UniversalOrchestrator:
    """
    Multi-Modal Carrier Selector Framework strictly segregating structural logics natively
    while securely mapping underlying AES-GCM encrypted instances automatically.
    """
    
    def __init__(self):
        self.carriers = {
            'audio': AudioCarrier(),
            'image': ImageCarrier(),
            'pdf': PdfCarrier(),
            'video': VideoCarrier()
        }
        
    def _detect_type(self, path: str) -> str:
        ext = path.lower().split('.')[-1]
        if ext in ['wav', 'mp3', 'flac']: return 'audio'
        if ext in ['png', 'bmp', 'jpg', 'jpeg']: return 'image'
        if ext in ['pdf']: return 'pdf'
        if ext in ['mp4', 'avi', 'mkv']: return 'video'
        raise TypeError(f"Unsupported generic carrier type dynamically queried: .{ext}")

    def secure_embed_multi(self, carrier_path: str, secret_input: bytes, key_material, use_voice_key=False, output_path=None):
        logger.info(f"Initiating Multi-Modal Orchestrator Targeting: {carrier_path}")
        c_type = self._detect_type(carrier_path)
        carrier = self.carriers[c_type]
        logger.info(f"Target Generic Handler Instantiated: {c_type.upper()}")
        
        # Determine internal keys safely
        if use_voice_key:
            crypto_key = extract_voice_key_material(key_material)
        else:
            crypto_key = key_material.encode() if isinstance(key_material, str) else key_material
            
        # Phase 7 Intelligent Analysis Pass
        from intelligence.payload_analyzer import analyze_payload_size
        from intelligence.carrier_recommender import analyze_and_decide
        
        # We simulate the exact payload size efficiently without holding plaintext in memory redundantly
        req_bytes = analyze_payload_size(secret_input, key_material, use_voice_key)
        
        # You could optionally pass fallback_carriers dict here globally
        fallback_map = {
            # "alt_image.png": "image",
            # "alt_video.avi": "video"
        } 
        
        int_result = analyze_and_decide(req_bytes, carrier_path, c_type, fallback_map)
        
        if int_result["status"] != "success":
            logger.warning(f"Intelligent Rejection: {int_result['message']}")
            if int_result.get("recommendations"):
                logger.warning(f"System Recommended Alternatives: {int_result['recommendations']}")
            return {"status": "failed", "details": int_result}
            
        logger.info("Intelligence Verify Complete. Proceeding to Secure Generics.")

        encrypted_payload = encrypt_payload(secret_input, crypto_key)
        
        if not output_path:
            out_base = os.path.splitext(carrier_path)[0]
            output_path = f"{out_base}_stego"
            
        final_path = carrier.embed(carrier_path, encrypted_payload, output_path)
        return {"status": "success", "output": final_path}
        
    def secure_extract_multi(self, stego_path: str, key_material, use_voice_key=False):
        c_type = self._detect_type(stego_path)
        carrier = self.carriers[c_type]
        
        if use_voice_key:
            crypto_key = extract_voice_key_material(key_material)
        else:
            crypto_key = key_material.encode() if isinstance(key_material, str) else key_material
            
        encrypted_payload = carrier.extract(stego_path)
        
        # Inherently relies on MAGIC_HEADER detection universally built securely inside decrypt_payload gracefully!
        secret_bytes = decrypt_payload(encrypted_payload, crypto_key)
        return secret_bytes
