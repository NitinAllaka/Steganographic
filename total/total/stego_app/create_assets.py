from PIL import Image
import numpy as np
import soundfile as sf

def create_assets():
    print("Creating assets...")
    
    # 1. Sample PNG
    img = Image.new('RGB', (512, 512), color=(73, 109, 137))
    img.save('assets/sample_carrier.png')
    
    # 2. Sample WAV
    sr = 44100
    t = np.linspace(0, 5, 5*sr, endpoint=False)
    x = 0.5 * np.sin(2*np.pi*440*t) # 440Hz sine wave
    sf.write('assets/sample_audio.wav', x, sr)
    
    # 3. Sample Payload
    with open('assets/secret_document.txt', 'w') as f:
        f.write("This is a top secret document.\n" * 100)
        
    print("Assets created in assets/ folder.")

if __name__ == "__main__":
    create_assets()
