import os
import json
import csv
import logging
from system.evaluator import calculate_ber

logger = logging.getLogger('EvaluationPipeline')

class AdvancedEvaluator:
    """
    Instantiates multi-dimensional experimental study tables mapping Baseline -> Enhanced -> Stego deviations dynamically.
    """
    
    def __init__(self, output_dir="evaluation_reports"):
        self.out_dir = output_dir
        if not os.path.exists(self.out_dir):
            os.makedirs(self.out_dir)
            
    def compute_audio_metrics(self, orig_path, modified_path):
        import librosa
        from evaluation.metrics import calculate_snr
        try:
            from pesq import pesq
        except ImportError:
            pesq = None
            
        try:
            o_aud, sr = librosa.load(orig_path, sr=16000)
            m_aud, _ = librosa.load(modified_path, sr=16000)
            
            # Align boundaries
            min_len = min(len(o_aud), len(m_aud))
            o_aud = o_aud[:min_len]
            m_aud = m_aud[:min_len]
            
            import torch
            snr_val = float(calculate_snr(torch.tensor(o_aud), torch.tensor(m_aud)))
            
            pesq_val = None
            if pesq:
                try:
                    pesq_val = pesq(16000, o_aud, m_aud, 'wb')
                except Exception:
                    pass
                    
            return {"snr": snr_val, "pesq": pesq_val}
        except Exception as e:
            logger.error(f"Audio metrics failed dynamically: {e}")
            return {"snr": None, "pesq": None}

    def generate_study_report(self, experiment_name: str, payload_size: int, carrier_type: str,
                              baseline_metrics: dict, enhanced_stego_metrics: dict, ber: float, 
                              wrong_key_tested: bool) -> str:
        """
        Consolidates experimental overlaps generating explicit CSV/JSON exports documenting Phase 10 bounds natively.
        """
        report = {
            "Experiment": experiment_name,
            "Carrier Matrix": carrier_type,
            "Payload Target Size (B)": payload_size,
            "Baseline Degrade (SNR)": baseline_metrics.get("snr"),
            "Baseline Degrade (PESQ)": baseline_metrics.get("pesq"),
            "Enhanced Stego Degrade (SNR)": enhanced_stego_metrics.get("snr"),
            "Enhanced Stego Degrade (PESQ)": enhanced_stego_metrics.get("pesq"),
            "Structural Extraction BER": ber,
            "Wrong-Key Authentication Rejection Verifiable": wrong_key_tested
        }
        
        json_path = os.path.join(self.out_dir, f"{experiment_name}_report.json")
        csv_path = os.path.join(self.out_dir, f"{experiment_name}_report.csv")
        
        with open(json_path, 'w') as jf:
            json.dump(report, jf, indent=4)
            
        with open(csv_path, 'w', newline='') as cf:
            writer = csv.DictWriter(cf, fieldnames=report.keys())
            writer.writeheader()
            writer.writerow(report)
            
        logger.info(f"Generated Structural Report: {csv_path}")
        return csv_path
