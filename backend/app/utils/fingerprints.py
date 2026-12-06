import hashlib
import os
from dotenv import load_dotenv

load_dotenv()

import imagehash
from PIL import Image

# Setup standard directories (relative to backend/)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UPLOAD_DIR = os.getenv("UPLOAD_DIR", os.path.join(BASE_DIR, "uploads"))
OUTPUT_DIR = os.getenv("OUTPUT_DIR", os.path.join(BASE_DIR, "outputs"))

# Ensure directories exist
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

def validate_image_file(file_bytes: bytes, file_name: str) -> dict:
    """
    Validates file extension, size, and image integrity constraints.
    """
    result = {
        "is_valid": True,
        "error_message": "",
        "format": "",
        "size_kb": 0.0,
        "width": 0,
        "height": 0
    }
    
    # 1. Size check: Max 15MB
    size_kb = len(file_bytes) / 1024.0
    result["size_kb"] = round(size_kb, 2)
    if size_kb > 15360.0:
        result["is_valid"] = False
        result["error_message"] = "File size exceeds the 15MB limit"
        return result

    # 2. Extension check
    ext = os.path.splitext(file_name)[1].lower()
    if ext not in ['.jpg', '.jpeg', '.png', '.webp', '.tiff', '.tif']:
        result["is_valid"] = False
        result["error_message"] = f"Unsupported image extension '{ext}'"
        return result

    # 3. Integrity check using Pillow
    import io
    try:
        img = Image.open(io.BytesIO(file_bytes))
        img.verify()
        
        # Re-open after verify() since verify() closes the file
        img = Image.open(io.BytesIO(file_bytes))
        result["format"] = img.format
        result["width"] = img.width
        result["height"] = img.height
    except Exception as e:
        result["is_valid"] = False
        result["error_message"] = f"Corrupted or invalid image data: {str(e)}"

    return result

def generate_image_fingerprints(image_path: str) -> dict:
    """
    Generates cryptographic SHA-256 and perceptual hashes (pHash, dHash, aHash).
    """
    hashes = {
        "sha256": "",
        "phash": "",
        "dhash": "",
        "ahash": ""
    }

    if not os.path.exists(image_path):
        return hashes

    try:
        # 1. Cryptographic SHA-256
        sha256_hash = hashlib.sha256()
        with open(image_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        hashes["sha256"] = sha256_hash.hexdigest()

        # 2. Perceptual hashes
        img = Image.open(image_path)
        hashes["phash"] = str(imagehash.phash(img))
        hashes["dhash"] = str(imagehash.dhash(img))
        hashes["ahash"] = str(imagehash.average_hash(img))

    except Exception as e:
        print(f"Error generating digital hashes: {e}")

    return hashes
