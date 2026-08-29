# Usage Guide & Technical Details

## Binary Header Format
Every embedded message starts with a ~49-byte header:

| Byte | Field | Description |
|---|---|---|
| 0-5 | Magic | "STEG01" (ASCII) |
| 6 | Version | 0x01 |
| 7 | Flags | Bit0=ECC, Bit1=Compressed, Bit2=Text |
| 8 | Salt Len | 0x10 (16 bytes) |
| 9-24 | Salt | PBKDF2 Salt |
| 25 | Nonce Len | 0x0C (12 bytes) |
| 26-37 | Nonce | AES-GCM Nonce |
| 38 | Tag Len | 0x10 (16 bytes) |
| 39-40 | ECC Params | Byte1=N, Byte2=Parity |
| 41-44 | Payload Len | Big-endian uint32 |
| 45-48 | Header CRC | CRC32 of bytes 0-44 |

## Embedding Methods

### 1. Image LSB (PNG)
- **Best for:** Lossless images, high capacity.
- **Mechanism:** Replaces the Least Significant Bit of pixels in a pseudo-random order determined by the password.
- **Fragility:** Very fragile. Will not survive JPEG compression or resizing.

### 2. Audio LSB (WAV)
- **Best for:** Lossless audio (WAV), high capacity.
- **Mechanism:** Replaces LSB of audio samples.
- **Fragility:** Fragile. Will not survive MP3 compression.

### 3. JPEG DCT (Advanced)
- **Note:** Placeholder implementation.
- **Goal:** Robustness against JPEG compression.

### 4. Audio Spread Spectrum (Advanced)
- **Note:** Placeholder implementation.
- **Goal:** Robustness against MP3 compression and noise.

## Error Correction (ECC)
- **Algorithm:** Reed-Solomon.
- **Options:**
    - None: Max capacity, no protection.
    - RS-16: Can fix 8 byte errors per block.
    - RS-32: Can fix 16 byte errors per block (Recommended).
    - RS-64: Can fix 32 byte errors per block.
