import os
import time
import logging
import mimetypes
import requests
from dotenv import load_dotenv

# Setup module logger
logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO)

HIVE_API_URL = "https://api.thehive.ai/api/v3/hive/ai-generated-and-deepfake-content-detection"
DEFAULT_TIMEOUT = 45  # seconds
MAX_RETRIES = 2

def detect_synthetic(image_path: str, output_dir: str = None) -> dict:
    """
    Production-ready Hive API integration for AI-Generated & Deepfake Content Detection.
    
    Uploads image_path to Hive API using multipart/form-data with retry logic and error handling.
    Parses response for ai_generated, not_ai_generated, deepfake, and specific generator models.
    """
    # Ensure environment variables are loaded relative to project location
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    root_env = os.path.join(base_dir, ".env")
    backend_env = os.path.join(base_dir, "backend", ".env")

    loaded_root = load_dotenv(root_env) if os.path.exists(root_env) else False
    loaded_backend = load_dotenv(backend_env) if os.path.exists(backend_env) else False
    load_dotenv()

    hive_api_key = os.getenv("HIVE_SECRET_KEY") or os.getenv("HIVE_API_KEY") or os.getenv("HIVE_ACCESS_KEY")

    logger.info(f"Initiating Hive AI detection for image: {image_path}")

    # Verify local file exists
    if not os.path.exists(image_path):
        err_msg = f"Target image file not found: {image_path}"
        logger.error(err_msg)
        return {
            "error": err_msg,
            "synthetic_probability": None,
            "is_ai_generated": False,
            "confidence_score": 0.0,
            "generator": "none",
            "deepfake_probability": 0.0,
            "features_detected": [],
            "raw_response": {}
        }

    # Securely retrieve Hive API key from environment
    if not hive_api_key:
        err_msg = "HIVE_API_KEY environment variable is not set"
        logger.error(err_msg)
        return {
            "error": err_msg,
            "synthetic_probability": None,
            "is_ai_generated": False,
            "confidence_score": 0.0,
            "generator": "none",
            "deepfake_probability": 0.0,
            "features_detected": [],
            "raw_response": {}
        }

    # Determine file mime type
    mime_type, _ = mimetypes.guess_type(image_path)
    if not mime_type:
        mime_type = "image/jpeg"

    headers = {
        "Authorization": f"Bearer {hive_api_key}"
    }

    response_data = None
    last_exception = None

    # Retry loop with backoff
    for attempt in range(1, MAX_RETRIES + 2):
        try:
            logger.info(f"Sending request to Hive API (Attempt {attempt}/{MAX_RETRIES + 1})...")
            with open(image_path, "rb") as img_file:
                files = {
                    "media": (os.path.basename(image_path), img_file, mime_type)
                }
                resp = requests.post(
                    HIVE_API_URL,
                    headers=headers,
                    files=files,
                    timeout=DEFAULT_TIMEOUT
                )

            if resp.status_code == 200:
                response_data = resp.json()
                logger.info("Successfully received response from Hive API")
                break
            else:
                err_msg = f"Hive API HTTP {resp.status_code}: {resp.text}"
                logger.warning(err_msg)
                last_exception = Exception(err_msg)

        except (requests.RequestException, Exception) as exc:
            logger.warning(f"Hive API request attempt {attempt} failed: {exc}")
            last_exception = exc

        if attempt <= MAX_RETRIES:
            time.sleep(1.0 * attempt)

    if response_data is None:
        err_msg = f"Hive API call failed after retries: {last_exception}"
        logger.error(err_msg)
        return {
            "error": err_msg,
            "synthetic_probability": None,
            "is_ai_generated": False,
            "confidence_score": 0.0,
            "generator": "none",
            "deepfake_probability": 0.0,
            "features_detected": [],
            "raw_response": {}
        }

    # Parse Hive API response
    try:
        classes_list = []
        
        # Navigate standard Hive v3 response schema
        if isinstance(response_data, dict):
            output = response_data.get("output")
            if isinstance(output, list) and len(output) > 0:
                first_out = output[0]
                if isinstance(first_out, dict):
                    classes_list = first_out.get("classes") or first_out.get("response", {}).get("classes") or []
            elif "classes" in response_data:
                classes_list = response_data["classes"]

        ai_generated_score = 0.0
        not_ai_generated_score = 0.0
        deepfake_score = 0.0
        
        excluded_classes = {"ai_generated", "not_ai_generated", "deepfake", "inconclusive", "none"}
        
        highest_gen_score = -1.0
        detected_generator = "none"

        for item in classes_list:
            if not isinstance(item, dict):
                continue
            
            cls_name = str(item.get("class") or item.get("name") or "").strip()
            score_val = float(item.get("score") if item.get("score") is not None else item.get("value") if item.get("value") is not None else item.get("probability", 0.0))
            cls_name_lower = cls_name.lower()

            if cls_name_lower == "ai_generated":
                ai_generated_score = score_val
            elif cls_name_lower == "not_ai_generated":
                not_ai_generated_score = score_val
            elif cls_name_lower == "deepfake":
                deepfake_score = score_val
            
            # Check generator candidates (exclude general classes and audio classes)
            if cls_name_lower not in excluded_classes and "audio" not in cls_name_lower:
                if score_val > highest_gen_score:
                    highest_gen_score = score_val
                    detected_generator = cls_name

        # If ai_generated score not explicitly in classes, derive if possible
        if ai_generated_score == 0.0 and not_ai_generated_score > 0.0:
            ai_generated_score = max(0.0, 1.0 - not_ai_generated_score)

        # Scale scores to percentages (0.0 - 100.0)
        synthetic_prob = round(ai_generated_score * 100.0, 2)
        deepfake_prob = round(deepfake_score * 100.0, 2)
        is_ai = synthetic_prob > 50.0

        # Confidence calculation
        if not_ai_generated_score > 0.0:
            conf_score = round(max(ai_generated_score, not_ai_generated_score) * 100.0, 2)
        else:
            conf_score = round(ai_generated_score * 100.0, 2)

        # Feature descriptions
        features = []
        if is_ai:
            features.append(f"Hive AI Detection: Flagged as AI-generated ({synthetic_prob}%)")
            if detected_generator != "none":
                features.append(f"Highest confidence generator: {detected_generator}")
        else:
            features.append(f"Hive AI Detection: Classified as authentic ({round((100.0 - synthetic_prob), 2)}%)")

        if deepfake_prob > 20.0:
            features.append(f"Deepfake indicator detected ({deepfake_prob}%)")

        result = {
            "synthetic_probability": synthetic_prob,
            "is_ai_generated": is_ai,
            "confidence_score": conf_score,
            "generator": detected_generator,
            "deepfake_probability": deepfake_prob,
            "features_detected": features,
            "raw_response": response_data
        }

        logger.info(f"Hive AI detection completed: synthetic_probability={synthetic_prob}%, generator={detected_generator}")
        return result

    except Exception as parse_err:
        err_msg = f"Failed to parse Hive API response JSON: {parse_err}"
        logger.error(err_msg)
        return {
            "error": err_msg,
            "synthetic_probability": None,
            "is_ai_generated": False,
            "confidence_score": 0.0,
            "generator": "none",
            "deepfake_probability": 0.0,
            "features_detected": [],
            "raw_response": response_data if response_data else {}
        }
