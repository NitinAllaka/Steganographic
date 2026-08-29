from abc import ABC, abstractmethod
import os

class BaseCarrier(ABC):
    """
    Unified Carrier Interface representing the foundation for all 
    Multi-Modal Steganography Embedding modules.
    Ensures format-agnostic secure binary payloads inject cleanly across carriers.
    """
    
    @abstractmethod
    def capacity(self, carrier_path: str) -> int:
        """
        Calculates maximum strict payload embedding capacity limits in bytes natively.
        Returns total bytes the carrier can accommodate.
        """
        pass
        
    @abstractmethod
    def embed(self, carrier_path: str, payload_bytes: bytes, output_path: str) -> str:
        """
        Dynamically embeds the format-agnostic structured encrypted payload within the carrier constraints.
        Must preserve structural formats returning output save path.
        """
        pass

    @abstractmethod
    def extract(self, carrier_path: str) -> bytes:
        """
        Abstracts extraction parsing format mechanisms structurally deriving payload dynamically resolving back exactly identical arrays.
        """
        pass
