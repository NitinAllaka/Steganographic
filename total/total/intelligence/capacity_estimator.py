import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from carriers.audio.audio_embedder import AudioCarrier
from carriers.image.image_embedder import ImageCarrier
from carriers.pdf.pdf_embedder import PdfCarrier
from carriers.video.video_embedder import VideoCarrier

def estimate_carrier_capacity(carrier_path: str, carrier_type: str) -> int:
    """
    Dynamically routes underlying instances calculating strict available bytes correctly.
    """
    if carrier_type == 'audio':
        return AudioCarrier().capacity(carrier_path)
    elif carrier_type == 'image':
        return ImageCarrier().capacity(carrier_path)
    elif carrier_type == 'pdf':
        return PdfCarrier().capacity(carrier_path)
    elif carrier_type == 'video':
        return VideoCarrier().capacity(carrier_path)
    else:
        raise ValueError(f"Unknown carrier generic type dynamically detected natively: {carrier_type}")
