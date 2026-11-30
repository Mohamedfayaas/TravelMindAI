#!/usr/bin/env python
import subprocess
import sys
from pathlib import Path


backend_dir = Path(__file__).resolve().parent / "backend"

subprocess.run(
    [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--reload",
        "--host",
        "127.0.0.1",
        "--port",
        "8000",
    ],
    cwd=backend_dir,
    check=True,
)
