import pytest
import io
import shutil
from PIL import Image
from stego.packaging import prepare_payload, extract_payload
from stego.image_lsb import embed_lsb_image, extract_lsb_image

def test_jpeg_compression_failure():
    """Verify that JPEG compression destroys LSB steganography (expected behavior)."""
    img = Image.new('RGB', (200, 200), color='green')
    payload = b"Robustness Test" * 20
    password = "pass"
    
    ready = prepare_payload(payload, password)
    stego_img = embed_lsb_image(img, ready, password)
    
    # Compress
    buf = io.BytesIO()
    stego_img.save(buf, format="JPEG", quality=80)
    buf.seek(0)
    
    jpg_img = Image.open(buf)
    
    # Should fail
    with pytest.raises(Exception):
        # Either bit extraction fails to make sense, or header parsing fails
        raw = extract_lsb_image(jpg_img, password)
        # If raw extraction "succeeds" (returns bytes), extract_payload should fail
        extract_payload(raw, password)
