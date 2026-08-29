import subprocess

with open('test_output.txt', 'w') as f:
    subprocess.run(['stego_app/venv/Scripts/python', '-m', 'pytest', '-vv', 'stego_app/tests/test_embed_extract.py'], stdout=f, stderr=f)

with open('test_output.txt', 'r') as f:
    print(f.read())
