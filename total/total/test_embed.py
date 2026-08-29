import numpy as np
import soundfile as sf
import os
import sys
sys.path.append('d:/project/major/total')

# 1. Generate fake audio
audio = np.random.uniform(-1, 1, 16000*3).astype(np.float32)
sf.write("test_carrier.wav", audio, 16000, subtype='PCM_16')

# 2. Embed
audio, sr = sf.read("test_carrier.wav")
audio_int16 = (audio * 32767).astype(np.int16)
payload_bytes = b"SECUREv1" + b"\x00\x00\x00\x10" + b"A"*16
payload_bits = np.unpackbits(np.frombuffer(payload_bytes, dtype=np.uint8))

for i, bit in enumerate(payload_bits):
    audio_int16[i] = (audio_int16[i] & ~1) | bit

# BAD WAY (current code)
stego_audio_bad = audio_int16.astype(np.float32) / 32767.0
sf.write("test_stego_bad.wav", stego_audio_bad, 16000)

audio_ext_bad, _ = sf.read("test_stego_bad.wav")
audio_int16_ext = (audio_ext_bad * 32767).astype(np.int16)
ext_bits = audio_int16_ext & 1
ext_bytes = np.packbits(ext_bits[:len(payload_bits)]).tobytes()
print("Extracted from bad write:", ext_bytes == payload_bytes, ext_bytes[:10])

# GOOD WAY (using PCM_16 directly with sf.write)
sf.write("test_stego_good.wav", audio_int16, 16000, subtype='PCM_16')

audio_ext_good, _ = sf.read("test_stego_good.wav", dtype='int16')
ext_bits = audio_ext_good & 1
ext_bytes = np.packbits(ext_bits[:len(payload_bits)]).tobytes()
print("Extracted from good write:", ext_bytes == payload_bytes, ext_bytes[:10])
