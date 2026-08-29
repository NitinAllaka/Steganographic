import os
import io
import cv2
import numpy as np
import matplotlib.pyplot as plt
import seaborn as plt_sns
from skimage.metrics import structural_similarity as ssim

class VideoEvaluator:
    """
    Evaluates Video-based Steganography dynamically across sequences of frames
    via structured mathematical fidelity matrices (MSE, PSNR, SSIM, SNR).
    """
    def __init__(self, original_path, stego_path):
        self.original_path = original_path
        self.stego_path = stego_path
        
        plt_sns.set_theme(style="whitegrid", palette="muted")
        
    def compute_metrics(self, ber: float = 0.0) -> dict:
        """
        Extract numeric values natively frame-by-frame.
        """
        cap_o = cv2.VideoCapture(self.original_path)
        cap_s = cv2.VideoCapture(self.stego_path)
        
        self.psnr_list = []
        self.ssim_list = []
        self.mse_list = []
        self.snr_list = []
        
        frame_idx = 0
        
        while True:
            ret_o, frame_o = cap_o.read()
            ret_s, frame_s = cap_s.read()
            
            if not ret_o or not ret_s:
                break
                
            # Resize strictly to match original if perturbed
            if frame_o.shape != frame_s.shape:
                frame_s = cv2.resize(frame_s, (frame_o.shape[1], frame_o.shape[0]))
                
            I = frame_o.astype('float32')
            K = frame_s.astype('float32')
            
            # MSE
            mse = np.mean((I - K) ** 2)
            self.mse_list.append(mse)
            
            # PSNR
            if mse == 0:
                psnr = float('inf')
            else:
                psnr = 10 * np.log10((255.0 ** 2) / mse)
            self.psnr_list.append(psnr)
            
            # SNR
            p_signal = np.mean(I ** 2)
            if mse == 0:
                snr = float('inf')
            else:
                snr = 10 * np.log10(p_signal / mse)
            self.snr_list.append(snr)
            
            # SSIM
            if len(frame_o.shape) == 3:
                 ssim_val, _ = ssim(frame_o, frame_s, multichannel=True, channel_axis=2, full=True)
            else:
                 ssim_val, _ = ssim(frame_o, frame_s, full=True)
            self.ssim_list.append(ssim_val)
            
            frame_idx += 1
            
        cap_o.release()
        cap_s.release()
        
        if frame_idx == 0:
            return {
                "psnr": 0.0, "ssim": 0.0, "mse": 0.0, "snr": 0.0, "ber": float(ber)
            }
            
        # Compute averages, ignoring 'inf' where identically matched
        valid_psnr = [p for p in self.psnr_list if p != float('inf')]
        avg_psnr = float(np.mean(valid_psnr)) if valid_psnr else float('inf')
        
        valid_snr = [s for s in self.snr_list if s != float('inf')]
        avg_snr = float(np.mean(valid_snr)) if valid_snr else float('inf')
        
        avg_mse = float(np.mean(self.mse_list))
        avg_ssim = float(np.mean(self.ssim_list))
        
        return {
            "psnr": avg_psnr,
            "ssim": avg_ssim,
            "mse": avg_mse,
            "snr": avg_snr,
            "ber": float(ber)
        }
        
    def _save_plot_to_buffer(self, fig):
         buf = io.BytesIO()
         fig.savefig(buf, format='png', bbox_inches='tight', dpi=150)
         buf.seek(0)
         plt.close(fig)
         return buf
         
    # --- GRAPHS GENERATION ---
    def generate_psnr_vs_frame_graph(self):
        """1. PSNR vs Frame Index Graph"""
        fig, ax = plt.subplots(figsize=(8, 4))
        
        # Replace inf with 100 for visual bounds natively
        plot_psnr = [100 if p == float('inf') else p for p in self.psnr_list]
        frames = list(range(len(plot_psnr)))
        
        ax.plot(frames, plot_psnr, color='#2980b9', linewidth=1.5, label="PSNR (dB)")
        ax.axhline(40.0, color='red', linestyle='--', alpha=0.7, label='Acceptable Quality Bound (40dB)')
        
        ax.set_title("Visual Distortion (PSNR) Over Video Frame Sequence")
        ax.set_xlabel("Frame Index")
        ax.set_ylabel("Peak Signal-to-Noise Ratio (dB)")
        ax.legend()
        
        fig.tight_layout()
        return self._save_plot_to_buffer(fig)
        
    def generate_ssim_vs_frame_graph(self):
        """2. SSIM vs Frame Index Graph"""
        fig, ax = plt.subplots(figsize=(8, 4))
        
        frames = list(range(len(self.ssim_list)))
        
        ax.plot(frames, self.ssim_list, color='#27ae60', linewidth=1.5, label="SSIM")
        ax.axhline(0.95, color='orange', linestyle='--', alpha=0.7, label='High Structural Similarity (>0.95)')
        
        ax.set_title("Structural Similarity Index (SSIM) Over Video Sequence")
        ax.set_xlabel("Frame Index")
        ax.set_ylabel("SSIM Value")
        ax.set_ylim(0, 1.05)
        ax.legend()
        
        fig.tight_layout()
        return self._save_plot_to_buffer(fig)
        
    def generate_ber_bar_comparison(self, metrics: dict):
        """3. BER Bar Comparison"""
        fig, ax = plt.subplots(figsize=(6, 5))
        
        labels = ['Ideal BER', 'Measured BER']
        vals = [0.0, metrics['ber']]
        
        bars = ax.bar(labels, vals, color=['#bdc3c7', '#e74c3c'], width=0.5)
        ax.set_title("Bit Error Rate (BER) Extraction Robustness")
        ax.set_ylabel("Error Rate Bounds")
        
        max_val = max(vals) if max(vals) > 0 else 1.0
        ax.set_ylim(0, max_val * 1.2)
        
        for bar in bars:
            yval = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, yval + (max_val * 0.02), f'{yval:.4f}', ha='center', va='bottom', fontweight='bold')
            
        fig.tight_layout()
        return self._save_plot_to_buffer(fig)
        
    def generate_overall_summary_dashboard(self, metrics: dict):
        """4. Overall Summary Dashboard (Normalized radar or multi-bar)"""
        fig, ax = plt.subplots(figsize=(8, 5))
        
        labels = ['PSNR (dB)', 'SSIM (x100)', 'MSE', 'SNR (dB)']
        vals = [
             metrics.get("psnr") if metrics.get("psnr") != float('inf') else 100,
             metrics.get("ssim") * 100,
             metrics.get("mse"),
             metrics.get("snr") if metrics.get("snr") != float('inf') else 100
        ]
        
        bars = ax.bar(labels, vals, color=['#3498db', '#2ecc71', '#e74c3c', '#9b59b6'])
        ax.set_title("Video Carrier Final Integrity Dashboard")
        ax.set_ylabel("Measured Matrix Bound")
        
        for bar in bars:
            yval = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, yval + (max(vals) * 0.02 if max(vals) > 0 else 0.1), f'{yval:.2f}' if yval != 0 else '0', ha='center', va='bottom', fontweight='bold')
            
        fig.tight_layout()
        return self._save_plot_to_buffer(fig)
