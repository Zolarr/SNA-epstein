"""
This file pulls data from the API key provided by Epstein Exposed

Downloads the CURRENT export build. Thesis uses export from 11-30-2026
DO NOT re run unless updating the data
"""

import os
import sys
import json
import hashlib
import zipfile
from pathlib import Path

import requests

API_BASE = "https://epsteinexposed.com/api/v2"
EXPORT_URL = f"{API_BASE}/export/document-persons"

PROJECT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT / "data" / "raw"

key = os.environ.get("EE_API_KEY", "").strip()
if not key:
    sys.exit("No API key found")

HEADERS = {"X-API-Key": key, "User-Agent": "curl/8.7.1"}

RAW_DIR.mkdir(parents=True, exist_ok=True)
print(f"Project folder: {PROJECT}")
print(f"Raw data: {RAW_DIR}")
print(f"Key is: {len(key)} characters")

# check to record the version of the API, compare data to 
# listed data in API README   

r = requests.get(EXPORT_URL, headers=HEADERS,
                 params={"format": "json"}, timeout=60)
if r.status_code != 200:
    sys.exit(f"Version check failed: HTTP {r.status_code}\n{r.text[:300]}")

version = r.json()

version_file = RAW_DIR / "export_version.json"

info = version["data"]
record = {k: info[k] for k in ["dataset", "filename", "bytes", "sha256",
                               "row_counts", "built_at"]}

version_file = RAW_DIR / "export_version.json"

with open(version_file, "w") as f:
    json.dump(record, f, indent=2)

print(f"Saved version info to {version_file}")
print(json.dumps(record, indent=2))

# download the zip file
zip_path = RAW_DIR / info["filename"]

print(f"\nDownloading {info['filename']} ({info['bytes'] / 1e6:.1f} MB)...")
r = requests.get(info["download_url"], stream=True, timeout=300)
if r.status_code != 200:
    sys.exit(f"HTTP {r.status_code}\n{r.text[:300]}")

with open(zip_path, "wb") as f:
    for chunk in r.iter_content(chunk_size=1024 * 1024):
        f.write(chunk)

export_dir = RAW_DIR / "export"

with zipfile.ZipFile(zip_path) as z:
    z.extractall(export_dir)