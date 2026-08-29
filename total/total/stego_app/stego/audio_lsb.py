import numpy as np
import soundfile as sf
import hmac
from hashlib import pbkdf2_hmac
import struct
from .utils import bytes_to_bits, bits_to_bytes

def embed_lsb_audio(wav_path: str, payload_bytes: bytes, 
                    password: str) -> tuple:
    """
    Embed into WAV PCM samples.
    Returns (samples, sr)
    """
    samples, sr = sf.read(wav_path, dtype='int16')
    
    # Convert to mono if stereo
    if len(samples.shape) > 1:
        # Averaging int16 might result in float, so cast back
        samples = samples.mean(axis=1).astype(np.int16)
    
    # Samples are already int16 due to dtype arg
    
    # Flatten just in case
    samples = samples.flatten()
    
    # Parse payload to separate Header and Body
    salt_len = payload_bytes[8]
    nonce_len = payload_bytes[9+salt_len]
    header_len = 21 + salt_len + nonce_len
    
    header_bytes = payload_bytes[:header_len]
    body_bytes = payload_bytes[header_len:]
    
    header_bits = bytes_to_bits(header_bytes)
    body_bits = bytes_to_bits(body_bytes)
    
    if len(header_bits) + len(body_bits) > len(samples):
        raise ValueError("Payload too large for carrier")

    # 1. Embed Header Linearly
    for i, bit in enumerate(header_bits):
        samples[i] = (samples[i] & ~1) | bit
        
    # 2. Embed Body Randomly
    salt = payload_bytes[9:25]
    key = pbkdf2_hmac('sha256', password.encode(), salt, 150000, dklen=32)
    seed = int.from_bytes(hmac.new(key, b'stego-seed', 'sha256').digest()[:8], 'big')
    
    rng = np.random.default_rng(seed)
    
    available_indices = np.arange(len(header_bits), len(samples))
    positions = rng.permutation(available_indices)
    
    for i, bit in enumerate(body_bits):
        idx = positions[i]
        samples[idx] = (samples[idx] & ~1) | bit
        
    return samples, sr

def extract_lsb_audio(stego_path_or_obj, password: str) -> bytes:
    # Handle filename or file-like object
    # soundfile.read supports file paths or file-like objects (bytesio)
    
    samples, sr = sf.read(stego_path_or_obj, dtype='int16')
    
    # Samples are already int16
        
    if len(samples.shape) > 1:
        # If it was stereo, we might have issues if we converted to mono during embed
        # But if we receive a mono file, it's fine.
        samples = samples.mean(axis=1).astype(np.int16)
        
    samples = samples.flatten()
    
    # 1. Extract Header (Linear)
    # Read conservative amount (60 bytes)
    MAX_HEADER_BITS = 60 * 8
    bits = []
    for i in range(min(len(samples), MAX_HEADER_BITS)):
        bits.append(samples[i] & 1)
        
    raw_bytes = bits_to_bytes(bits)
    
    if raw_bytes[:6] != b'STEG01':
        raise ValueError("Invalid magic bytes in audio")
        
    salt_len = raw_bytes[8]
    nonce_len = raw_bytes[9+salt_len]
    real_header_len = 21 + salt_len + nonce_len
    header_bytes = raw_bytes[:real_header_len]
    
    salt = header_bytes[9:9+salt_len]
    payload_len = struct.unpack('>I', header_bytes[13+salt_len+nonce_len:17+salt_len+nonce_len])[0]
    
    # 2. Extract Body (Random)
    key = pbkdf2_hmac('sha256', password.encode(), salt, 150000, dklen=32)
    seed = int.from_bytes(hmac.new(key, b'stego-seed', 'sha256').digest()[:8], 'big')
    
    rng = np.random.default_rng(seed)
    
    available_indices = np.arange(real_header_len * 8, len(samples))
    positions = rng.permutation(available_indices)
    
    payload_bits = []
    total_data_bits = payload_len * 8
    
    for i in range(total_data_bits):
        if i >= len(positions):
            break
        idx = positions[i]
        payload_bits.append(samples[idx] & 1)
        
    return header_bytes + bits_to_bytes(payload_bits)

def calc_capacity_wav(samples: np.ndarray, sr: int) -> int:
    return len(samples) // 8
