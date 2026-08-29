import os
import glob
import random
import librosa
import numpy as np
import soundfile as sf
from tqdm import tqdm

def calculate_power(audio):
    return np.mean(audio ** 2)

def mix_audio(clean, noise, snr_db):
    clean_power = calculate_power(clean)
    noise_power = calculate_power(noise)
    
    if noise_power < 1e-10:
        return clean # Avoid division by zero
        
    # Scale noise to match SNR
    snr_linear = 10 ** (snr_db / 10.0)
    noise_scaling = np.sqrt(clean_power / (noise_power * snr_linear))
    noise_scaled = noise * noise_scaling
    
    noisy = clean + noise_scaled
    
    # Ensure no clipping
    max_val = np.max(np.abs(noisy))
    if max_val > 1.0:
        noisy = noisy / max_val
        
    return noisy

def generate_noisy_dataset(clean_dir, musan_processed_dir, output_dir, target_sr=16000):
    splits = ['train', 'dev', 'test']
    out_splits = ['train', 'dev', 'test']
    noise_types = ['noise', 'music', 'speech'] # Using speech as babble representation
    snr_levels = [0, 5, 10, 15]

    for split, out_split in zip(splits, out_splits):
        print(f"\\nProcessing split: {split}")
        clean_split_dir = os.path.join(clean_dir, split)
        out_split_dir = os.path.join(output_dir, 'noisy', out_split)
        os.makedirs(out_split_dir, exist_ok=True)
        
        clean_files = glob.glob(os.path.join(clean_split_dir, '**', '*.wav'), recursive=True)
        if not clean_files:
            clean_files = glob.glob(os.path.join(clean_split_dir, '*.wav'))
            
        print(f"Found {len(clean_files)} clean files for {split}")
        clean_files = clean_files[:5000]
        
        # Load available noise files
        noise_files_map = {}
        for ntype in noise_types:
            n_files = glob.glob(os.path.join(musan_processed_dir, ntype, '*.wav'))
            if n_files:
                noise_files_map[ntype] = n_files

        if not noise_files_map:
            print("No processed MUSAN noise files found. Please run preprocessing first.")
            return

        from concurrent.futures import ThreadPoolExecutor
        def process_one_file(clean_path):
            try:
                clean_audio, _ = librosa.load(clean_path, sr=target_sr, mono=True)
            except Exception as e:
                return
                
            # Randomly select noise type and file
            selected_noise_type = random.choice(list(noise_files_map.keys()))
            noise_path = random.choice(noise_files_map[selected_noise_type])
            
            try:
                noise_audio, _ = librosa.load(noise_path, sr=target_sr, mono=True)
            except Exception as e:
                return
                
            # Ensure noise is at least as long as clean audio
            if len(noise_audio) < len(clean_audio):
                repeats = int(np.ceil(len(clean_audio) / len(noise_audio)))
                noise_audio = np.tile(noise_audio, repeats)
                
            # Cut noise to match clean length randomly
            start_idx = random.randint(0, len(noise_audio) - len(clean_audio))
            noise_segment = noise_audio[start_idx : start_idx + len(clean_audio)]
            
            # Select SNR and mix
            selected_snr = random.choice(snr_levels)
            noisy_audio = mix_audio(clean_audio, noise_segment, selected_snr)
            
            # Save
            file_name = os.path.basename(clean_path)
            # Add metadata to filename for easy extraction later
            base_name, ext = os.path.splitext(file_name)
            out_name = f"{base_name}_{selected_noise_type}_{selected_snr}dB{ext}"
            out_path = os.path.join(out_split_dir, out_name)
            
            sf.write(out_path, noisy_audio, target_sr, subtype='PCM_16')
            
        with ThreadPoolExecutor() as executor:
            list(tqdm(executor.map(process_one_file, clean_files), total=len(clean_files), desc=f"Mixing {split}"))

def verify_alignment(clean_dir, noisy_dir, output_split='train', num_samples=20):
    print(f"\\n--- Verification Report ({output_split}) ---")
    noisy_split_dir = os.path.join(noisy_dir, output_split)
    noisy_files = glob.glob(os.path.join(noisy_split_dir, '*.wav'))
    
    if not noisy_files:
        print("No noisy files found for verification.")
        return
        
    samples = random.sample(noisy_files, min(num_samples, len(noisy_files)))
    success = True
    
    for noisy_path in samples:
        filename = os.path.basename(noisy_path)
        # Parse original filename from noisy filename convention
        # Format: originalname_noisetype_snrdB.wav
        parts = filename.replace('.wav', '').split('_')
        original_base = "_".join(parts[:-2]) # Reconstruct original name
        
        # Searching for original file in clean dir (assuming recursive search needed)
        clean_search = glob.glob(os.path.join(clean_dir, '**', f"{original_base}.wav"), recursive=True)
        if not clean_search:
            print(f"Failed to find original clean file for {filename}")
            success = False
            continue
            
        clean_path = clean_search[0]
        
        c_audio, c_sr = librosa.load(clean_path, sr=None)
        n_audio, n_sr = librosa.load(noisy_path, sr=None)
        
        if c_sr != n_sr:
            print(f"Mismatch SR: {filename} (Clean {c_sr}, Noisy {n_sr})")
            success = False
        if len(c_audio) != len(n_audio):
            print(f"Mismatch Samples: {filename} (Clean {len(c_audio)}, Noisy {len(n_audio)})")
            success = False
            
    if success:
        print(f"Successfully verified {len(samples)} pairs! Exact alignment confirmed.")
    print("-------------------------------------------\\n")

if __name__ == '__main__':
    clean_dir = 'D:\\project\\processed\\clean'
    musan_processed = 'D:\\project\\processed\\noise'
    output_dir = 'D:\\project\\processed'
    
    generate_noisy_dataset(clean_dir, musan_processed, output_dir)
    verify_alignment(clean_dir, os.path.join(output_dir, 'noisy'), 'train')
