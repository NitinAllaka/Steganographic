import librosa
import soundfile as sf
import torch
import numpy as np
import os

def stft_to_wav(mag, phase, n_fft=512, hop_length=256, target_sr=16000):
    """
    Convert magnitude and phase back to waveform utilizing ISTFT.
    mag and phase should be numpy arrays.
    """
    if isinstance(mag, torch.Tensor):
        mag = mag.detach().cpu().numpy()
    if isinstance(phase, torch.Tensor):
        phase = phase.detach().cpu().numpy()
        
    mag = np.squeeze(mag)
    phase = np.squeeze(phase)
    
    stft_matrix = mag * np.exp(1j * phase)
    audio = librosa.istft(stft_matrix, n_fft=n_fft, hop_length=hop_length)
    return audio

def save_sample(audio, out_path, sr=16000):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    sf.write(out_path, audio, sr, subtype='PCM_16')
