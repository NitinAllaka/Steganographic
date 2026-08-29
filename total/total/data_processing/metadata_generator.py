import os
import glob
import csv
import librosa
from tqdm import tqdm

def generate_metadata_csv(processed_dir, clean_dir_base):
    splits = [('train', 'train'), ('dev', 'dev'), ('test', 'test')]
    
    for noisy_split, clean_split in splits:
        noisy_dir = os.path.join(processed_dir, 'noisy', noisy_split)
        csv_path = os.path.join(processed_dir, f'metadata_{noisy_split}.csv')
        
        noisy_files = glob.glob(os.path.join(noisy_dir, '*_*dB.wav'))
        if not noisy_files:
            print(f"No files found in {noisy_dir}, skipping CSV generation.")
            continue
            
        print(f"Generating metadata for {noisy_split} split...")
        
        def process_noisy_file(noisy_path):
            filename = os.path.basename(noisy_path)
            try:
                parts = filename.replace('.wav', '').split('_')
                snr_db = int(parts[-1].replace('dB', ''))
                noise_type = parts[-2]
                original_name = "_".join(parts[:-2]) + ".wav"
            except Exception:
                return None
            
            try:
                spk_id = original_name.split('-')[0]
                chap_id = original_name.split('-')[1]
                clean_path = os.path.join(clean_dir_base, clean_split, spk_id, chap_id, original_name)
            except:
                clean_path = os.path.join(clean_dir_base, clean_split, original_name)
                
            try:
                duration = librosa.get_duration(path=noisy_path)
                sr = librosa.get_samplerate(noisy_path)
            except Exception:
                duration, sr = 0, 16000
                
            return [clean_path, noisy_path, noise_type, snr_db, duration, sr]

        from concurrent.futures import ThreadPoolExecutor
        results = []
        with ThreadPoolExecutor() as executor:
            for res in tqdm(executor.map(process_noisy_file, noisy_files), total=len(noisy_files), desc=f"Processing {noisy_split}"):
                if res is not None:
                    results.append(res)
                    
        with open(csv_path, mode='w', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(['clean_path', 'noisy_path', 'noise_type', 'snr_db', 'duration', 'sample_rate'])
            writer.writerows(results)
        
        print(f"Saved {csv_path}")

if __name__ == '__main__':
    processed_dir = 'D:\\project\\processed'
    clean_dir_base = 'D:\\project\\processed\\clean'
    generate_metadata_csv(processed_dir, clean_dir_base)
