import pytest
import os
import io
import numpy as np
from PIL import Image
from stego.packaging import prepare_payload, extract_payload
from stego.image_lsb import embed_lsb_image, extract_lsb_image, calc_capacity_png
from stego.audio_lsb import embed_lsb_audio, extract_lsb_audio

# Test Data
PASSWORD = "TestPassword123"
PAYLOAD = b"Secret Message " * 10
DUMMY_IMG_SIZE = (100, 100)

def create_dummy_image():
    return Image.new('RGB', DUMMY_IMG_SIZE, color='red')

def create_dummy_wav():
    # 1 second of silence
    sr = 44100
    samples = np.zeros(sr, dtype=np.int16)
    return samples, sr

def test_packaging_roundtrip():
    """Test header creation, encryption, ECC, and extraction logic isolated."""
    ready = prepare_payload(PAYLOAD, PASSWORD, compress=False, ecc_parity=32)
    extracted = extract_payload(ready, PASSWORD)
    assert extracted == PAYLOAD

def test_packaging_wrong_password():
    ready = prepare_payload(PAYLOAD, PASSWORD)
    with pytest.raises(ValueError):
        extract_payload(ready, "WrongPassword")

def test_image_lsb_roundtrip():
    img = create_dummy_image()
    ready = prepare_payload(PAYLOAD, PASSWORD)
    
    stego_img = embed_lsb_image(img, ready, PASSWORD)
    
    # Simulate save/load
    buf = io.BytesIO()
    stego_img.save(buf, format="PNG")
    buf.seek(0)
    loaded_img = Image.open(buf)
    
    raw = extract_lsb_image(loaded_img, PASSWORD)
    extracted = extract_payload(raw, PASSWORD)
    
    assert extracted == PAYLOAD

def test_audio_lsb_roundtrip():
    import soundfile as sf
    # Create wav file on disk
    samples, sr = create_dummy_wav()
    ready = prepare_payload(PAYLOAD, PASSWORD)
    
    with io.BytesIO() as wav_buf:
        sf.write(wav_buf, samples, sr, format='WAV')
        wav_buf.seek(0)
        
        # Embed
        stego_samples, _ = embed_lsb_audio(wav_buf, ready, PASSWORD)
        
        # Save stego
        with io.BytesIO() as stego_buf:
            sf.write(stego_buf, stego_samples, sr, format='WAV')
            stego_buf.seek(0)
            
            # Extract
            raw = extract_lsb_audio(stego_buf, PASSWORD)
            extracted = extract_payload(raw, PASSWORD)
            
            assert extracted == PAYLOAD

def test_capacity_calculation():
    img = Image.new('RGB', (1024, 1024))
    # 1024 * 1024 * 3 channels * 1 bit / 8 = 393216 bytes
    cap = calc_capacity_png(img)
    assert cap == 393216
