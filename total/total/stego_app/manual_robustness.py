from PIL import Image
import io
from stego.packaging import prepare_payload, extract_payload
from stego.image_lsb import embed_lsb_image, extract_lsb_image

def test_manual():
    print("Starting manual robustness test...")
    try:
        img = Image.new('RGB', (200, 200), color='green')
        payload = b"Robustness Test" * 20
        password = "pass"
        
        print("Embedding payload...")
        ready = prepare_payload(payload, password)
        stego_img = embed_lsb_image(img, ready, password)
        
        print("Compressing to JPEG...")
        buf = io.BytesIO()
        stego_img.save(buf, format="JPEG", quality=80)
        buf.seek(0)
        
        jpg_img = Image.open(buf)
        
        print("Extracting headers...")
        raw = extract_lsb_image(jpg_img, password)
        
        print(f"Extracted raw bytes length: {len(raw)}")
        print(f"Raw first 10 bytes: {raw[:10]}")
        
        print("Extracting payload...")
        extracted = extract_payload(raw, password)
        print("Payload extracted successfully?!")
        print(f"Content: {extracted}")
        
    except Exception as e:
        print(f"Caught expected exception: {e}")
        print("Test PASSED (Exception raised as expected)")
    else:
        print("Test FAILED (No exception raised)")

if __name__ == "__main__":
    test_manual()
