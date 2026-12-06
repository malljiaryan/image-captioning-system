import os
from PIL import Image
import pytesseract

def extract_text(image_path: str) -> dict:
    """
    Extracts embedded textual characters from an image using Tesseract OCR.
    """
    result = {
        "text_extracted": "",
        "word_count": 0,
        "language_detected": "English (Local)",
        "success": False
    }

    if not os.path.exists(image_path):
        return result

    try:
        # Load Pillow Image
        img = Image.open(image_path)
        
        # Set configuration options (standard english layout)
        custom_config = r'--oem 3 --psm 6'
        
        # Execute Tesseract
        extracted = pytesseract.image_to_string(img, config=custom_config)
        cleaned_text = extracted.strip()

        if cleaned_text:
            result["text_extracted"] = cleaned_text
            # Simple word splitter
            words = cleaned_text.split()
            result["word_count"] = len(words)
            result["success"] = True
        else:
            result["text_extracted"] = ""
            result["word_count"] = 0
            result["success"] = True

    except Exception as e:
        # Tesseract binary might not be configured in path. Don't crash, return empty extraction.
        print(f"Tesseract OCR check failed or not installed: {e}")
        result["text_extracted"] = ""
        result["word_count"] = 0
        result["success"] = False

    return result
