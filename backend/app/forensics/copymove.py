import cv2
import numpy as np
import os

def detect_copy_move(image_path: str, visual_output_dir: str) -> dict:
    """
    Detects copy-move forgery by extracting keypoints (ORB)
    and matching them to find duplicate regions within the same image.
    """
    result = {
        "copy_move_detected": False,
        "matched_points_count": 0,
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
        
        # Initialize ORB detector
        orb = cv2.ORB_create(nfeatures=500)
        keypoints, descriptors = orb.detectAndCompute(gray, None)

        if descriptors is None or len(keypoints) < 10:
            return result

        # Match descriptors with themselves (excluding same keypoint index matches)
        bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
        # Find 2 nearest neighbors for ratio test
        matches = bf.knnMatch(descriptors, descriptors, k=3)

        good_matches = []
        for m in matches:
            if len(m) >= 3:
                # m[0] is the match to itself (dist=0)
                # m[1] is the first nearest neighbor, m[2] is the second
                best_match = m[1]
                second_best = m[2]
                
                # Check spatial distance to remove matches between neighbors that are extremely close
                pt1 = keypoints[best_match.queryIdx].pt
                pt2 = keypoints[best_match.trainIdx].pt
                spatial_dist = np.sqrt((pt1[0] - pt2[0])**2 + (pt1[1] - pt2[1])**2)
                
                # Ratio test + spatial boundary threshold (at least 25px away to be forgery)
                if best_match.distance < 0.75 * second_best.distance and spatial_dist > 25:
                    good_matches.append(best_match)

        result["matched_points_count"] = len(good_matches)
        
        # Determine score
        if len(good_matches) > 15:
            result["copy_move_detected"] = True
            # cap confidence at 98.0
            result["confidence_score"] = min(98.0, 30.0 + len(good_matches) * 2.0)
        else:
            result["copy_move_detected"] = False
            result["confidence_score"] = min(40.0, len(good_matches) * 2.5)

        # Draw visualization image if copy-move is detected or good matches found
        if len(good_matches) > 0:
            # Draw matches on double layout image
            output_filename = f"copymove_{os.path.splitext(filename)[0]}.png"
            output_path = os.path.join(visual_output_dir, output_filename)
            
            vis_img = img.copy()
            for match in good_matches:
                pt1 = tuple(map(int, keypoints[match.queryIdx].pt))
                pt2 = tuple(map(int, keypoints[match.trainIdx].pt))
                cv2.line(vis_img, pt1, pt2, (0, 0, 255), 2)
                cv2.circle(vis_img, pt1, 4, (0, 255, 0), -1)
                cv2.circle(vis_img, pt2, 4, (0, 255, 0), -1)
                
            cv2.imwrite(output_path, vis_img)
            result["visualization_image"] = output_filename

    except Exception as e:
        print(f"Error in copy-move forgery detector: {e}")
        
    return result
