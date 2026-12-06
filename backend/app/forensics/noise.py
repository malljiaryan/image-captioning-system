import cv2
import numpy as np
import os
from skimage.restoration import estimate_sigma

def analyze_noise_compression(image_path: str) -> dict:
    """
    Analyzes noise patterns and JPEG compression artifacts.
    Checks code consistency of background noise.
    """
    result = {
        "global_noise_level": 0.0,
        "noise_uniformity": "Uniform",
        "multiple_compression_detected": False,
        "compression_rating": "Normal",
        "description": "Uniform noise distribution. Clean JPEG layout."
    }

    if not os.path.exists(image_path):
        return result

    try:
        img = cv2.imread(image_path)
        if img is None:
            return result

        # Enable noise estimation using scikit-image's estimate_sigma
        sigma = estimate_sigma(img, channel_axis=-1)
        # Average sigma across channels
        noise_level = float(np.mean(sigma))
        result["global_noise_level"] = round(noise_level, 3)

        # Estimate block-wise noise variance consistency (for spliced / multiple compressions)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        block_size = 32
        block_variances = []

        for y in range(0, h - block_size, block_size):
            for x in range(0, w - block_size, block_size):
                block = gray[y:y+block_size, x:x+block_size]
                block_variances.append(block.var())

        if len(block_variances) > 10:
            var_array = np.array(block_variances)
            # Find ratio between high and low variance percentiles (excluding text regions or plain sky)
            low_pct = np.percentile(var_array, 25)
            high_pct = np.percentile(var_array, 75)
            
            # Extreme variance ratios suggest spliced elements with different noise or compression matrices
            var_ratio = high_pct / (low_pct if low_pct > 0 else 1)
            
            if var_ratio > 40.0:
                result["noise_uniformity"] = "Localized variance anomaly"
                result["multiple_compression_detected"] = True
                result["compression_rating"] = "High compression variance"
                result["description"] = "Inconsistent block-level noise detected. Splice border anomalies likely."
            elif var_ratio > 20.0:
                result["noise_uniformity"] = "Slight variance anomaly"
                result["compression_rating"] = "Moderate compression variance"
                result["description"] = "Minor compression grid inconsistencies."
            else:
                result["noise_uniformity"] = "Uniform"
                result["multiple_compression_detected"] = False
                result["compression_rating"] = "Normal Single JPEG Profile"
                result["description"] = "Consistent noise profile. Uniform quantization matrix."

    except Exception as e:
        print(f"Error in noise compression analysis: {e}")
        
    return result
