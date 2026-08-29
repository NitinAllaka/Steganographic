import os
import sys
import logging

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from system.universal_pipeline import UniversalOrchestrator

logger = logging.getLogger('ReceiverPipeline')

class ReceiverOrchestrator:
    def __init__(self):
        self.orchestrator = UniversalOrchestrator()
            
    def run_receiver(self, stego_path: str, key_material, use_voice_key=False) -> dict:
        """
        Abstracts extraction parsing format mechanisms structurally deriving payload dynamically resolving back exactly identical arrays.
        Safely captures AES Tag Authentication checks mitigating decryption failure traces transparently.
        """
        try:
            logger.info("Initializing Secure Extraction & Generic Decryption Execution.")
            secret_bytes = self.orchestrator.secure_extract_multi(stego_path, key_material, use_voice_key)
            return {
                "status": "success",
                "secret": secret_bytes
            }
        except ValueError as e:
            # Capturing Cryptography / Authentication Exceptions Natively
            logger.error(f"Execution Halted: {str(e)}")
            return {
                "status": "failed",
                "reason": "Authentication Failed. Incorrect Password, Biometric Signature mismatch, or tampered payload."
            }
        except Exception as e:
            # Capturing file corruption or unexpected array structures
            return {
                "status": "error",
                "reason": f"System Evaluation failure: {str(e)}"
            }
