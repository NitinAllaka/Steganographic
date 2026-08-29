import sys
import os

# Add current directory to path
sys.path.append(os.getcwd())

print(f"Current working directory: {os.getcwd()}")
print(f"sys.path: {sys.path}")

try:
    import stego
    print(f"Successfully imported stego: {stego}")
    print(f"stego file: {stego.__file__}")
except Exception as e:
    print(f"Failed to import stego: {e}")

try:
    import stego.embed
    print(f"Successfully imported stego.embed: {stego.embed}")
except Exception as e:
    print(f"Failed to import stego.embed: {e}")
    import traceback
    traceback.print_exc()
