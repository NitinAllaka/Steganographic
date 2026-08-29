import os
import sys
import subprocess

sys.path.append(os.path.abspath(os.path.dirname(__file__)))
from carriers.video.video_embedder import VideoCarrier

def generate_test_video(path):
    print("Generating test video...")
    # Generate 1 second video with sine wave audio
    cmd = [
        "ffmpeg", "-y", 
        "-f", "lavfi", "-i", "testsrc=duration=1:size=1280x720:rate=30",
        "-f", "lavfi", "-i", "sine=frequency=1000:duration=1",
        "-c:v", "libx264", "-c:a", "aac", path
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

def main():
    test_video = "test_carrier.mp4"
    stego_video = "test_stego"
    
    generate_test_video(test_video)
    
    carrier = VideoCarrier()
    payload = b"SECRET_VIDEO_PAYLOAD" * 10
    
    print("Embedding payload...")
    output_path = carrier.embed(test_video, payload, stego_video)
    print(f"Output generated at: {output_path}")
    
    # Check if streams are present
    print("Checking streams in output video...")
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "stream=codec_type", 
        "-of", "default=nw=1:nk=1", output_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    streams = result.stdout.strip().split('\n')
    print(f"Detected streams: {streams}")
    
    assert "video" in streams, "Video stream missing!"
    assert "audio" in streams, "Audio stream missing!"
    
    # Test extraction
    print("Extracting payload...")
    try:
        extracted = carrier.extract(output_path)
        print(f"Extracted length: {len(extracted)}")
    except Exception as e:
        print(f"Extraction failed: {e}")

if __name__ == "__main__":
    main()
