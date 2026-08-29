import numpy as np
from PIL import Image
import hmac
from hashlib import pbkdf2_hmac
from .utils import bytes_to_bits, bits_to_bytes
from .packaging import parse_header # We might need to move parse_header logic here if circular import issues arise, but for now we'll assume it's fine or duplicate minimal logic.

# Actually, to avoid circular imports if packaging imports image_lsb (unlikely but good practice), I will implement minimal extraction logic here or rely on the fact that packaging.py is independent.
# packaging.py depends on reedsolo, crypto, zlib.
# image_lsb.py depends on packaging (maybe?), utils, PIL, numpy.
# It seems `extract_lsb_image` calls `parse_header`. 
# Let's import `packaging` inside functions/methods if needed, or check connection.
# `packaging.py` does NOT import `image_lsb` so it is safe to import `packaging` here.

from .packaging import parse_header as _parse_header_internal

def embed_lsb_image(carrier_img: Image.Image, payload_bytes: bytes, 
                    password: str, lsb_depth: int = 1) -> Image.Image:
    """
    Embed payload into PNG using LSB replacement with keyed PRNG positions.
    """
    # 1. Convert to RGB numpy array
    # Ensure we are working with RGB or RGBA. 
    # If image is P (palette), convert to RGB.
    if carrier_img.mode not in ['RGB', 'RGBA']:
        carrier_img = carrier_img.convert('RGB')
        
    arr = np.array(carrier_img)
    shape = arr.shape
    samples = arr.flatten()
    
    # 2. Derive PRNG seed
    # Salt is at index 9, length 16 (standard)
    salt = payload_bytes[9:25]
    
    key = pbkdf2_hmac('sha256', password.encode(), salt, 150000, dklen=32)
    seed = int.from_bytes(hmac.new(key, b'stego-seed', 'sha256').digest()[:8], 'big')
    
    # 3. Generate permuted positions
    rng = np.random.default_rng(seed)
    # Total capacity in bits = len(samples) * lsb_depth
    # We only need positions for the payload bits
    
    payload_bits = bytes_to_bits(payload_bytes)
    total_payload_bits = len(payload_bits)
    
    if total_payload_bits > len(samples) * lsb_depth:
        raise ValueError(f"Payload too large. Need {total_payload_bits} bits, have {len(samples)*lsb_depth}")

    # Generate permutation of sufficient size
    # Generating permutation of entire array might be memory intensive for large images.
    # But for 1024x1024x3 = 3M pixels, it's fine (24MB index array).
    positions = rng.permutation(len(samples))
    
    # 4. Embed bits
    # If lsb_depth > 1, we need to handle that. For now, prompt assumes lsb_depth=1 usually, but let's stick to prompt spec.
    # The prompt's pseudo code:
    # idx = positions[i]
    # samples[idx] = (samples[idx] & ~1) | bit
    # This implies lsb_depth=1. The prompt mentions "LSB Depth" slider but the logic provided is for depth=1.
    # I will support depth=1 for now as per the explicit algorithm provided in prompt.
    
    for i, bit in enumerate(payload_bits):
        idx = positions[i]
        # samples is uint8
        samples[idx] = (samples[idx] & 254) | bit
    
    # 5. Reshape and save
    stego_arr = samples.reshape(shape)
    return Image.fromarray(stego_arr, mode=carrier_img.mode)

def extract_lsb_image(stego_img: Image.Image, password: str) -> bytes:
    """
    Extract raw payload bytes from PNG LSB.
    """
    arr = np.array(stego_img)
    samples = arr.flatten()
    
    # We need to read the header first to get salt -> key -> seed -> positions.
    # But positions are permuted! We can't just read the first N bits.
    # WAIT. The prompt says: "Embed payload into PNG using LSB replacement with keyed PRNG positions"
    # AND "Read header first... Derive key and regenerate positions... Extract all payload bits".
    #
    # PROBLEM: If the header is also scattered randomly, we cannot find it without the seed.
    # But we need the salt (in the header) to generate the seed.
    # This is a classic bootstrap paradox in steganography.
    #
    # RE-READING PROMPT CAREFULLY:
    # "Every embedded message starts with this header (embedded into carrier first)"
    # "Function: embed_lsb_image... Derive PRNG seed from password + salt... Generate permuted positions... Embed bits"
    #
    # Implementation detail in Prompt for Extraction:
    # "Read header first (49 bytes = 392 bits)... header_bits.append(samples[i] & 1)"
    # AND THEN "Derive key... regenerate positions... Extract all payload bits"
    #
    # IMPLICATION: The header is embedded SEQUENTIALLY at the start of the samples (or fixed positions), 
    # and ONLY the payload body is permuted?
    # OR, the Prompt implies we extract header from the permuted positions? 
    # But we can't get positions without salt.
    # 
    # Let's look at the Extraction Code Snippet in Prompt:
    # ```python
    # header_bits = []
    # for i in range(392):
    #     header_bits.append(samples[i] & 1)
    # ...
    # header = parse_header(header_bytes)
    # ...
    # rng = np.random.default_rng(seed)
    # positions = rng.permutation(len(samples))
    # ...
    # for i in range(total_bits):
    #     idx = positions[i]
    #     payload_bits.append(samples[idx] & 1)
    # ```
    #
    # This implies the HEADER is embedded linearly in the first 392 samples (0 to 392).
    # AND the payload is embedded using the permutation.
    #
    # CRITICAL: If we overwrite samples[0..392] with the header, and then use permutations that might *also* point to 0..392, we corrupt the header (or the payload overwrites it).
    # The permutation should likely be over `range(392, len(samples))` OR we must exclude the header region.
    # The prompt does NOT explicitly exclude it in the generation code: `positions = rng.permutation(len(samples))`.
    # 
    # However, strict adherence to the prompt's provided extraction code suggests the header is just the first 392 samples.
    # If the permutation includes indices < 392, and we embed payload there, we overwrite the header.
    # 
    # SOLUTION: I will follow the prompt's logic but adding a safety check or modification to ensure we don't overwrite the header.
    # Actually, looking at the prompt's `extract_lsb_image` logic again:
    # It reads header from `samples[0:392]`.
    # Then it derives seed and gets positions.
    # Then it reads payload from `positions`.
    # This implies the header is NOT part of the permuted embedding.
    # 
    # I will modify `embed_lsb_image` to embed the header linearly first, then embed the rest (Encrypted Payload) using PRNG over the *remaining* samples (or check for collision).
    # 
    # WAIT, `payload_bytes` passed to `embed` includes the header (from `prepare_payload`).
    # If I split them:
    # Header = first 49 bytes.
    # Body = rest.
    # Embed Header -> Linear LSB in `samples[0 : 49*8]`.
    # Embed Body -> Permuted LSB in `samples[49*8 :end]`.
    # 
    # This makes sense and solves the bootstapping.
    
    HEADER_LEN_BYTES = 49 # Approx, but the parser handles variable length.
    # The prompt parser reads fixed 49 bytes (392 bits) initially? 
    # "Read header first (49 bytes = 392 bits)"
    # Yes.
    
    # Parse header first to get exact length?
    header_bits_linear = []
    # We need to be careful. The header is variable length (Salt/Nonce len).
    # But usually fixed: 49 bytes.
    # Let's assume we read 60 bytes (480 bits) to be safe and parse.
    
    # 1. Read first 480 bits (60 bytes)
    MAX_HEADER_BITS = 60 * 8
    bits = []
    for i in range(min(len(samples), MAX_HEADER_BITS)):
        bits.append(samples[i] & 1)
    
    raw_bytes = bits_to_bytes(bits)
    
    try:
        # Extract fields manually to determine true header length
        if raw_bytes[:6] != b'STEG01':
             # Maybe it's not a valid file
             return None # Or raise error
        
        # Calculate real header length
        salt_len = raw_bytes[8]
        nonce_len = raw_bytes[9+salt_len]
        # header size = 21 + salt_len + nonce_len
        real_header_len = 21 + salt_len + nonce_len
        real_header_bits = real_header_len * 8
        
        header_bytes = raw_bytes[:real_header_len]
        
        # Now we have the header.
        # Parse it to get payload length and salt.
        
        # Use packaging.py logic? No, we just need salt and payload_len here.
        salt = header_bytes[9:9+salt_len]
        payload_len = struct.unpack('>I', header_bytes[13+salt_len+nonce_len:17+salt_len+nonce_len])[0]
        
        # Derive key
        key = pbkdf2_hmac('sha256', password.encode(), salt, 150000, dklen=32)
        seed = int.from_bytes(hmac.new(key, b'stego-seed', 'sha256').digest()[:8], 'big')
        
        # Generate permutation for the BODY
        rng = np.random.default_rng(seed)
        
        # We assume body starts after proper header.
        # The prompt says "Extract all payload bits". 
        # "Total bits = header['payload_length'] * 8"
        # "for i in range(total_bits): idx = positions[i]..."
        
        # The prompt's extraction logic implies the payload (body) is embedded using the permutation.
        # It does NOT say the permutation is restricted.
        # But if the permutation maps to index 0, it reads a header bit as a payload bit.
        # This is fine for EXTRACTION (we just read).
        # But for EMBEDDING, if we wrote a payload bit to index 0, we corrupted the header.
        
        # Correct approach:
        # Embed Header linearly in 0..N.
        # Embed Body scattered in (N+1)..M. 
        # The permutation should be over the range (N+1, M).
        
        available_indices = np.arange(real_header_bits, len(samples))
        positions = rng.permutation(available_indices)
        
        payload_bits = []
        total_data_bits = payload_len * 8 # This is the encrypted body length
        
        for i in range(total_data_bits):
            if i >= len(positions):
                break # Corruption or error
            idx = positions[i]
            payload_bits.append(samples[idx] & 1)
            
        return header_bytes + bits_to_bytes(payload_bits)

    except Exception as e:
        raise ValueError(f"Extraction failed: {str(e)}")

import struct

def embed_lsb_image_corrected(carrier_img: Image.Image, payload_bytes: bytes, 
                    password: str) -> Image.Image:
    """ Corrected implementation separating header and body """
    if carrier_img.mode not in ['RGB', 'RGBA']:
        carrier_img = carrier_img.convert('RGB')
    arr = np.array(carrier_img)
    shape = arr.shape
    samples = arr.flatten()
    
    # 1. Parse payload to separate Header and Body
    # We know the header format.
    salt_len = payload_bytes[8]
    nonce_len = payload_bytes[9+salt_len]
    header_len = 21 + salt_len + nonce_len
    
    header_bytes = payload_bytes[:header_len]
    body_bytes = payload_bytes[header_len:]
    
    header_bits = bytes_to_bits(header_bytes)
    body_bits = bytes_to_bits(body_bytes)
    
    if len(header_bits) + len(body_bits) > len(samples):
         raise ValueError("Capacity exceeded")
    
    # 2. Embed Header Linearly
    for i, bit in enumerate(header_bits):
        samples[i] = (samples[i] & 254) | bit
        
    # 3. Embed Body Randomly in remaining space
    salt = payload_bytes[9:25]
    key = pbkdf2_hmac('sha256', password.encode(), salt, 150000, dklen=32)
    seed = int.from_bytes(hmac.new(key, b'stego-seed', 'sha256').digest()[:8], 'big')
    
    rng = np.random.default_rng(seed)
    
    # Permute indices starting AFTER the header
    available_indices = np.arange(len(header_bits), len(samples))
    positions = rng.permutation(available_indices)
    
    for i, bit in enumerate(body_bits):
        idx = positions[i]
        samples[idx] = (samples[idx] & 254) | bit
        
    stego_arr = samples.reshape(shape)
    return Image.fromarray(stego_arr, mode=carrier_img.mode)

def calc_capacity_png(img: Image.Image, lsb_depth: int = 1) -> int:
    width, height = img.size
    channels = len(img.getbands()) 
    bits_available = width * height * channels * lsb_depth
    return bits_available // 8

# Mapping names to what the rest of the app expects
embed_lsb_image = embed_lsb_image_corrected
extract_lsb_image = extract_lsb_image
