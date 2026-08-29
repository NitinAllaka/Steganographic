import numpy as np
from skimage.metrics import structural_similarity as ssim
from skimage.metrics import peak_signal_noise_ratio as psnr
from PIL import Image

def calculate_image_metrics(original: Image.Image, stego: Image.Image) -> dict:
    """
    Returns PSNR and SSIM between original and stego images.
    """
    # Convert images to numpy arrays, ensuring RGB mode
    orig_arr = np.array(original.convert('RGB'))
    stego_arr = np.array(stego.convert('RGB'))
    
    # Calculate PSNR
    # psnr throws a warning if images are identical (infinite PSNR), handle comfortably
    try:
        psnr_val = psnr(orig_arr, stego_arr, data_range=255)
    except:
        psnr_val = 100.0  # Cap at 100dB for display if identical

    # Calculate SSIM
    # win_size must be smaller than the image size. Default is 7.
    # If image is very small, we need to adjust, but standard carrier is usually large enough.
    try:
        ssim_val = ssim(orig_arr, stego_arr, channel_axis=2, data_range=255)
    except ValueError:
         # Fallback for very small images
        ssim_val = ssim(orig_arr, stego_arr, channel_axis=2, data_range=255, win_size=3)

    return {'psnr': psnr_val, 'ssim': ssim_val}

def calculate_audio_snr(original: np.ndarray, stego: np.ndarray) -> float:
    """
    Returns SNR in dB.
    """
    if original.shape != stego.shape:
        # Resize to match smaller length to compare overlapping part
        min_len = min(len(original), len(stego))
        original = original[:min_len]
        stego = stego[:min_len]

    noise = stego.astype(np.float64) - original.astype(np.float64)
    
    signal_power = np.mean(original ** 2)
    noise_power = np.mean(noise ** 2)
    
    if noise_power == 0:
        return 100.0  # Infinite SNR
        
    if signal_power == 0:
        return 0.0 # No signal
        
    snr_db = 10 * np.log10(signal_power / noise_power)
    return snr_db

def bytes_to_bits(data: bytes) -> list:
    """Convert bytes to list of bits (MSB first)."""
    bits = []
    for byte in data:
        for i in range(7, -1, -1):  # MSB to LSB
            bits.append((byte >> i) & 1)
    return bits

def bits_to_bytes(bits: list) -> bytes:
    """Convert list of bits back to bytes."""
    byte_array = bytearray()
    for i in range(0, len(bits), 8):
        byte = 0
        for j in range(8):
            if i+j < len(bits):
                byte = (byte << 1) | bits[i+j]
        byte_array.append(byte)
    return bytes(byte_array)
