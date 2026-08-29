import os
import random
import warnings
import numpy as np
import librosa
import soundfile as sf
from pathlib import Path
from tqdm import tqdm

# ==============================================================================
# CONFIGURATION
# ==============================================================================
# Audio specifications
SR = 16000
CHUNK_SEC = 3.0
CHUNK_SAMPLES = int(SR * CHUNK_SEC)
SNRS = [0, 5, 10, 15]

# Path configurations
RAW_DIR = Path("D:/project/DataSet")
OUT_DIR = Path("D:/project/processed")

# Dataset mappings
LIBRISPEECH_MAP = {
    "train-clean-100 (1)": "train",
    "dev-clean": "dev",
    "test-clean": "test"
}

MUSAN_MAP = {
    "noise": "noise",
    "music": "music",
    "speech": "babble"
}

# Ignore librosa audioread warnings for cleaner output
warnings.filterwarnings('ignore')

# ==============================================================================
# UTILITY FUNCTIONS 
# ==============================================================================

def setup_directories():
    """Creates the necessary output directory structure."""
    dirs = [
        "clean/train", "clean/dev", "clean/test",
        "noise/noise", "noise/music", "noise/babble",
        "noisy/train", "noisy/dev", "noisy/test"
    ]
    for d in dirs:
        (OUT_DIR / d).mkdir(parents=True, exist_ok=True)

def load_and_preprocess(filepath):
    """Loads, converts to mono/16kHz, trims silence and normalizes audio."""
    try:
        # Load audio (automatically resamples and converts to mono)
        y, _ = librosa.load(filepath, sr=SR, mono=True)
        
        # Trim leading/trailing silence
        y, _ = librosa.effects.trim(y, top_db=30)
        
        # Normalize to [-1, 1]
        if len(y) > 0:
            max_val = np.max(np.abs(y))
            if max_val > 0:
                y = y / max_val
                
        return y
    except Exception as e:
        return None

def segment_audio(y):
    """Segments audio into fixed CHUNK_SAMPLES chunks, discarding remainders."""
    segments = []
    num_segments = len(y) // CHUNK_SAMPLES
    for i in range(num_segments):
        start = i * CHUNK_SAMPLES
        end = start + CHUNK_SAMPLES
        segments.append(y[start:end])
    return segments

def mix_signals(clean, noise, snr_db):
    """Mixes clean speech and noise at a specified SNR (in dB)."""
    # Ensure noise length matches clean length
    if len(noise) > len(clean):
        start = random.randint(0, len(noise) - len(clean))
        noise = noise[start:start + len(clean)]
    elif len(noise) < len(clean):
        noise = np.tile(noise, int(np.ceil(len(clean) / len(noise))))[:len(clean)]

    # Calculate signal powers
    clean_power = np.sum(clean**2) / len(clean) + 1e-8
    noise_power = np.sum(noise**2) / len(noise) + 1e-8

    # Calculate required scaling factor for target SNR
    target_noise_power = clean_power / (10 ** (snr_db / 10))
    scale = np.sqrt(target_noise_power / noise_power)

    # Mix and prevent clipping
    mixed = clean + noise * scale
    max_val = np.max(np.abs(mixed))
    if max_val > 1.0:
        mixed /= max_val
        
    return mixed

# ==============================================================================
# PIPELINE STAGES
# ==============================================================================

def process_librispeech():
    """Processes clean LibriSpeech data into fixed chunks."""
    for raw_folder, split_name in LIBRISPEECH_MAP.items():
        in_dir = RAW_DIR / raw_folder
        out_dir = OUT_DIR / "clean" / split_name

        if not in_dir.exists():
            print(f"Directory not found: {in_dir}")
            continue

        # Find all flac/wav files
        files = list(in_dir.rglob("*.flac")) + list(in_dir.rglob("*.wav"))
        
        for filepath in tqdm(files, desc=f"Processing Clean ({split_name})"):
            y = load_and_preprocess(filepath)
            
            # Discard if corrupted or shorter than required length
            if y is None or len(y) < CHUNK_SAMPLES:
                continue

            segments = segment_audio(y)
            orig_filename = filepath.stem
            
            # Extract speaker ID based on LibriSpeech convention (speaker-chapter-utterance)
            parts = orig_filename.split('-')
            speaker_id = parts[0] if len(parts) > 1 else "unknown"

            # Save segments
            for i, seg in enumerate(segments):
                out_name = f"{speaker_id}_{orig_filename}_{i:03d}.wav"
                sf.write(out_dir / out_name, seg, SR, subtype='PCM_16')


def process_musan():
    """Processes MUSAN noise dataset into fixed chunks."""
    musan_base = RAW_DIR / "musan" / "musan"
    
    for raw_folder, split_name in MUSAN_MAP.items():
        in_dir = musan_base / raw_folder
        out_dir = OUT_DIR / "noise" / split_name

        if not in_dir.exists():
            print(f"Directory not found: {in_dir}")
            continue

        files = list(in_dir.rglob("*.wav"))
        
        for filepath in tqdm(files, desc=f"Processing Noise ({raw_folder})"):
            y = load_and_preprocess(filepath)
            
            if y is None or len(y) < CHUNK_SAMPLES:
                continue

            segments = segment_audio(y)
            for i, seg in enumerate(segments):
                out_name = f"{filepath.stem}_{i:03d}.wav"
                sf.write(out_dir / out_name, seg, SR, subtype='PCM_16')


def generate_noisy():
    """Mixes clean speech with random noise at random SNRs."""
    # Gather all available processed noise files
    noise_files = []
    for category in ["noise", "music", "babble"]:
        noise_files.extend(list((OUT_DIR / "noise" / category).glob("*.wav")))

    if not noise_files:
        print("No processed noise files found. Skipping noisy mixing.")
        return

    # Process each standard split
    for split in ["train", "dev", "test"]:
        clean_dir = OUT_DIR / "clean" / split
        noisy_dir = OUT_DIR / "noisy" / split

        clean_files = list(clean_dir.glob("*.wav"))
        
        for clean_path in tqdm(clean_files, desc=f"Mixing Noisy ({split})"):
            # Load clean chunk
            clean_y, _ = librosa.load(clean_path, sr=SR, mono=True)

            # Randomly select noise and SNR
            noise_path = random.choice(noise_files)
            noise_y, _ = librosa.load(noise_path, sr=SR, mono=True)
            snr = random.choice(SNRS)

            # Mix
            mixed = mix_signals(clean_y, noise_y, snr)

            # Save using identical filename as clean counterpart
            sf.write(noisy_dir / clean_path.name, mixed, SR, subtype='PCM_16')

# ==============================================================================
# MAIN EXECUTION
# ==============================================================================

def main():
    print("Starting Preprocessing Pipeline...")
    setup_directories()
    
    print("\n[1/3] Processing LibriSpeech Clean Data...")
    process_librispeech()
    
    print("\n[2/3] Processing MUSAN Noise Data...")
    process_musan()
    
    print("\n[3/3] Generating Noisy Mixtures...")
    generate_noisy()
    
    print("\nPipeline Completed Successfully.")

if __name__ == "__main__":
    main()
