import os
from PIL import Image, ImageChops

def run_ela(image_path: str, output_dir: str, quality: int = 90) -> dict:
    """
    Performs Error Level Analysis (ELA).
    Saves resaved ELA heatmap.
    """
    result = {
        "ela_image": "",
        "max_difference": 0,
        "average_difference": 0.0,
        "suspicious_status": "Clean"
    }

    if not os.path.exists(image_path):
        return result

    try:
        filename = os.path.basename(image_path)
        temp_saved_path = os.path.join(output_dir, f"temp_{filename}")
        ela_output_filename = f"ela_{os.path.splitext(filename)[0]}.png"
        ela_output_path = os.path.join(output_dir, ela_output_filename)

        # 1. Resave at quality
        orig = Image.open(image_path).convert('RGB')
        orig.save(temp_saved_path, 'JPEG', quality=quality)

        # 2. Open temporary and calculate difference
        resaved = Image.open(temp_saved_path)
        diff = ImageChops.difference(orig, resaved)

        # Calculate statistics
        extrema = diff.getextrema()
        max_diff = max([ex[1] for ex in extrema])
        result["max_difference"] = max_diff

        # Enhance difference to make it visible
        # ELA scale factor is typically 255 / max_diff or custom factor 15-20
        scale = int(255 / (max_diff if max_diff > 0 else 1))
        # Keep scale in reasonable range
        scale = max(10, min(scale, 40))
        
        enhanced_diff = ImageChops.multiply(diff, Image.new('RGB', diff.size, (scale, scale, scale)))
        enhanced_diff.save(ela_output_path)

        # Cleanup temp resaved
        if os.path.exists(temp_saved_path):
            os.remove(temp_saved_path)

        result["ela_image"] = ela_output_filename
        
        # Simple threshold check for suspicious regions
        if max_diff > 45:
            result["suspicious_status"] = "Suspicious compression delta"
        else:
            result["suspicious_status"] = "Conformant compression delta"
    except Exception as e:
        print(f"Error in ELA execution: {e}")
        
    return result
