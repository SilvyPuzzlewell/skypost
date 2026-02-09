"""Build Skypost into a single-file executable using PyInstaller."""

import subprocess
import sys

def main():
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--windowed",
        "--name", "Skypost",
        "--clean",
        "main.py",
    ]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print("\nDone! Executable is in the dist/ folder.")

if __name__ == "__main__":
    main()
