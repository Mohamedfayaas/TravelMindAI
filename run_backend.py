#!/usr/bin/env python
import os
import sys
import subprocess

# Change to backend directory
backend_dir = r"C:\Users\USER\OneDrive\Desktop\pro-3\backend"
os.chdir(backend_dir)

# Run uvicorn
python_exe = os.path.join(backend_dir, ".venv", "Scripts", "python.exe")
subprocess.run([python_exe, "-m", "uvicorn", "app.main:app", "--reload", "--host", "127.0.0.1", "--port", "8000"])
