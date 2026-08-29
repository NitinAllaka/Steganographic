# Steganography Web App

A production-ready steganography web application built with Streamlit.

## Features
- **Secure Embedding:** Uses AES-GCM encryption with PBKDF2 key derivation.
- **Robustness:** Optional Reed-Solomon Error Correction (ECC).
- **Multiple Methods:**
    - Image LSB (PNG) - High capacity.
    - Audio LSB (WAV) - High capacity.
    - JPEG DCT (Advanced/Stub).
    - Audio Spread Spectrum (Advanced/Stub).
- **Diagnostics:** PSNR, SSIM, SNR metrics.

## Installation

1.  Clone the repository.
2.  Run the setup script:
    ```bash
    setup_env.bat
    ```
    Or manually:
    ```bash
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    ```

## Usage

1.  Run the app:
    ```bash
    streamlit run app.py
    ```
2.  Navigate to the **Embed** page to hide files.
3.  Navigate to the **Extract** page to recover files.

## Testing

Run unit tests:
```bash
python -m pytest tests/
```

## Legal Notice
This tool is for educational and research purposes only. Do not use for illegal activities.
