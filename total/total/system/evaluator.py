import numpy as np
import librosa
from evaluation.metrics import calculate_snr

def calculate_ber(original_payload: bytes, extracted_payload: bytes) -> float:
    """
    Computes Bit Error Rate strictly characterizing extraction degradation explicitly.
    """
    if len(original_payload) != len(extracted_payload):
        # Handle mismatched lengths by trimming or padding dynamically prior to evaluating
        min_len = min(len(original_payload), len(extracted_payload))
        original_payload = original_payload[:min_len]
        extracted_payload = extracted_payload[:min_len]
        
    orig_bits = np.unpackbits(np.frombuffer(original_payload, dtype=np.uint8))
    ext_bits = np.unpackbits(np.frombuffer(extracted_payload, dtype=np.uint8))
    
    errors = np.sum(orig_bits != ext_bits)
    total_bits = len(orig_bits)
    
    if total_bits == 0:
        return 0.0
    return float(errors) / total_bits

def evaluate_pipeline_run(clean_audio_path: str, stego_audio_path: str, original_secret: bytes, recovered_secret: bytes):
    """
    Executes holistic Pipeline evaluation across audio degradation and payload verification natively.
    """
    clean, sr = librosa.load(clean_audio_path, sr=16000)
    stego, _ = librosa.load(stego_audio_path, sr=16000)
    
    # Align lengths strictly
    min_len = min(len(clean), len(stego))
    clean = clean[:min_len]
    stego = stego[:min_len]
    
    import torch
    snr_degradation = calculate_snr(torch.tensor(clean), torch.tensor(stego))
    
    ber = calculate_ber(original_secret, recovered_secret)
    
    try:
        from pesq import pesq
        pesq_score = pesq(16000, clean, stego, 'wb')
    except (ImportError, Exception):
        pesq_score = None
        
    return {
        "snr_degradation_db": snr_degradation,
        "pesq_score": pesq_score,
        "bit_error_rate": ber,
        "payload_match": original_secret == recovered_secret
    }
