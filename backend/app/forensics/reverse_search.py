import os
import logging
import requests
from dotenv import load_dotenv

# Ensure environment variables are loaded
load_dotenv()

logger = logging.getLogger("backend.processors.reverse_search")


class ReverseSearchProvider:
    """
    Base interface for reverse image search providers.
    Supports modular extension for TinEye, Bing Visual Search, etc.
    """
    def search(self, image_path: str) -> dict:
        raise NotImplementedError("Subclasses must implement search()")


class SerpApiGoogleLensProvider(ReverseSearchProvider):
    """
    SerpApi Google Lens implementation for Reverse Image Search
    and Copyright Detection.
    """
    def __init__(self, timeout: int = 35, retries: int = 2):
        self.timeout = timeout
        self.retries = retries
        self.cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME")
        self.api_key = os.getenv("CLOUDINARY_API_KEY")
        self.api_secret = os.getenv("CLOUDINARY_API_SECRET")
        self.serpapi_key = os.getenv("SERPAPI_API_KEY")

    def _upload_to_cloudinary(self, image_path: str) -> str:
        if not (self.cloud_name and self.api_key and self.api_secret):
            raise ValueError("Cloudinary environment variables (CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET) are missing.")

        import cloudinary
        import cloudinary.uploader

        cloudinary.config(
            cloud_name=self.cloud_name,
            api_key=self.api_key,
            api_secret=self.api_secret,
            secure=True
        )

        upload_result = cloudinary.uploader.upload(image_path, folder="image_forensix")
        secure_url = upload_result.get("secure_url")
        if not secure_url:
            raise ValueError("Cloudinary upload did not return a valid secure_url.")
        return secure_url

    def search(self, image_path: str) -> dict:
        if not os.path.exists(image_path):
            logger.error(f"Image file not found: {image_path}")
            return {"error": f"Image file not found at {image_path}"}

        # 1. Upload local image to Cloudinary
        try:
            cloudinary_url = self._upload_to_cloudinary(image_path)
            logger.info(f"Cloudinary upload successful: {cloudinary_url}")
        except Exception as e:
            logger.exception("Cloudinary upload failed.")
            return {"error": f"Cloudinary upload failed: {str(e)}"}

        if not self.serpapi_key:
            logger.error("SERPAPI_API_KEY environment variable is not set.")
            return {
                "error": "SERPAPI_API_KEY environment variable is not set.",
                "cloudinary_url": cloudinary_url
            }

        # 2. Call SerpApi Google Lens with timeout & retries
        url = "https://serpapi.com/search"
        params = {
            "engine": "google_lens",
            "url": cloudinary_url,
            "api_key": self.serpapi_key
        }

        last_error = None
        for attempt in range(1, self.retries + 2):
            try:
                response = requests.get(url, params=params, timeout=self.timeout)
                if response.status_code == 200:
                    data = response.json()
                    return self._parse_response(data, cloudinary_url)
                else:
                    logger.warning(f"SerpApi returned HTTP {response.status_code} (Attempt {attempt}): {response.text[:200]}")
                    last_error = f"HTTP {response.status_code}: {response.text[:200]}"
            except requests.RequestException as e:
                logger.warning(f"SerpApi request attempt {attempt} failed: {e}")
                last_error = str(e)

        return {
            "error": f"SerpApi request failed after {self.retries + 1} attempts: {last_error}",
            "cloudinary_url": cloudinary_url
        }

    def _parse_response(self, data: dict, cloudinary_url: str) -> dict:
        visual_matches = data.get("visual_matches", [])
        matches_count = len(visual_matches)
        matches_found = matches_count > 0

        best_match_title = None
        best_match_source = None
        best_match_link = None

        top_matches = []
        if matches_found:
            first_match = visual_matches[0]
            best_match_title = first_match.get("title")
            best_match_source = first_match.get("source")
            best_match_link = first_match.get("link")
            for m in visual_matches[:5]:
                top_matches.append({
                    "title": m.get("title"),
                    "source": m.get("source"),
                    "url": m.get("link"),
                    "thumbnail": m.get("thumbnail"),
                })

        # Determine Copyright Risk based on frequency & distribution
        if matches_count > 20:
            copyright_risk = "High"
        elif matches_count > 5:
            copyright_risk = "Medium"
        elif matches_count > 0:
            copyright_risk = "Low"
        else:
            copyright_risk = "None"

        return {
            "matches_found": matches_found,
            "visual_matches_count": matches_count,
            "best_match_title": best_match_title,
            "best_match_source": best_match_source,
            "best_match_link": best_match_link,
            "top_matches": top_matches,
            "copyright_risk": copyright_risk,
            "similar_images_found": matches_found,
            "cloudinary_url": cloudinary_url,
            "raw_response": {
                "search_metadata": data.get("search_metadata", {}),
                "visual_matches_sample": visual_matches
            }
        }


def detect_reverse_search(image_path: str, provider: ReverseSearchProvider = None) -> dict:
    """
    Executes Reverse Image Search & Copyright Lookup.
    """
    if provider is None:
        provider = SerpApiGoogleLensProvider()
    return provider.search(image_path)
