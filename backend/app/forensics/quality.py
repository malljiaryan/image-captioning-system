import cv2
import numpy as np
import os

def analyze_quality(image_path: str) -> dict:
    """
    Evaluates characteristics like sharpness, blur, brightness, contrast,
    and returns scores fit for forensics reports.
    """
    result = {
        "sharpness_score": 0.0,
        "blur_score": 0.0,
        "brightness_level": 0.0,
        "contrast_level": 0.0,
        "overall_quality": "High",
        "description": "Standard exposure and sharp resolution."
    }

    if not os.path.exists(image_path):
        return result

    try:
        img = cv2.imread(image_path)
        if img is None:
            return result

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # 1. Sharpness / Blur score using Laplacian variance
        lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        # Map lap_var (typically 10-1000) to a 0-100 scale
        sharpness = min(100.0, max(0.0, (lap_var / 12.0)))
        result["sharpness_score"] = round(sharpness, 2)
        
        # Blur score is inverse of sharpness
        result["blur_score"] = round(100.0 - sharpness, 2)

        # 2. Brightness (mean pixel value)
        brightness = float(np.mean(gray))
        result["brightness_level"] = round(brightness, 2)

        # 3. Contrast (std deviation of pixel value)
        contrast = float(np.std(gray))
        result["contrast_level"] = round(contrast, 2)

        # Categorize
        if sharpness < 20.0 or contrast < 15.0:
            result["overall_quality"] = "Poor (Out of focus or low contrast)"
            result["description"] = "Low sharpness index. May affect detailed anomaly detection."
        elif sharpness < 45.0:
            result["overall_quality"] = "Medium/Fair"
            result["description"] = "Acceptable contrast levels and normal focus."
        else:
            result["overall_quality"] = "High"
            result["description"] = "Excellent focus, clear borders, and optimal contrast."

    except Exception as e:
        print(f"Error in quality analysis: {e}")
        
    return result
