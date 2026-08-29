import os
import io
import zipfile
import urllib.request
import shutil

FFMPEG_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
TARGET_DIR = os.path.join(os.path.dirname(__file__), "bin")

def download_ffmpeg():
    print(f"Downloading FFmpeg from {FFMPEG_URL}...")
    
    # Create bin dir
    os.makedirs(TARGET_DIR, exist_ok=True)
    
    # Check if already exists
    ffmpeg_exe = os.path.join(TARGET_DIR, "ffmpeg.exe")
    if os.path.exists(ffmpeg_exe):
        print("FFmpeg already exists in bin/")
        return

    try:
        with urllib.request.urlopen(FFMPEG_URL) as response:
            data = response.read()
            
        print("Download complete. Extracting...")
        
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            # Find ffmpeg.exe in zip
            for name in z.namelist():
                if name.endswith("bin/ffmpeg.exe"):
                    print(f"Found {name}")
                    with z.open(name) as src, open(ffmpeg_exe, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                    print(f"Extracted to {ffmpeg_exe}")
                    break
            else:
                print("Could not find ffmpeg.exe in zip!")
                
    except Exception as e:
        print(f"Failed to download/extract: {e}")

if __name__ == "__main__":
    download_ffmpeg()
