import os
import glob
import librosa
import soundfile as sf
import numpy as np
from tqdm import tqdm

def process_musan(input_dir, output_dir, target_sr=16000, max_seconds=3):
    '''
    Processes MUSAN dataset by converting, scaling, and segmenting audio files.
    '''
    subsets = ['noise', 'music', 'speech']
    chunk_samples = target_sr * max_seconds

    for subset in subsets:
        in_subset_dir = os.path.join(input_dir, subset)
        out_subset_dir = os.path.join(output_dir, subset)
        os.makedirs(out_subset_dir, exist_ok=True)

        # Allow various extensions or explicitly specify
        files = glob.glob(os.path.join(in_subset_dir, '**', '*.wav'), recursive=True)
        if not files:
             # handle possible misnamed dir layout assuming direct child files
             files = glob.glob(os.path.join(in_subset_dir, '*.wav'))
        
        print(f"Processing MUSAN subset: {subset} | Found {len(files)} files")

        file_idx = 0
        for f in tqdm(files, desc=f"Processing {subset}"):
            try:
                # 1. Load forcing mono and target SR
                audio, sr = librosa.load(f, sr=target_sr, mono=True)
            except Exception as e:
                # Safely ignore corrupted files
                print(f"Error reading {f}: {e}")
                continue
            
            # 2. Normalize to [-1, 1]
            if len(audio) > 0:
                max_val = np.abs(audio).max()
                if max_val > 0:
                    audio = audio / max_val
            
            # 3. Segment into max_seconds chunks
            num_chunks = len(audio) // chunk_samples
            
            if num_chunks == 0:
                continue # Discard if shorter than 3 seconds
            
            for i in range(num_chunks):
                start_idx = i * chunk_samples
                end_idx = start_idx + chunk_samples
                chunk = audio[start_idx:end_idx]
                
                out_path = os.path.join(out_subset_dir, f"{subset}_seg_{file_idx}_{i}.wav")
                # 4. Save to 16-bit PCM
                sf.write(out_path, chunk, target_sr, subtype='PCM_16')
                
            file_idx += 1

if __name__ == '__main__':
    # Default Paths assuming user setup
    input_musan = 'D:\\project\\DataSet\\musan'
    output_dir = 'D:\\project\\processed'
    if os.path.exists(input_musan):
        process_musan(input_musan, output_dir)
    else:
        print(f"MUSAN path {input_musan} not found. Please verify location.")
