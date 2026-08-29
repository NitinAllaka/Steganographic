import os
import csv
import torch
import librosa
import numpy as np
from torch.utils.data import Dataset, DataLoader

class SpeechEnhancementDataset(Dataset):
    def __init__(self, metadata_csv, n_fft=512, hop_length=256, max_samples=None):
        self.data = []
        self.n_fft = n_fft
        self.hop_length = hop_length
        
        with open(metadata_csv, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                self.data.append({
                    'clean_path': row['clean_path'],
                    'noisy_path': row['noisy_path']
                })
                
        # Prototype Phase 2: Restrict to first 5000-10000 samples if required
        if max_samples is not None:
            self.data = self.data[:max_samples]
            
    def __len__(self):
        return len(self.data)

    def _wav_to_stft_mag(self, path):
        # Load audio (assuming already processed to 16kHz mono)
        audio, sr = librosa.load(path, sr=None)
        
        # Compute STFT
        stft = librosa.stft(audio, n_fft=self.n_fft, hop_length=self.hop_length)
        mag, phase = librosa.magphase(stft)
        
        # Return as tensor: [Channels, Freqs, Time]
        mag_tensor = torch.FloatTensor(mag).unsqueeze(0)
        return mag_tensor, phase

    def __getitem__(self, idx):
        item = self.data[idx]
        try:
            noisy_mag, noisy_phase = self._wav_to_stft_mag(item['noisy_path'])
            clean_mag, _ = self._wav_to_stft_mag(item['clean_path'])
            
            # Pad or truncate to fixed time dimension if necessary (e.g., 3 seconds)
            # Assuming 3 sec @ 16kHz = 48000 samples, hop=256 => ~188 frames
            target_frames = 188
            
            if noisy_mag.shape[2] < target_frames:
                pad_width = target_frames - noisy_mag.shape[2]
                noisy_mag = torch.nn.functional.pad(noisy_mag, (0, pad_width))
                clean_mag = torch.nn.functional.pad(clean_mag, (0, pad_width))
            elif noisy_mag.shape[2] > target_frames:
                noisy_mag = noisy_mag[:, :, :target_frames]
                clean_mag = clean_mag[:, :, :target_frames]
                
            return {
                'noisy_mag': noisy_mag,
                'clean_mag': clean_mag,
                'noisy_path': item['noisy_path']
            }
        except Exception as e:
            # Handle corrupted files during training by skipping to next index safely
            # Note: A proper implementation would pre-filter or replace corrupted indices.
            return self.__getitem__((idx + 1) % len(self))

def get_dataloaders(train_csv, dev_csv, batch_size=16, num_workers=4, max_train_samples=None):
    train_dataset = SpeechEnhancementDataset(train_csv, max_samples=max_train_samples)
    dev_dataset = SpeechEnhancementDataset(dev_csv)
    
    train_loader = DataLoader(
        train_dataset, 
        batch_size=batch_size, 
        shuffle=True, 
        num_workers=num_workers,
        pin_memory=True,
        drop_last=True
    )
    
    dev_loader = DataLoader(
        dev_dataset, 
        batch_size=batch_size, 
        shuffle=False, 
        num_workers=num_workers,
        pin_memory=True
    )
    
    return train_loader, dev_loader
