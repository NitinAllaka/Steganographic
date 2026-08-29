import os
import io
import matplotlib.pyplot as plt
import seaborn as plt_sns
import numpy as np
import librosa
import torch
import soundfile as sf
import getpass
try:
    from pystoi import stoi
except ImportError:
    stoi = None

try:
    from pesq import pesq
except ImportError:
    pesq = None

from evaluation.metrics import calculate_snr
from system.evaluator import calculate_ber

class GraphGenerator:
    """
    Generates academic thesis-ready performance analytics graphs comparing Baseline vs Stego audio.
    """
    def __init__(self, original_path, stego_path, sr=16000):
        self.original_path = original_path
        self.stego_path = stego_path
        self.sr = sr
        
        # Load audio data
        self.o_aud, _ = librosa.load(original_path, sr=sr)
        self.m_aud, _ = librosa.load(stego_path, sr=sr)
        
        # Align boundaries
        min_len = min(len(self.o_aud), len(self.m_aud))
        self.o_aud = self.o_aud[:min_len]
        self.m_aud = self.m_aud[:min_len]

        # Use seaborn style for academic quality
        plt_sns.set_theme(style="whitegrid", palette="muted")
        
    def _save_plot_to_buffer(self, fig):
        buf = io.BytesIO()
        fig.savefig(buf, format='png', bbox_inches='tight', dpi=150)
        buf.seek(0)
        plt.close(fig)
        return buf
        
    def generate_waveform_comparison(self):
        """1. Plot waveform comparison between original audio and stego audio."""
        fig, ax = plt.subplots(figsize=(10, 4))
        time_axis = np.linspace(0, len(self.o_aud) / self.sr, num=len(self.o_aud))
        
        ax.plot(time_axis, self.o_aud, label="Original Audio", alpha=0.7, color='blue')
        ax.plot(time_axis, self.m_aud, label="Stego Audio", alpha=0.7, color='red', linestyle='dashed')
        
        ax.set_title("Waveform Comparison: Original vs. Stego Audio")
        ax.set_xlabel("Time (seconds)")
        ax.set_ylabel("Amplitude")
        ax.legend(loc="upper right")
        
        return self._save_plot_to_buffer(fig)
        
    def generate_spectrogram_comparison(self):
        """2. Generate spectrograms for both signals to compare frequency distribution."""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
        
        D_o = librosa.amplitude_to_db(np.abs(librosa.stft(self.o_aud)), ref=np.max)
        img1 = librosa.display.specshow(D_o, sr=self.sr, x_axis='time', y_axis='hz', ax=ax1)
        ax1.set_title("Spectrogram: Original Audio")
        fig.colorbar(img1, ax=ax1, format="%+2.0f dB")
        
        D_m = librosa.amplitude_to_db(np.abs(librosa.stft(self.m_aud)), ref=np.max)
        img2 = librosa.display.specshow(D_m, sr=self.sr, x_axis='time', y_axis='hz', ax=ax2)
        ax2.set_title("Spectrogram: Stego Audio")
        fig.colorbar(img2, ax=ax2, format="%+2.0f dB")
        
        plt.tight_layout()
        return self._save_plot_to_buffer(fig)
        
    def generate_evaluation_graph(self, enhanced_metrics, ber):
        """Generates 3 vertically stacked subplots replacing previous mixed charts."""
        fig, axs = plt.subplots(3, 1, figsize=(10, 12))
        
        # --- METRIC COMPUTATIONS ---
        # 1. Signal Quality
        snr_val = float(enhanced_metrics.get("snr") if enhanced_metrics.get("snr") is not None else 0.0)
        
        # Calculate PSNR and SDR
        mse = np.mean((self.o_aud - self.m_aud)**2)
        if mse == 0:
            psnr_val = float('inf')
            sdr_val = snr_val
        else:
            max_val = 1.0  # Normalized audio [-1, 1]
            psnr_val = 10 * np.log10((max_val ** 2) / mse)
            
            s_target = self.o_aud
            e_res = self.m_aud - self.o_aud
            sdr_val = 10 * np.log10(np.sum(s_target**2) / (np.sum(e_res**2) + 1e-8))

        stoi_val = 0.0
        if stoi is not None:
             stoi_val = stoi(self.o_aud, self.m_aud, self.sr, extended=False)
             
        # Convert BER to percentage
        ber_percent = ber * 100.0
        recovery_rate = (1.0 - ber) * 100.0

        # Subplot 1: Signal Quality (dB)
        metrics_1 = ['SNR', 'SDR', 'PSNR']
        values_1 = [snr_val, sdr_val, psnr_val if psnr_val != float('inf') else 100.0]
        
        bars1 = axs[0].bar(metrics_1, values_1, color=['#3498db', '#9b59b6', '#2ecc71'])
        axs[0].set_title("Signal Quality Metrics (Logarithmic Scale)")
        axs[0].set_ylabel("Decibels (dB)")
        axs[0].grid(True, linestyle='--', alpha=0.6)
        
        # Fix automatic scaling
        max_v1 = max(values_1)
        axs[0].set_ylim(0, max_v1 * 1.25 if max_v1 > 0 else 10)
        
        for bar in bars1:
            yval = bar.get_height()
            axs[0].text(bar.get_x() + bar.get_width()/2, yval + (max_v1 * 0.05), 
                        f"{yval:.1f} dB", ha='center', va='bottom', fontweight='bold')

        # Subplot 2: Intelligibility & Reliability
        metrics_2 = ['STOI', 'BER', 'Recovery']
        values_2 = [stoi_val, ber_percent, recovery_rate]
        
        bars2 = axs[1].bar(metrics_2, values_2, color=['#f39c12', '#e74c3c', '#1abc9c'])
        axs[1].set_title("Intelligibility & Reliability Metrics")
        axs[1].set_ylabel("Ratio / Percentage")
        axs[1].grid(True, linestyle='--', alpha=0.6)
        
        max_v2 = max(values_2)
        axs[1].set_ylim(0, max_v2 * 1.25 if max_v2 > 0 else 10)
        
        for i, bar in enumerate(bars2):
            yval = bar.get_height()
            if i == 0:
                txt = f"{yval:.2f}"
            else:
                txt = f"{yval:.1f} %"
            axs[1].text(bar.get_x() + bar.get_width()/2, yval + (max_v2 * 0.05), 
                        txt, ha='center', va='bottom', fontweight='bold')
                        
        # Subplot 3: Statistical Analysis
        spec_energy = np.sum(self.m_aud**2)
        abs_res_error = np.mean(np.abs(self.o_aud - self.m_aud))
        
        raw_vals = [spec_energy, abs_res_error]
        min_v = min(raw_vals)
        max_v = max(raw_vals)
        if max_v - min_v == 0:
            norm_vals = [0.5 for _ in raw_vals]
        else:
            norm_vals = [(v - min_v) / (max_v - min_v) for v in raw_vals]
            
        metrics_3 = ['Spectral\nEnergy', 'Absolute\nResidual Error']
        
        bars3 = axs[2].bar(metrics_3, norm_vals, color=['#27ae60', '#c0392b'])
        axs[2].set_title("Statistical Signal Analysis")
        axs[2].set_ylabel("Normalized Value (0–1)")
        axs[2].grid(True, linestyle='--', alpha=0.6)
        
        axs[2].set_ylim(0, 1.25)
        
        for bar in bars3:
            yval = bar.get_height()
            axs[2].text(bar.get_x() + bar.get_width()/2, yval + 0.05, 
                        f"{yval:.2f}", ha='center', va='bottom', fontweight='bold')
                        
        plt.tight_layout()
        return self._save_plot_to_buffer(fig)

    def generate_robustness_graph(self, original_ber, noisy_ber):
        """7. Simulate destructive attacks and analyze performance degradation (BER)."""
        fig, ax = plt.subplots(figsize=(7, 5))
        
        conditions = ['Clean Channel', 'AWGN Noise Attack']
        ber_values = [original_ber, noisy_ber]
        
        ax.plot(conditions, ber_values, marker='o', markersize=10, linestyle='-', linewidth=2, color='crimson')
        ax.set_title("Robustness Analysis: BER under Destructive Attack")
        ax.set_ylabel("Bit Error Rate (BER)")
        ax.set_ylim(0, max(0.5, noisy_ber * 1.5))
        ax.grid(True, linestyle='--', alpha=0.7)
        
        for i, v in enumerate(ber_values):
            ax.text(i, v + 0.02, f'{v:.4f}', ha='center', fontweight='bold')
            
        return self._save_plot_to_buffer(fig)
        
    def generate_embedding_capacity_chart(self, payload_size, max_capacity):
        """Embedding Capacity Chart (Payload size vs carrier capacity)"""
        fig, ax = plt.subplots(figsize=(6, 6))
        
        labels = ['Used Capacity', 'Available Capacity']
        sizes = [payload_size, max(0, max_capacity - payload_size)]
        colors = ['#ff9999', '#66b3ff']
        explode = (0.1, 0)
        
        ax.pie(sizes, explode=explode, labels=labels, colors=colors, autopct='%1.1f%%',
               shadow=True, startangle=90)
        ax.axis('equal')  # Equal aspect ratio ensures that pie is drawn as a circle.
        ax.set_title(f"Embedding Capacity Utilization\n(Total: {max_capacity/1024:.2f} KB)")
        
        return self._save_plot_to_buffer(fig)


