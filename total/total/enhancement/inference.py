import torch
import librosa
import numpy as np
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from models.unet import UNet
from utils.audio_utils import stft_to_wav

class EnhancementInference:
    def __init__(self, model_path=None, device='cpu'):
        import logging
        self.device = torch.device(device)
        self.model = UNet(in_channels=1, out_channels=1).to(self.device) # Explicit parameters
        self.logger = logging.getLogger("EnhancementInference")
        
        if model_path and os.path.exists(model_path):
            try:
                # Typically PyTorch torch.save format
                state_dict = torch.load(model_path, map_location=self.device)
                self.model.load_state_dict(state_dict)
                self.logger.info(f"Successfully loaded UNet (SEGAN generator) weights from PyTorch tensor at {model_path}.")
            except Exception as e:
                import pickle
                try:
                    # In case it was natively saved via pickle.dump() directly as in train_segan.py
                    with open(model_path, 'rb') as f:
                        state_dict = pickle.load(f)
                    self.model.load_state_dict(state_dict)
                    self.logger.info(f"Successfully loaded UNet (SEGAN generator) weights from raw pickle at {model_path}.")
                except Exception as e2:
                    self.logger.error(f"Failed to load weights from {model_path}: {e} / {e2}. Proceeding with untrained model.")
        else:
             self.logger.info("No explicit model path specified; running untrained model initialized with random weights.")
             
        self.model.eval()

    def enhance(self, audio_path: str, target_sr=16000) -> np.ndarray:
        """
        Loads noisy audio, executes U-Net mask prediction yielding an 
        enhanced stft magnitude array, converting securely back to waveform context.
        """
        audio, sr = librosa.load(audio_path, sr=target_sr, mono=True)
        stft = librosa.stft(audio, n_fft=512, hop_length=256)
        mag, phase = librosa.magphase(stft)
        
        mag_tensor = torch.FloatTensor(mag).unsqueeze(0).unsqueeze(0).to(self.device) # [B, C, F, T]
        
        with torch.no_grad():
            enhanced_mag_tensor, _ = self.model(mag_tensor)
            
        # Safely convert to numpy avoiding direct ABI PyTorch->NumPy translation limits
        enhanced_mag = np.array(enhanced_mag_tensor.squeeze().cpu().tolist(), dtype=np.float32)
        
        enhanced_audio = stft_to_wav(enhanced_mag, phase, n_fft=512, hop_length=256, target_sr=target_sr)
        return enhanced_audio
