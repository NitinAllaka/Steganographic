import streamlit as st
import io
from PIL import Image
import soundfile as sf
import numpy as np
from .packaging import extract_payload
from .image_lsb import extract_lsb_image
from .audio_lsb import extract_lsb_audio

def show_extract_page():
    st.title("🔓 Extract Secret Data")
    st.markdown("Recover hidden files from steganographic carriers")
    
    stego_file = st.file_uploader("Upload Stego File", type=['png', 'wav', 'jpg', 'mp3'])
    
    if stego_file:
        # Detect type
        file_type = "unknown"
        if stego_file.type.startswith('image') or stego_file.name.endswith('.png'):
            file_type = "image"
            st.image(stego_file, caption="Uploaded Stego File", width=300)
        elif stego_file.type.startswith('audio') or stego_file.name.endswith('.wav'):
            file_type = "audio"
            st.audio(stego_file)
            
        password = st.text_input("Password", type="password")
        
        if st.button("🔓 Extract Payload", type="primary"):
            if not password:
                st.error("Password required!")
                return
                
            with st.spinner("Extracting..."):
                try:
                    payload_bytes = None
                    
                    if file_type == "image":
                        img = Image.open(stego_file)
                        # Extract raw bits/bytes from carrier
                        raw_extracted = extract_lsb_image(img, password)
                        # Process header + decrypt
                        payload_bytes = extract_payload(raw_extracted, password)
                        
                    elif file_type == "audio":
                        # Soundfile read
                        stego_file.seek(0)
                        raw_extracted = extract_lsb_audio(stego_file, password)
                        payload_bytes = extract_payload(raw_extracted, password)
                        
                    else:
                        st.error("Unsupported file type")
                        return

                    if payload_bytes:
                        st.success("✅ Extraction successful!")
                        st.balloons()
                        
                        # Auto-detect file extension
                        import imghdr
                        import io
                        
                        ext = "bin"
                        mime = "application/octet-stream"
                        
                        # Simple magic byte checks
                        if payload_bytes.startswith(b'\x89PNG\r\n\x1a\n'):
                            ext = "png"
                            mime = "image/png"
                        elif payload_bytes.startswith(b'\xff\xd8'):
                            ext = "jpg"
                            mime = "image/jpeg"
                        elif payload_bytes.startswith(b'RIFF') and payload_bytes[8:12] == b'WEBP':
                            ext = "webp"
                            mime = "image/webp"
                        elif payload_bytes.startswith(b'RIFF') and payload_bytes[8:12] == b'WAVE':
                            ext = "wav"
                            mime = "audio/wav"
                        elif payload_bytes.startswith(b'%PDF'):
                            ext = "pdf"
                            mime = "application/pdf"
                        elif payload_bytes.startswith(b'ID3') or payload_bytes.startswith(b'\xff\xfb'):
                            ext = "mp3"
                            mime = "audio/mpeg"
                        
                        col_preview, col_download = st.columns(2)
                        
                        with col_preview:
                            st.write(f"Detected Type: **{ext.upper()}**")
                            # Preview if possible
                            if mime.startswith('image'):
                                try:
                                    st.image(payload_bytes, caption=f"Extracted {ext.upper()}", use_container_width=True)
                                except:
                                    st.warning("Could not preview image")
                            elif mime.startswith('audio'):
                                st.audio(payload_bytes, format=mime)
                        
                        with col_download:
                            filename = st.text_input("Save as:", value=f"secret.{ext}")
                            
                            st.download_button("📥 Download Extracted File", 
                                             data=payload_bytes, 
                                             file_name=filename,
                                             mime=mime)
                        
                except ValueError as ve:
                    st.error(f"Extraction Failed: {str(ve)}")
                    st.warning("Possible causes: Wrong password, corrupted file, or wrong algorithm.")
                except Exception as e:
                    st.error(f"An unexpected error occurred: {str(e)}")
