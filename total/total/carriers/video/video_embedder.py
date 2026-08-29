import os
import sys
import numpy as np
import logging
import cv2
import struct
import subprocess
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from carriers.base_carrier import BaseCarrier

logger = logging.getLogger(__name__)

# --- DIAGNOSTIC MODE ---
# Set to True to enable explicit console logging of frame modifications and extraction mapping natively.
DEBUG_MODE = True

class VideoCarrier(BaseCarrier):
    """
    Video Steganography achieved through true Spatial Frame LSB embedding natively.
    Utilizes mathematically lossless codecs (FFV1) via FFmpeg to guarantee 100% bit preservation 
    across sequence encoding. Bypasses lossy destruction while maintaining structural video bounds.
    """
    
    def _extract_audio(self, carrier_path, audio_path):
        res = subprocess.run(["ffmpeg", "-y", "-i", carrier_path, "-map", "0:a:0", "-c:a", "copy", audio_path], 
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return res.returncode == 0 and os.path.exists(audio_path)
            
    def capacity(self, carrier_path: str) -> int:
        cap = cv2.VideoCapture(carrier_path)
        if not cap.isOpened():
            return 0
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cap.release()
        
        # We use only the Blue channel (1 channel) to minimize visual degradation
        # Minus 128 bits for header
        total_bits = (width * height * frame_count) - 128
        return int(total_bits // 8) if total_bits > 0 else 0
                
    def embed(self, carrier_path: str, payload_bytes: bytes, output_path: str) -> str:
        target_cap = self.capacity(carrier_path)
        if len(payload_bytes) > target_cap:
            raise ValueError(f"Video array capacity overflow. Payload limits strictly {target_cap} bytes.")
            
        # We use a highly efficient lossless codec format (.mp4 with libx264rgb -crf 0)
        out_path = os.path.splitext(output_path)[0] + ".mp4"
        
        import shutil
        with tempfile.TemporaryDirectory() as temp_dir:
            audio_path = os.path.join(temp_dir, "extracted_audio.m4a")
            has_audio = self._extract_audio(carrier_path, audio_path)
            
            raw_vid_path = os.path.join(temp_dir, "raw_stego.mp4")
            
            cap = cv2.VideoCapture(carrier_path)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            if fps == 0 or np.isnan(fps): fps = 30.0
            
            ffmpeg_cmd = [
                'ffmpeg', '-y',
                '-f', 'rawvideo',
                '-vcodec', 'rawvideo',
                '-s', f'{width}x{height}',
                '-pix_fmt', 'bgr24',
                '-r', str(fps),
                '-i', '-',
                '-c:v', 'libx264rgb',  # mathematically lossless for RGB/BGR
                '-crf', '0',
                '-preset', 'fast',
                raw_vid_path
            ]
            
            proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            
            payload_bits = np.unpackbits(np.frombuffer(payload_bytes, dtype=np.uint8))
            total_payload_bits = len(payload_bits)
            
            bits_per_frame = int(np.ceil(total_payload_bits / max(1, frame_count)))
            
            # Header: SECUREv2 (8) + payload_len (4) + bits_per_frame (4) = 16 bytes = 128 bits
            header_bytes = b"SECUREv2" + struct.pack(">II", len(payload_bytes), bits_per_frame)
            header_bits = np.unpackbits(np.frombuffer(header_bytes, dtype=np.uint8))
            
            bits_embedded = 0
            frame_idx = 0
            
            while True:
                ret, frame = cap.read()
                if not ret: break
                
                # Flatten the Blue channel for embedding
                blue_channel = frame[:,:,0].flatten()
                
                start_idx = 0
                if frame_idx == 0:
                    # Embed 128-bit deterministic header
                    blue_channel[:128] = (blue_channel[:128] & ~1) | header_bits
                    start_idx = 128
                    if DEBUG_MODE:
                        logger.info(f"[DIAGNOSTIC] Header embedded natively in frame 0.")
                
                if bits_embedded < total_payload_bits:
                    bits_to_embed_now = min(bits_per_frame, total_payload_bits - bits_embedded)
                    
                    # Spatially pseudo-randomize pixel selection to avoid structured artifacts
                    rng = np.random.default_rng(seed=frame_idx)
                    available_indices = len(blue_channel) - start_idx
                    selected_indices = rng.choice(available_indices, bits_to_embed_now, replace=False) + start_idx
                    
                    # Embed LSBs in Blue channel
                    blue_channel[selected_indices] = (blue_channel[selected_indices] & ~1) | payload_bits[bits_embedded : bits_embedded + bits_to_embed_now]
                    
                    if DEBUG_MODE and frame_idx < 5:
                        logger.info(f"[DIAGNOSTIC] Frame {frame_idx}: Embedded {bits_to_embed_now} distributed payload bits.")
                        
                    bits_embedded += bits_to_embed_now
                    
                frame[:,:,0] = blue_channel.reshape((height, width))
                proc.stdin.write(frame.tobytes())
                frame_idx += 1
                
            proc.stdin.close()
            proc.wait()
            cap.release()
            
            if DEBUG_MODE:
                logger.info(f"[DIAGNOSTIC] Total Embedded Payload Bits: {bits_embedded} / {total_payload_bits}.")
            
            if has_audio:
                subprocess.run(["ffmpeg", "-y", "-i", raw_vid_path, "-i", audio_path, 
                                "-map", "0:v:0", "-map", "1:a:0?", 
                                "-c:v", "copy", "-c:a", "copy", out_path], 
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            else:
                shutil.move(raw_vid_path, out_path)
                           
        logger.info(f"Optimized Video carrier generated safely with PRNG distribution: {out_path}")
        return out_path
        
    def extract(self, carrier_path: str) -> bytes:
        cap = cv2.VideoCapture(carrier_path)
        
        extracted_bits = []
        payload_len = None
        bits_per_frame = None
        total_payload_bits = None
        
        frame_idx = 0
        bits_extracted = 0
        
        while True:
            ret, frame = cap.read()
            if not ret: break
            
            blue_channel = frame[:,:,0].flatten()
            start_idx = 0
            
            if frame_idx == 0:
                # Extract 128-bit deterministic header
                header_bits = blue_channel[:128] & 1
                header_bytes = np.packbits(header_bits).tobytes()
                
                if header_bytes[:8] == b"SECUREv2":
                    payload_len, bits_per_frame = struct.unpack(">II", header_bytes[8:16])
                    total_payload_bits = payload_len * 8
                    if DEBUG_MODE:
                        logger.info(f"[DIAGNOSTIC] SECUREv2 Header mapped. Payload bits: {total_payload_bits}, per frame: {bits_per_frame}.")
                else:
                    logger.error("No valid SECUREv2 header found in video.")
                    cap.release()
                    return b""
                start_idx = 128
                
            if total_payload_bits is not None and bits_extracted < total_payload_bits:
                bits_to_extract_now = min(bits_per_frame, total_payload_bits - bits_extracted)
                
                rng = np.random.default_rng(seed=frame_idx)
                available_indices = len(blue_channel) - start_idx
                selected_indices = rng.choice(available_indices, bits_to_extract_now, replace=False) + start_idx
                
                chunk_bits = blue_channel[selected_indices] & 1
                extracted_bits.extend(chunk_bits)
                bits_extracted += bits_to_extract_now
                
                if DEBUG_MODE and frame_idx < 5:
                    logger.info(f"[DIAGNOSTIC] Extraction Frame {frame_idx}: Recovered {bits_to_extract_now} bits.")
            
            if total_payload_bits is not None and bits_extracted >= total_payload_bits:
                if DEBUG_MODE:
                    logger.info(f"[DIAGNOSTIC] Extraction complete successfully.")
                break
                
            frame_idx += 1
            
        cap.release()
        return np.packbits(extracted_bits).tobytes()
