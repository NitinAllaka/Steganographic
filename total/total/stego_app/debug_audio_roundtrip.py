import io
import soundfile as sf
import numpy as np
from stego.packaging import prepare_payload, extract_payload
from stego.audio_lsb import embed_lsb_audio, extract_lsb_audio

def test_audio_roundtrip():
    print("Starting Audio Roundtrip Test...")
    PASSWORD = "TestPassword123"
    PAYLOAD = b"Secret Message " * 10
    
    # 1. Create dummy WAV
    sr = 44100
    # Use simple integer values
    samples = np.zeros(sr, dtype=np.int16)
    for i in range(100):
        samples[i] = i # 0, 1, 2...
        
    print(f"Created base samples. First 10: {samples[:10]}")
    
    # 2. Prepare Payload
    ready = prepare_payload(PAYLOAD, PASSWORD, compress=False, ecc_parity=32)
    print(f"Payload prepared. Length: {len(ready)}")
    
    # 3. Simulate process
    with io.BytesIO() as wav_buf:
        sf.write(wav_buf, samples, sr, format='WAV')
        wav_buf.seek(0)
        
        # Embed
        print("Embedding...")
        stego_samples, new_sr = embed_lsb_audio(wav_buf, ready, PASSWORD)
        print(f"Stego samples first 10: {stego_samples[:10]}")
        
        # Check difference
        diff = stego_samples - samples
        print(f"Differences in first 100 samples: {np.count_nonzero(diff[:100])}")
        
        # Save Stego
        with io.BytesIO() as stego_buf:
            sf.write(stego_buf, stego_samples, new_sr, format='WAV')
            stego_buf.seek(0)
            
            # Extract
            print("Extracting...")
            try:
                raw = extract_lsb_audio(stego_buf, PASSWORD)
                print(f"Raw extracted length: {len(raw)}")
                
                extracted = extract_payload(raw, PASSWORD)
                print(f"Extracted payload prefix: {extracted[:20]}")
                
                if extracted == PAYLOAD:
                    print("SUCCESS: Payload matches.")
                else:
                    print("FAILURE: Payload mismatch.")
                    
            except Exception as e:
                print(f"FAILURE EXCEPTION: {e}")
                import traceback
                traceback.print_exc()

if __name__ == "__main__":
    test_audio_roundtrip()
