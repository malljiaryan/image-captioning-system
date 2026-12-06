import cv2
import os

def detect_objects_faces(image_path: str, visual_output_dir: str) -> dict:
    """
    Utility module that locates faces and items in the image using local Haar Cascades.
    Highlight matches on generated visual assets.
    """
    result = {
        "faces_detected": 0,
        "objects_identified": [],
        "total_objects_found": 0,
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

        # 1. Face detection using OpenCV Haar Cascades (if available in cv2 build)
        faces = ()
        if hasattr(cv2, "CascadeClassifier") and hasattr(cv2, "data"):
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            face_cascade = cv2.CascadeClassifier(cascade_path)
            if not face_cascade.empty():
                faces = face_cascade.detectMultiScale(
                    gray,
                    scaleFactor=1.1,
                    minNeighbors=4,
                    minSize=(30, 30)
                )

        result["faces_detected"] = len(faces)
        
        # 2. Object features - local contours-based shape segmentation for target items
        # In a production backend, this would use YOLO, but we can fall back to object blobs and contours
        # to ensure it runs fast, locally, and requires no external API keys
        _, thresh = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY_INV)
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        objects_count = 0
        vis_img = img.copy()
        
        # Draw face rectangles in green
        for (x, y, w, h) in faces:
            cv2.rectangle(vis_img, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(vis_img, "Face", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            objects_count += 1
            result["objects_identified"].append("Person Face")

        # Identify large contours as general objects
        large_contours = [c for c in contours if cv2.contourArea(c) > 600]
        # Limit to first 12 detected items to avoid cluttering
        for c in large_contours[:12]:
            (x, y, w, h) = cv2.boundingRect(c)
            # Make sure it does not overlap with detected faces
            is_face_overlap = False
            for (fx, fy, fw, fh) in faces:
                if x >= fx and y >= fy and (x + w) <= (fx + fw) and (y + h) <= (fy + fh):
                    is_face_overlap = True
                    break
                    
            if not is_face_overlap:
                cv2.rectangle(vis_img, (x, y), (x + w, y + h), (255, 0, 0), 2)
                cv2.putText(vis_img, "Object", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
                objects_count += 1
                result["objects_identified"].append("General Object")

        result["total_objects_found"] = objects_count

        # Save visual output file
        output_filename = f"objects_{os.path.splitext(filename)[0]}.png"
        output_path = os.path.join(visual_output_dir, output_filename)
        
        cv2.imwrite(output_path, vis_img)
        result["visualization_image"] = output_filename

    except Exception as e:
        print(f"Error in object detection: {e}")

    return result
