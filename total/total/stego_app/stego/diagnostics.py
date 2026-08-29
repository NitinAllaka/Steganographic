import streamlit as st
import numpy as np
import io
import os
from PIL import Image
import soundfile as sf
import tempfile
from .image_lsb import embed_lsb_image, extract_lsb_image
from .audio_lsb import embed_lsb_audio, extract_lsb_audio
from .packaging import prepare_payload, extract_payload
from .utils import calculate_image_metrics
import shutil

def run_image_robustness_test(original_img, password):
    """
    Test JPEG compression robustness.
    """
    st.write("### 🖼️ Image Robustness Test (JPEG Compression)")
    
    # 1. Embed a dummy payload
    dummy_payload = b"A" * 1000 # 1KB
    try:
        ready_payload = prepare_payload(dummy_payload, password, compress=False, ecc_parity=32)
        stego_img = embed_lsb_image(original_img, ready_payload, password)
    except Exception as e:
        st.error(f"Skipping test: Could not embed dummy payload. {str(e)}")
        return

    results = []
    qualities = [95, 90, 85, 80, 75, 70]
    
    progress_bar = st.progress(0)
    
    for i, q in enumerate(qualities):
        # Save as JPEG
        buf = io.BytesIO()
        stego_img.save(buf, format="JPEG", quality=q)
        buf.seek(0)
        
        # Try extract
        status = "❌ Failed"
        try:
            jpg_img = Image.open(buf)
            raw = extract_lsb_image(jpg_img, password)
            extracted = extract_payload(raw, password)
            if extracted == dummy_payload:
                status = "✅ Success"
            else:
                 status = "❌ Corrupted"
        except Exception:
            status = "❌ Failed"
            
        results.append((q, status))
        progress_bar.progress((i + 1) / len(qualities))
        
    st.table(results)

def run_audio_robustness_test(wav_file, password):
    """
    Test MP3 transcoding robustness.
    """
    st.write("### 🎵 Audio Robustness Test (MP3 Transcoding)")
    st.info("Requires ffmpeg installed on system.")
    
    # Determine FFmpeg path
    ffmpeg_exe = "ffmpeg" # Default to system path
    local_ffmpeg = os.path.join(os.path.dirname(os.path.dirname(__file__)), "bin", "ffmpeg.exe")
    if os.path.exists(local_ffmpeg):
        ffmpeg_exe = local_ffmpeg
    elif shutil.which("ffmpeg") is None:
        st.warning("⚠️ FFmpeg is missing. Audio robustness tests require FFmpeg for MP3 conversion.")
        if st.button("Download & Install FFmpeg (Portable)"):
             with st.spinner("Downloading FFmpeg (approx 100MB)... this may take a minute"):
                 try:
                     import urllib.request
                     import zipfile
                     
                     url = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
                     data = urllib.request.urlopen(url).read()
                     
                     base_dir = os.path.dirname(os.path.dirname(__file__))
                     bin_dir = os.path.join(base_dir, "bin")
                     os.makedirs(bin_dir, exist_ok=True)
                     
                     with zipfile.ZipFile(io.BytesIO(data)) as z:
                        for name in z.namelist():
                            if name.endswith("bin/ffmpeg.exe"):
                                with z.open(name) as src, open(os.path.join(bin_dir, "ffmpeg.exe"), "wb") as dst:
                                    shutil.copyfileobj(src, dst)
                                break
                     
                     st.success("FFmpeg installed! Please click 'Run Robustness Tests' again.")
                     st.rerun()
                 except Exception as e:
                     st.error(f"Automatic installation failed: {e}")
        return

    # 1. Embed dummy payload
    dummy_payload = b"B" * 500
    try:
        wav_file.seek(0)
        ready_payload = prepare_payload(dummy_payload, password, compress=False, ecc_parity=32)
        stego_samples, sr = embed_lsb_audio(wav_file, ready_payload, password)
    except Exception as e:
        st.error(f"Skipping test: Could not embed dummy payload. {str(e)}")
        return

    # Use temp files for ffmpeg
    import subprocess
    
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_wav, \
         tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as tmp_mp3, \
         tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_recovered:
             
        sf.write(tmp_wav.name, stego_samples, sr)
        tmp_wav.close()
        tmp_mp3.close()
        tmp_recovered.close()
        
        # Transcode using subprocess
        # cmd = f"ffmpeg -y -i {tmp_wav.name} -b:a 128k {tmp_mp3.name}"
        try:
            # 1. WAV -> MP3
            cmd1 = [ffmpeg_exe, "-y", "-i", tmp_wav.name, "-b:a", "128k", tmp_mp3.name]
            result1 = subprocess.run(cmd1, capture_output=True, text=True)
            
            if result1.returncode != 0:
                st.error(f"FFmpeg MP3 conversion failed:\n{result1.stderr}")
                status = "❌ FFmpeg Error"
            else:
                # 2. MP3 -> WAV (for reading)
                cmd2 = [ffmpeg_exe, "-y", "-i", tmp_mp3.name, tmp_recovered.name]
                result2 = subprocess.run(cmd2, capture_output=True, text=True)
                
                if result2.returncode != 0:
                     st.error(f"FFmpeg decoding failed:\n{result2.stderr}")
                     status = "❌ FFmpeg Error"
                else:
                     try:
                         raw = extract_lsb_audio(tmp_recovered.name, password)
                         extracted = extract_payload(raw, password)
                         if extracted == dummy_payload:
                             status = "✅ Success"
                         else:
                             status = "❌ Corrupted"
                     except Exception as e:
                         # status = f"❌ Failed ({str(e)})" 
                         # Keep it short
                         status = "❌ Failed"
                         
            st.write(f"**MP3 128kbps Transcoding:** {status}")
            
        except Exception as e:
            st.error(f"Execution failed: {str(e)}")

        # Cleanup
        try:
            os.remove(tmp_wav.name)
            os.remove(tmp_mp3.name)
            os.remove(tmp_recovered.name)
        except:
            pass

def show_diagnostics_page():
    st.title("📊 Diagnostics & Testing")
    
    st.subheader("Robustness Analysis")
    st.markdown("Test how well your embedding survives compression.")
    
    test_file = st.file_uploader("Upload Test Carrier", type=['png', 'wav'])
    password = st.text_input("Test Password", value="SecureTest123")
    
    if st.button("Run Robustness Tests"):
        if not test_file:
            st.error("Please upload a file.")
            return
            
        if test_file.type.startswith('image'):
             img = Image.open(test_file)
             run_image_robustness_test(img, password)
        elif test_file.name.endswith('.wav'):
             run_audio_robustness_test(test_file, password)
