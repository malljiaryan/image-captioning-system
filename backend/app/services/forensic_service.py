import os
import time
import math
import datetime
import logging
import numpy as np

from app.forensics.metadata import extract_exif
from app.forensics.ela import run_ela
from app.forensics.copymove import detect_copy_move
from app.forensics.splicing import detect_splicing
from app.forensics.noise import analyze_noise_compression
from app.forensics.quality import analyze_quality
from app.forensics.synthetic import detect_synthetic
from app.forensics.ocr import extract_text
from app.forensics.objects import detect_objects_faces
from app.forensics.reverse_search import detect_reverse_search
from app.utils.fingerprints import generate_image_fingerprints, OUTPUT_DIR

logger = logging.getLogger(__name__)


def sanitize_for_json(obj):
    if isinstance(obj, dict):
        return {k: sanitize_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [sanitize_for_json(v) for v in obj]
    elif isinstance(obj, (np.floating, float)):
        val = float(obj)
        if math.isnan(val) or math.isinf(val):
            return 0.0
        return val
    elif isinstance(obj, (np.integer, int)):
        return int(obj)
    elif isinstance(obj, np.ndarray):
        return sanitize_for_json(obj.tolist())
    elif isinstance(obj, np.bool_):
        return bool(obj)
    return obj


def _safe_run(name: str, fn, *args, default=None, **kwargs):
    t0 = time.time()
    try:
        res = fn(*args, **kwargs)
    except Exception as exc:
        logger.warning(f"Forensic module '{name}' failed gracefully: {exc}")
        res = dict(default) if isinstance(default, dict) else {"error": str(exc)}
    elapsed_ms = round((time.time() - t0) * 1000, 2)
    return res, elapsed_ms


def run_consolidated_analysis(image_path: str, output_dir: str = None, include_external: bool = True) -> dict:
    """
    Executes all local open-source forensic processors (and optional external APIs)
    sequentially, computes digital fingerprints, measures runtime statistics,
    calculates metadata integrity & authenticity score, and returns structured JSON.
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found at path: {image_path}")

    out_dir = output_dir or OUTPUT_DIR
    os.makedirs(out_dir, exist_ok=True)

    start_timestamp = time.time()
    start_datetime_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 0. Digital Fingerprints (SHA-256, pHash, dHash, aHash)
    fingerprints, t_fp = _safe_run("fingerprints", generate_image_fingerprints, image_path, default={})

    # 1. Core Local Forensic Modules
    exif, t_exif = _safe_run("metadata", extract_exif, image_path, default={})
    ela, t_ela = _safe_run("ela", run_ela, image_path, out_dir, quality=90, default={})
    copymove, t_copymove = _safe_run("copymove", detect_copy_move, image_path, out_dir, default={})
    splicing, t_splicing = _safe_run("splicing", detect_splicing, image_path, out_dir, default={})
    noise, t_noise = _safe_run("noise", analyze_noise_compression, image_path, default={})
    quality, t_quality = _safe_run("quality", analyze_quality, image_path, default={})
    ocr, t_ocr = _safe_run("ocr", extract_text, image_path, default={"text_extracted": "", "word_count": 0, "success": False})
    objects, t_objects = _safe_run("objects", detect_objects_faces, image_path, out_dir, default={})

    # 2. Optional External API Modules (Hive AI Synthetic & SerpApi Reverse Search)
    if include_external:
        synthetic, t_synthetic = _safe_run(
            "synthetic",
            detect_synthetic,
            image_path,
            out_dir,
            default={"synthetic_probability": None, "is_ai_generated": False, "generator": "none"}
        )
        reverse_search, t_reverse = _safe_run(
            "reverse_search",
            detect_reverse_search,
            image_path,
            default={"matches_found": 0}
        )
    else:
        synthetic, t_synthetic = {"synthetic_probability": None, "is_ai_generated": False, "skipped": True}, 0.0
        reverse_search, t_reverse = {"matches_found": 0, "skipped": True}, 0.0

    end_timestamp = time.time()
    end_datetime_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total_duration_sec = round(end_timestamp - start_timestamp, 3)

    # 3. Compute Consolidated Authenticity Score out of 100
    score = 100.0

    if splicing.get("splicing_detected"):
        conf = splicing.get("confidence_score", 0.0)
        score -= min(45.0, 20.0 + conf * 0.3)
    elif splicing.get("suspicious_regions_count", 0) > 2:
        score -= 10.0

    if copymove.get("copy_move_detected"):
        conf = copymove.get("confidence_score", 0.0)
        score -= min(40.0, 15.0 + conf * 0.3)
    elif copymove.get("matched_points_count", 0) > 5:
        score -= 8.0

    if ela.get("max_difference", 0) > 45:
        score -= 15.0
    elif ela.get("max_difference", 0) > 25:
        score -= 5.0

    if noise.get("multiple_compression_detected"):
        score -= 15.0
    elif noise.get("noise_uniformity") and noise.get("noise_uniformity") != "Uniform":
        score -= 8.0

    syn_prob = synthetic.get("synthetic_probability")
    if syn_prob is not None and syn_prob > 50.0:
        score -= min(45.0, (syn_prob - 50.0) * 0.9 + 10.0)

    score = round(max(0.0, min(100.0, score)), 1)

    if score >= 80.0:
        risk_level = "Low Risk"
        verdict = "Likely Authentic"
    elif score >= 50.0:
        risk_level = "Medium Risk"
        verdict = "Suspicious Profile (Signs of Editing / AI Generation)"
    else:
        risk_level = "High Risk"
        verdict = "Tampering Detected (Highly Spliced or Modified)"

    # Metadata Integrity Score %
    exif_keys = ["camera_model", "device_manufacturer", "date_captured", "gps_location", "editing_software"]
    found_exif = sum(1 for k in exif_keys if exif.get(k) and exif.get(k) not in ["None Found", "Unknown", "N/A"])
    meta_trust_score = round((found_exif / len(exif_keys)) * 100.0, 1)

    # Threat Categories Classification
    threat_categories = []
    if splicing.get("splicing_detected"):
        threat_categories.append("Image Splicing & Edge Mismatches")
    if copymove.get("copy_move_detected"):
        threat_categories.append("Copy-Move Cloned Pixel Blocks")
    if synthetic.get("is_ai_generated"):
        threat_categories.append("AI Synthetic / Generative Artifacts")
    if noise.get("multiple_compression_detected"):
        threat_categories.append("Double JPEG Re-compression")
    if reverse_search.get("matches_found", 0) > 0:
        threat_categories.append("Public Web Image Match Identified")
    if not threat_categories:
        threat_categories.append("None Detected (Clean Asset)")

    # Visual heatmap URLs (relative to API)
    visual_evidence = {}
    if ela.get("ela_image"):
        visual_evidence["ela_url"] = f"/api/forensics/outputs/{ela['ela_image']}"
    if copymove.get("visualization_image"):
        visual_evidence["copymove_url"] = f"/api/forensics/outputs/{copymove['visualization_image']}"
    if splicing.get("visualization_image"):
        visual_evidence["splicing_url"] = f"/api/forensics/outputs/{splicing['visualization_image']}"
    if objects.get("visualization_image"):
        visual_evidence["objects_url"] = f"/api/forensics/outputs/{objects['visualization_image']}"

    processing_stats = {
        "analysis_start_time": start_datetime_str,
        "analysis_end_time": end_datetime_str,
        "total_duration_seconds": total_duration_sec,
        "subsystem_durations_ms": {
            "fingerprints_ms": t_fp,
            "metadata_scan_ms": t_exif,
            "ela_scan_ms": t_ela,
            "copymove_scan_ms": t_copymove,
            "splicing_scan_ms": t_splicing,
            "noise_scan_ms": t_noise,
            "quality_scan_ms": t_quality,
            "synthetic_scan_ms": t_synthetic,
            "ocr_scan_ms": t_ocr,
            "objects_scan_ms": t_objects,
            "reverse_search_ms": t_reverse
        }
    }

    local_filename = os.path.basename(image_path)
    image_source = {
        "source": reverse_search.get("best_match_source") or "Local Upload",
        "url": reverse_search.get("best_match_link") or f"/api/uploads/{local_filename}",
        "title": reverse_search.get("best_match_title") or local_filename,
        "cloudinary_url": reverse_search.get("cloudinary_url"),
        "matches_found": bool(reverse_search.get("matches_found")),
        "visual_matches_count": reverse_search.get("visual_matches_count", 0),
        "copyright_risk": reverse_search.get("copyright_risk", "None"),
        "top_matches": reverse_search.get("top_matches", []),
        "status": "Web Match Found" if reverse_search.get("matches_found") else (
            reverse_search.get("error") or "No Public Web Match Found"
        ),
    }

    consolidated_results = {
        "authenticity_score": score,
        "risk_level": risk_level,
        "verdict": verdict,
        "metadata_trust_score": meta_trust_score,
        "threat_categories": threat_categories,
        "image_source": image_source,
        "fingerprints": fingerprints,
        "visual_evidence": visual_evidence,
        "processing_statistics": processing_stats,
        "metadata_extraction": exif,
        "error_level_analysis": ela,
        "copy_move_forgery": copymove,
        "image_splicing": splicing,
        "noise_compression": noise,
        "image_quality": quality,
        "synthetic_detection": synthetic,
        "ocr_extraction": ocr,
        "object_face_detection": objects,
        "reverse_search": reverse_search
    }

    return sanitize_for_json(consolidated_results)
