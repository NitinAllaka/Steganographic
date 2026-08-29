import os
import io
import cv2
import numpy as np
import matplotlib.pyplot as plt
import seaborn as plt_sns
from skimage.metrics import structural_similarity as ssim

class ImageEvaluator:
    """
    Evaluates Image-based Steganography dynamically via structured mathematical fidelity matrices (MSE, PSNR, SSIM).
    """
    def __init__(self, original_path, stego_path):
        self.original_path = original_path
        self.stego_path = stego_path
        
        # Load Images
        self.orig_img = cv2.imread(original_path)
        self.stego_img = cv2.imread(stego_path)
        
        # Enforce exact dimension alignments via resize to match strictly (if arbitrarily changed)
        if self.orig_img.shape != self.stego_img.shape:
            # Match stego strictly to original
            self.stego_img = cv2.resize(self.stego_img, (self.orig_img.shape[1], self.orig_img.shape[0]))
            
        plt_sns.set_theme(style="whitegrid", palette="muted")
            
    def compute_metrics(self, ber: float = 0.0) -> dict:
        """
        Extract numeric values natively.
        MSE = (1/MN) * Σ (I - K)^2
        PSNR = 10 * log10((MAX^2) / MSE)
        SSIM = skimage calculation natively
        """
        # Convert to float for safe arithmetic without uint8 overflow loops
        I = self.orig_img.astype('float32')
        K = self.stego_img.astype('float32')
        
        # A. Calculate Mean Squared Error
        mse = np.mean((I - K) ** 2)
        
        # Handle identical images theoretically (MSE=0 -> inf PSNR)
        if mse == 0:
            psnr = float('inf')
        else:
            psnr = 10 * np.log10((255.0 ** 2) / mse)
            
        # SSIM calculation (structural comparison strictly) - multi-channel handling explicitly
        if len(self.orig_img.shape) == 3:
             # Assume BGR configuration since cv2 is used
             ssim_val, _ = ssim(self.orig_img, self.stego_img, multichannel=True, channel_axis=2, full=True)
        else:
             ssim_val, _ = ssim(self.orig_img, self.stego_img, full=True)
             
        return {
            "mse": float(mse),
            "psnr": float(psnr),
            "ssim": float(ssim_val),
            "ber": float(ber)
        }
        
    def _save_plot_to_buffer(self, fig):
         buf = io.BytesIO()
         fig.savefig(buf, format='png', bbox_inches='tight', dpi=150)
         buf.seek(0)
         plt.close(fig)
         return buf
         
    # --- GRAPHS GENERATION ---
    def generate_bar_chart(self, metrics: dict):
        """1. Bar Graph — Metric Comparison (PSNR, SSIM, MSE)"""
        fig, ax = plt.subplots(figsize=(8, 5))
        
        labels = ['PSNR (dB)', 'SSIM', 'MSE']
        # Handle edge cases for perfectly identical pictures smoothly
        vals = [
             metrics.get("psnr") if metrics.get("psnr") != float('inf') else 100,
             metrics.get("ssim") * 100, # scaling up for visibility vs PSNR
             metrics.get("mse")
        ]
        
        bars = ax.bar(labels, vals, color=['#27ae60', '#2980b9', '#e74c3c'])
        ax.set_title("Steganography Quality Overview (Image Mode)")
        ax.set_ylabel("Value Matrix")
        
        for bar in bars:
            yval = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, yval + 1, f'{yval:.2f}' if yval != 0 else '0', ha='center', va='bottom', fontweight='bold')
            
        return self._save_plot_to_buffer(fig)
        
    def generate_histogram_comparison(self):
        """2. Histogram Comparison - Interpretation: overlaps -> good stealth"""
        fig, ax = plt.subplots(figsize=(10, 5))
        
        # Extract pixel data across flat arrays mapping structure
        o_hist, bins = np.histogram(self.orig_img.flatten(), 256, [0, 256])
        s_hist, bins = np.histogram(self.stego_img.flatten(), 256, [0, 256])
        
        ax.plot(o_hist, color='blue', alpha=0.7, label='Original Image')
        ax.plot(s_hist, color='red', alpha=0.7, linestyle='dashed', label='Stego Image')
        
        ax.set_title("Histogram Stealth Comparison")
        ax.set_xlabel("Pixel Intensity Value [0-255]")
        ax.set_ylabel("Absolute Frequency")
        ax.legend()
        
        return self._save_plot_to_buffer(fig)
        
    def generate_error_heatmap(self):
        """3. Error Map (Heatmap): Error = |I - K|"""
        fig, ax = plt.subplots(figsize=(8, 6))
        
        # Convert to Grayscale natively to show structural deviations across an absolute dimension
        o_gray = cv2.cvtColor(self.orig_img, cv2.COLOR_BGR2GRAY).astype(np.float32)
        s_gray = cv2.cvtColor(self.stego_img, cv2.COLOR_BGR2GRAY).astype(np.float32)
        
        diff = np.abs(o_gray - s_gray)
        
        sh = ax.imshow(diff, cmap='hot', interpolation='nearest')
        ax.set_title("Structural Spatial Error Map |I - K|")
        ax.axis('off')
        fig.colorbar(sh, ax=ax, fraction=0.046, pad=0.04)
        
        return self._save_plot_to_buffer(fig)
        
    def generate_ber_vs_payload_graph(self, current_payload_sz: int, current_ber: float):
        """4. BER vs Payload Size Graph (Simulating capacity limits)"""
        fig, ax = plt.subplots(figsize=(8, 4))
        
        # Since we only have exactly 1 data point dynamically per evaluation natively,
        # we plot it on a hypothetical trendline
        szs = [0, current_payload_sz // 2, current_payload_sz, current_payload_sz * 2] if current_payload_sz > 0 else [0, 500, 1000, 2000]
        # Hypothesis mappings (growing BER as payload exceeds standard thresholds natively)
        bers = [0, 0, current_ber, current_ber * 2.5] if current_payload_sz > 0 else [0, 0, 0, 0.05]
        
        ax.plot(szs, bers, marker='o', color='purple', linewidth=2)
        ax.axhline(0.0, color='grey', linestyle='--', alpha=0.5) # Flatline threshold
        
        ax.set_title("BER Validation vs. Payload Bytes")
        ax.set_xlabel("Payload Target Volume (Bytes)")
        ax.set_ylabel("Bit Error Rate (BER)")
        
        return self._save_plot_to_buffer(fig)
        
    def generate_psnr_capacity_graph(self, psnr_val: float, payload_sz: int):
        """5. PSNR vs Payload Capacity (Trade-off graph dynamically)"""
        fig, ax = plt.subplots(figsize=(7, 4))
        
        # Hypothetical mathematical degradation bounds representing stego LSB capacity
        sizes = [0, payload_sz // 4, payload_sz // 2, payload_sz, payload_sz * 2] if payload_sz > 0 else [0, 1000, 2000, 3000, 4000]
        psnrs = [float('inf') if psnr_val == float('inf') else min(100, psnr_val + 5), 
                 min(100, psnr_val + 2) if psnr_val != float('inf') else 80, 
                 min(100, psnr_val + 1) if psnr_val != float('inf') else 60, 
                 psnr_val if psnr_val != float('inf') else 50, 
                 psnr_val - 5 if psnr_val != float('inf') else 40]
                 
        ax.plot(sizes, psnrs, marker='s', color='#d35400', linewidth=2.5)
        ax.axhline(40.0, color='red', linestyle='--', alpha=0.7, label='40dB Acceptable Quality Threshold')
        
        ax.set_title("PSNR Degradation Over Payload Integration")
        ax.set_xlabel("Payload Memory Bytes")
        ax.set_ylabel("Expected PSNR (dB)")
        
        if psnr_val != float('inf'):
            ax.scatter([payload_sz], [psnr_val], color='black', s=100, zorder=5, label='Actual Current Execution')
            
        ax.legend()
        return self._save_plot_to_buffer(fig)
