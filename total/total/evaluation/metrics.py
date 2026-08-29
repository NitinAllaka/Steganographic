import torch
import numpy as np

def calculate_snr(clean, noisy):
    noise = noisy - clean
    clean_power = torch.sum(clean ** 2, dim=-1)
    noise_power = torch.sum(noise ** 2, dim=-1)
    snr = 10 * torch.log10((clean_power + 1e-8) / (noise_power + 1e-8))
    return snr.mean().item()

def evaluate_metrics(clean_audio, enhanced_audio, sr=16000):
    metrics = {}
    
    # 1. SNR Improvement calculation
    raw_snr = calculate_snr(torch.tensor(clean_audio), torch.tensor(enhanced_audio))
    metrics['snr'] = raw_snr
    
    # 2. STOI & PESQ (If library is available)
    try:
        from pystoi import stoi
        metrics['stoi'] = stoi(clean_audio, enhanced_audio, sr, extended=False)
    except ImportError:
        metrics['stoi'] = None
        
    try:
        from pesq import pesq
        # PESQ accepts 16000 or 8000 sr, using 'wb' (wideband)
        metrics['pesq'] = pesq(sr, clean_audio, enhanced_audio, 'wb')
    except (ImportError, Exception):
        metrics['pesq'] = None

    return metrics
