import io
import os
import numpy as np
import matplotlib.pyplot as plt
import seaborn as plt_sns
import streamlit as st

class ComparativeVisualizer:
    """
    Stand-alone graphical generation class explicitly highlighting 'Before vs After' structural deviations across modes natively.
    """
    def __init__(self):
        plt_sns.set_theme(style="darkgrid", palette="muted")
        
    def _save_plot_to_buffer(self, fig):
         buf = io.BytesIO()
         fig.savefig(buf, format='png', bbox_inches='tight', dpi=150)
         buf.seek(0)
         plt.close(fig)
         return buf

    def visualize_audio(self, clean_path: str, stego_path: str):
        """AUDIO VISUALIZATION: Displays Waveforms of y[n], x_hat[n] alongside an |e[n]| strict Error Plot."""
        import librosa
        
        # Load safely natively mapping exact bounds mapping
        x_clean, sr = librosa.load(clean_path, sr=16000)
        x_stego, _ = librosa.load(stego_path, sr=16000)
        
        # Array alignments (mimicking evaluator logic safely isolated here merely for graphing)
        min_len = min(len(x_clean), len(x_stego))
        x_clean = x_clean[:min_len]
        x_stego = x_stego[:min_len]
        
        # Calculate residual matrix explicitly
        e_n = np.abs(x_clean - x_stego)
        
        fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
        
        time_axis = np.linspace(0, min_len / sr, min_len)
        
        axes[0].plot(time_axis, x_clean, color='#3498db', linewidth=0.5)
        axes[0].set_title("Original Clean Array (x[n])")
        axes[0].set_ylabel("Amplitude")
        
        axes[1].plot(time_axis, x_stego, color='#e67e22', linewidth=0.5)
        axes[1].set_title("Processed Stego Pipeline (x_hat[n])")
        axes[1].set_ylabel("Amplitude")
        
        axes[2].plot(time_axis, e_n, color='#e74c3c', linewidth=0.5)
        axes[2].set_title("Absolute Residual Error Bounds (|e[n]|)")
        axes[2].set_ylabel("Error Matrix")
        axes[2].set_xlabel("Time Bounds (s)")
        
        plt.tight_layout()
        st.image(self._save_plot_to_buffer(fig))

    def visualize_image(self, clean_path: str, stego_path: str):
        """IMAGE VISUALIZATION: Shows Original vs Stego vs Heatmap matrix explicitly mapping arrays inline."""
        import cv2
        
        orig = cv2.imread(clean_path)
        orig_rgb = cv2.cvtColor(orig, cv2.COLOR_BGR2RGB)
        
        stego = cv2.imread(stego_path)
        if orig.shape != stego.shape:
             stego = cv2.resize(stego, (orig.shape[1], orig.shape[0]))
        stego_rgb = cv2.cvtColor(stego, cv2.COLOR_BGR2RGB)
        
        orig_gray = cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY).astype(np.float32)
        stego_gray = cv2.cvtColor(stego, cv2.COLOR_BGR2GRAY).astype(np.float32)
        
        diff_heatmap = np.abs(orig_gray - stego_gray)
        
        # Display natively via Streamlit framework logic cleanly
        col1, col2, col3 = st.columns(3)
        with col1:
             st.image(orig_rgb, caption="Original Clean Image (I[i,j])", use_column_width=True)
        with col2:
             st.image(stego_rgb, caption="Processed Stego Image (K[i,j])", use_column_width=True)
        with col3:
             fig, ax = plt.subplots(figsize=(4, 4))
             sh = ax.imshow(diff_heatmap, cmap='hot', interpolation='nearest')
             ax.axis('off')
             fig.colorbar(sh, ax=ax, fraction=0.046, pad=0.04)
             st.image(self._save_plot_to_buffer(fig), caption="Intensity Mapping Matrix (|I - K|)")
             
    def visualize_pdf(self, clean_path: str, stego_path: str):
        """PDF VISUALIZATION: Tabulates structural overheads directly alongside Extracted Dictionary trees."""
        orig_sz = os.path.getsize(clean_path) / 1024 # KB mapping
        stego_sz = os.path.getsize(stego_path) / 1024
        
        diff_sz = stego_sz - orig_sz
        overhead_percent = (diff_sz / orig_sz) * 100 if orig_sz > 0 else 0
        
        o_meta, s_meta = {}, {}
        o_pages, s_pages = 0, 0
        
        try:
             from PyPDF2 import PdfReader
             reader_o = PdfReader(clean_path)
             o_pages = len(reader_o.pages)
             if reader_o.metadata:
                 o_meta = {str(k): str(v) for k, v in reader_o.metadata.items()}
                 
             reader_s = PdfReader(stego_path)
             s_pages = len(reader_s.pages)
             if reader_s.metadata:
                 s_meta = {str(k): str(v) for k, v in reader_s.metadata.items()}
        except ImportError:
             pass
        except Exception:
             pass
             
        # Generate comparative UI element arrays
        st.markdown("#### Structural Size Comparisons")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Original Document Limit", f"{orig_sz:.1f} KB")
        col2.metric("Post-Processed Document Limits", f"{stego_sz:.1f} KB")
        col3.metric("Absolute Structural Increase Bounds (ΔS)", f"{diff_sz:.2f} KB")
        col4.metric("Overhead Integration Matrix", f"{overhead_percent:.2f}%")
        
        st.markdown("#### Document Metadata Object Dictionaries")
        col_m1, col_m2 = st.columns(2)
        with col_m1:
             st.markdown("**Original Clean Baseline Metadata**")
             if o_meta:
                 for key, val in o_meta.items():
                     st.text(f"{key}: {val[:30] + '...' if len(val) > 30 else val}")
             else:
                 st.caption("No dictionary bounds extracted")
             st.write(f"*Total Pages Array Verified: {o_pages}*")
                 
        with col_m2:
             st.markdown("**Stego Processed Integrations**")
             if s_meta:
                 for key, val in s_meta.items():
                     st.text(f"{key}: {val[:30] + '...' if len(val) > 30 else val}")
             else:
                 st.caption("No dictionary bounds extracted / File Corrupted structurally")
             st.write(f"*Total Pages Array Verified: {s_pages}*")
