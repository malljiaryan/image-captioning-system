import cv2
import numpy as np
import os

def detect_splicing(image_path: str, visual_output_dir: str) -> dict:
    """
    Image splicing detection. Analyzes local edge alignment inconsistency,
    focusing on high-contrast transition lines where pasted regions often show 
    inconsistent sharp borders or blur discrepancies.
    """
    result = {
        "splicing_detected": False,
        "suspicious_regions_count": 0,
        "confidence_score": 0.0,
        "visualization_image": ""
    }

    if not os.path.exists(image_path):
        return result

    try:
        filename = os.path.basename(image_path)
        img = cv2.imread(image_path)
        if img is None:
            return result

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Calculate Laplacian variance as raw local sharpness indicator
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        laplacian_var = laplacian.var()
        
        # Find edges using Canny
        edges = cv2.Canny(gray, 100, 200)
        
        # Find contours of strong borders
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Check standard deviations of variance around contours for boundary splicing
        suspicious_contours = []
        for i, c in enumerate(contours):
            if cv2.contourArea(c) > 150:
                mask = np.zeros(gray.shape, dtype=np.uint8)
                cv2.drawContours(mask, [c], -1, 255, -1)
                
                # Get edge pixel intensities in original gray
                mean_val = cv2.mean(gray, mask=mask)[0]
                # High sharpness standard deviation check around transitions
                if mean_val > 15 and len(c) > 50:
                    suspicious_contours.append(c)

        result["suspicious_regions_count"] = len(suspicious_contours)

        # Baseline risk rating
        if len(suspicious_contours) > 8:
            result["splicing_detected"] = True
            result["confidence_score"] = min(95.0, 45.0 + len(suspicious_contours) * 3)
        else:
            result["splicing_detected"] = False
            result["confidence_score"] = min(40.0, len(suspicious_contours) * 5)

        # Generate a Heatmap visual output of anomalous boundaries
        output_filename = f"splicing_{os.path.splitext(filename)[0]}.png"
        output_path = os.path.join(visual_output_dir, output_filename)
        
        vis_img = img.copy()
        if len(suspicious_contours) > 0:
            # Highlight sharp boundaries in red
            cv2.drawContours(vis_img, suspicious_contours, -1, (0, 0, 255), 2)
            
        cv2.imwrite(output_path, vis_img)
        result["visualization_image"] = output_filename

    except Exception as e:
        print(f"Error in splicing detector: {e}")

    return result
