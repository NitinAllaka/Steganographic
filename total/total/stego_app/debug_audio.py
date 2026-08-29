import numpy as np
import soundfile as sf
import io

def test_audio_lsb_integrity():
    print("Testing Audio LSB Integrity...")
    
    # 1. Create a simple int16 signal with specific LSBs
    # Alternating 0 and 1 LSBs
    orig_samples = np.array([100, 101, -100, -101], dtype=np.int16)
    sr = 44100
    
    print(f"Original: {orig_samples}")
    
    # 2. Write to bytes (simulating ST file uploader -> embed -> sf.write)
    buf = io.BytesIO()
    sf.write(buf, orig_samples, sr, format='WAV')
    buf.seek(0)
    
    # 3. Read back using CURRENT BROKEN LOGIC (default float read + manual scale)
    read_samples_float, _ = sf.read(buf)
    print(f"Read (float): {read_samples_float}")
    
    # Current broken logic:
    recovered_samples = (read_samples_float * 32767).astype(np.int16)
    print(f"Recovered (broken logic): {recovered_samples}")
    
    if np.array_equal(orig_samples, recovered_samples):
        print("PASS: Logic works?")
    else:
        print("FAIL: Values changed! LSBs lost.")
        
    # 4. Read back using PROPOSED FIX (dtype='int16')
    buf.seek(0)
    read_samples_int, _ = sf.read(buf, dtype='int16')
    print(f"Read (dtype='int16'): {read_samples_int}")
    
    if np.array_equal(orig_samples, read_samples_int):
        print("PASS: Proposed fix works.")
    else:
        print("FAIL: Proposed fix failed.")

if __name__ == "__main__":
    test_audio_lsb_integrity()
