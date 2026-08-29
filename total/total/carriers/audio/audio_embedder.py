import sys
import os
import numpy as np
import soundfile as sf
import logging

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from carriers.base_carrier import BaseCarrier

logger = logging.getLogger(__name__)

class AudioCarrier(BaseCarrier):
    """
    Embeds encrypted arrays deterministically across audio LSB spectrums
    preserving the enhanced U-Net characteristics seamlessly.
    """
    
    def __init__(self, target_sr=16000):
        self.target_sr = target_sr
        self.bits_per_sample = 1 # Safe LSB default
        
    def capacity(self, carrier_path: str) -> int:
        audio, _ = sf.read(carrier_path)
        # Total samples * bits per sample / 8 bits = Byte capacity
        return int(len(audio) * self.bits_per_sample // 8)
        
    def embed(self, carrier_path: str, payload_bytes: bytes, output_path: str) -> str:
        audio, sr = sf.read(carrier_path)
        
        # Determine strict numeric types handling precision mapping
        audio_int16 = (audio * 32767).astype(np.int16)
        
        required_len = len(payload_bytes) * 8
        avail_len = len(audio_int16) * self.bits_per_sample
        
        if required_len > avail_len:
            raise ValueError(f"Payload demands {required_len} bits; Audio provides bounds for {avail_len}.")
            
        payload_bits = np.unpackbits(np.frombuffer(payload_bytes, dtype=np.uint8))
        
        # Example minimal dynamic bit-shift integration
        for i, bit in enumerate(payload_bits):
            # Clear target LSB and OR with the bit payload securely
            audio_int16[i] = (audio_int16[i] & ~1) | bit
            
        # Crucial fix to avoid float32 precision loss clobbering LSB logic natively
        sf.write(output_path, audio_int16, self.target_sr, subtype='PCM_16')
        logger.info(f"Steganographic Audio Frame saved to {output_path}")
        return output_path
        
    def extract(self, carrier_path: str) -> bytes:
        audio_int16, _ = sf.read(carrier_path, dtype='int16')
        
        # Read LSB natively mapping across 8-bit increments returning the full embedded bounds generically
        # Normally this would look for a header structure; since the security framework unpacks Magic Bytes,
        # we pull bytes iteratively till parsing MAGIC_HEADER
        
        extracted_bits = audio_int16 & 1
        extracted_bytes = np.packbits(extracted_bits).tobytes()
        
        # Trim payload context via matching logic externally handled in the crypto pipeline layer 
        return extracted_bytes
