#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Basic integration tests for server.py endpoints.

Run the FastAPI server first:
    python server.py

Then run:
    python test_server.py
"""

import requests
from pathlib import Path

BASE_URL = "http://127.0.0.1:8000"

def test_synthesize():
    pdf_path = Path("sample.pdf")   # put a small test PDF here
    voice_path = Path("file.mp4")  # optional, small test clip

    files = {"pdf": open(pdf_path, "rb")}
    if voice_path.exists():
        files["voice"] = open(voice_path, "rb")

    data = {
        "lang": "en",
        "max_chars": 240,
        "silence_ms": 300,
        "start_page": 1,
        "end_page": 1,
    }

    print("[TEST] Sending /synthesize request...")
    resp = requests.post(f"{BASE_URL}/synthesize", files=files, data=data)

    print("Status:", resp.status_code)
    print("Response:", resp.json())

    if resp.status_code == 200:
        dl_url = resp.json()["download_url"]
        print(f"[TEST] Downloading result from {BASE_URL}{dl_url}")
        dl_resp = requests.get(f"{BASE_URL}{dl_url}")
        out_file = Path("test_audiobook.mp3")
        with open(out_file, "wb") as f:
            f.write(dl_resp.content)
        print(f"[OK] Saved: {out_file.absolute()}")


if __name__ == "__main__":
    test_synthesize()
