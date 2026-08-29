import os
import sys

try:
    import cv2
    import numpy as np
    from PIL import Image
    from PyPDF2 import PdfReader
except ImportError:
    pass

class UniversalEvaluator:
    """
    Evaluator providing multi-modal carrier metrics (PSNR, Structural Integrity) objectively.
    """
    
    @staticmethod
    def calculate_image_psnr(original_img_path, stego_img_path):
        orig = np.array(Image.open(original_img_path))
        stego = np.array(Image.open(stego_img_path))
        
        mse = np.mean((orig - stego) ** 2)
        if mse == 0:
            return float('inf')
        
        max_pixel = 255.0
        psnr = 20 * np.log10(max_pixel / np.sqrt(mse))
        return psnr
        
    @staticmethod
    def calculate_video_psnr(original_vid_path, stego_vid_path):
        cap_orig = cv2.VideoCapture(original_vid_path)
        cap_stego = cv2.VideoCapture(stego_vid_path)
        
        psnr_vals = []
        while cap_orig.isOpened() and cap_stego.isOpened():
            ret1, frame1 = cap_orig.read()
            ret2, frame2 = cap_stego.read()
            
            if not ret1 or not ret2:
                break
                
            mse = np.mean((frame1 - frame2) ** 2)
            if mse > 0:
                psnr_frame = 20 * np.log10(255.0 / np.sqrt(mse))
                psnr_vals.append(psnr_frame)
                
        cap_orig.release()
        cap_stego.release()
        
        return np.mean(psnr_vals) if psnr_vals else float('inf')
        
    @staticmethod
    def verify_pdf_integrity(stego_pdf_path):
        try:
            reader = PdfReader(stego_pdf_path)
            # Verify parsing and page structure inherently isn't broken
            num_pages = len(reader.pages)
            return num_pages > 0
        except Exception:
            return False
