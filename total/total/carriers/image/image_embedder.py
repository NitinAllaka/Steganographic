import os
import sys
import numpy as np

try:
    from PIL import Image
except ImportError:
    pass

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from carriers.base_carrier import BaseCarrier

class ImageCarrier(BaseCarrier):
    """
    LSB RGB Steganography dynamically spreading arrays across internal image planes.
    Guarantees structural mapping without noticeable noise interference via pure numpy masking.
    """
    
    def capacity(self, carrier_path: str) -> int:
        with Image.open(carrier_path) as img:
            width, height = img.size
            channels = len(img.getbands())
            # We utilize 1 LSB array element per channel pixel seamlessly
            total_pixels = width * height * channels
            return int(total_pixels // 8)
            
    def embed(self, carrier_path: str, payload_bytes: bytes, output_path: str) -> str:
        img = Image.open(carrier_path)
        np_img = np.array(img, dtype=np.uint8)
        
        flat_img = np_img.flatten()
        max_bytes = len(flat_img) // 8
        
        if len(payload_bytes) > max_bytes:
            raise ValueError(f"Image max capacity {max_bytes} bytes exceeded by requested {len(payload_bytes)} payload.")
            
        payload_bits = np.unpackbits(np.frombuffer(payload_bytes, dtype=np.uint8))
        
        for i, bit in enumerate(payload_bits):
            flat_img[i] = (flat_img[i] & 254) | bit
            
        stego_img = flat_img.reshape(np_img.shape)
        result_img = Image.fromarray(stego_img)
        # Enforce lossless embedding mapping PNG
        safe_output = output_path if output_path.lower().endswith('.png') else output_path + '.png'
        result_img.save(safe_output)
        return safe_output
        
    def extract(self, carrier_path: str) -> bytes:
        img = Image.open(carrier_path)
        np_img = np.array(img, dtype=np.uint8)
        
        flat_img = np_img.flatten()
        extracted_bits = flat_img & 1
        
        # Extract packed binaries universally. Crypto parser natively bounds the magic arrays.
        payload = np.packbits(extracted_bits).tobytes()
        return payload
