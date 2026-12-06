import exifread
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
import os

def extract_exif(image_path: str) -> dict:
    results = {
        "camera_model": "None Detected",
        "device_manufacturer": "None Detected",
        "date_captured": "None Detected",
        "gps_location": "Not available (Stripped)",
        "editing_software": "None Detected",
        "color_profile": "Standard (sRGB)",
        "exif_data": {}
    }
    
    if not os.path.exists(image_path):
        return results

    try:
        # 1. Read EXIF via Pillow for standard tags
        with Image.open(image_path) as img:
            info = img._getexif()
            if info:
                for tag, value in info.items():
                    decoded = TAGS.get(tag, tag)
                    if decoded == "Model":
                        results["camera_model"] = str(value)
                    elif decoded == "Make":
                        results["device_manufacturer"] = str(value)
                    elif decoded == "DateTimeOriginal" or decoded == "DateTime":
                        results["date_captured"] = str(value)
                    elif decoded == "Software":
                        results["editing_software"] = str(value)
                    
                    # Store in detailed raw dict
                    if isinstance(value, (str, int, float)):
                        results["exif_data"][str(decoded)] = str(value)
            
            # Simple color profile checks
            if "icc_profile" in img.info:
                results["color_profile"] = "Embedded ICC Profile"
                
        # 2. Extract GPS coordinates via ExifRead
        with open(image_path, 'rb') as f:
            tags = exifread.process_file(f, details=False)
            
            lat_ref = tags.get('GPS GPSLatitudeRef')
            lat = tags.get('GPS GPSLatitude')
            lon_ref = tags.get('GPS GPSLongitudeRef')
            lon = tags.get('GPS GPSLongitude')
            
            if lat and lat_ref and lon and lon_ref:
                try:
                    lat_val = _convert_to_degrees(lat)
                    lon_val = _convert_to_degrees(lon)
                    if str(lat_ref.values[0]) != 'N':
                        lat_val = -lat_val
                    if str(lon_ref.values[0]) != 'E':
                        lon_val = -lon_val
                    results["gps_location"] = f"{lat_val:.4f}° N, {lon_val:.4f}° W"
                except Exception as ex:
                    results["gps_location"] = "Failed to convert GPS coordinates"
    except Exception as e:
        results["exif_data"]["error"] = f"Failed to extract metadata: {str(e)}"
        
    return results

def _convert_to_degrees(value) -> float:
    d = float(value.values[0].num) / float(value.values[0].den)
    m = float(value.values[1].num) / float(value.values[1].den)
    s = float(value.values[2].num) / float(value.values[2].den)
    return d + (m / 60.0) + (s / 3600.0)
